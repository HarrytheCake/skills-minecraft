"""Review a local MP4, optional SRT, cut list and JPEG cover. No upload or automatic approval."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

TIME = r'(\d{2,}):([0-5]\d):([0-5]\d),(\d{3})'
SPAN = re.compile(TIME + r' --> ' + TIME)


def sha(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def milliseconds(parts):
    hours, minutes, seconds, ms = map(int, parts)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + ms


def captions(path, length, cuts):
    text = path.read_text(encoding='utf-8-sig').strip('\n')
    result, previous = [], 0
    for index, block in enumerate(re.split(r'\n[ \t]*\n+', text), 1):
        lines = block.splitlines()
        match = SPAN.fullmatch(lines[1]) if len(lines) >= 3 else None
        if (not match or lines[0] != str(index) or not ''.join(lines[2:]).strip()
                or any(SPAN.fullmatch(line) for line in lines[2:])):
            raise ValueError(f'cue {index}: expected numbered, nonempty SRT')
        parts = match.groups()
        start, end = milliseconds(parts[:4]), milliseconds(parts[4:])
        if not previous <= start < end <= round(length * 1000) + 100:
            raise ValueError(f'cue {index}: overlapping, backwards or past video end')
        result.append((start, end, '\n'.join(lines[2:])))
        previous = end
    if cuts:
        entries = json.loads(cuts.read_bytes())
        if not isinstance(entries, list) or len(entries) != len(result):
            raise ValueError('cut and subtitle counts differ')
        elapsed = 0
        for index, (cue, cut) in enumerate(zip(result, entries), 1):
            start, end = cut['start'], cut['end']
            if not all(type(x) in (int, float) and math.isfinite(x) for x in (start, end)) or not 0 <= start < end:
                raise ValueError(f'cut {index}: invalid interval')
            stop = elapsed + round((end - start) * 1000)
            if cue != (elapsed, stop, cut['caption']):
                raise ValueError(f'cue {index}: timing or text differs from edit')
            elapsed = stop
        if abs(elapsed - length * 1000) > 100:
            raise ValueError('cut list duration differs from video')
    return len(result)


def local_input(path, kind):
    return ['-protocol_whitelist', 'file', '-f', kind, '-i', str(path.resolve())]


def probe(path, kind):
    result = subprocess.run(['ffprobe', '-v', 'error', *local_input(path, kind), '-show_entries',
                             'stream=codec_type,codec_name,width,height,duration,start_time,nb_frames',
                             '-of', 'json'], capture_output=True, check=True, timeout=30)
    streams = json.loads(result.stdout)['streams']
    videos = [s for s in streams if s['codec_type'] == 'video']
    audio = [s for s in streams if s['codec_type'] == 'audio']
    if result.stderr or len(videos) != 1 or len(audio) > 1 or len(streams) != len(videos) + len(audio):
        raise ValueError('expected one readable video and at most one audio stream, no other tracks')
    return videos[0], audio[0] if audio else None


def scan(path, video, sound):
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-progress', 'pipe:1', '-v', 'info', '-xerror',
           *local_input(path, 'mov'), '-map', '0:v:0', '-vf', 'blackdetect=d=0.35:pic_th=0.98,freezedetect=n=-60dB:d=2']
    if sound:
        cmd += ['-map', '0:a:0', '-af', 'silencedetect=n=-50dB:d=1,volumedetect']
    result = subprocess.run(cmd + ['-f', 'null', '-'], capture_output=True, check=True, timeout=900)
    frames = re.findall(rb'^frame=\s*(\d+)', result.stdout, re.M)
    if not frames or b'progress=end' not in result.stdout or int(frames[-1]) < 1:
        raise ValueError('incomplete decode')
    count = int(frames[-1])
    if 'nb_frames' in video and count != int(video['nb_frames']):
        raise ValueError('decoded frame count differs from MP4')
    log = result.stderr.decode('utf-8', errors='replace')
    events = []
    for line in log.splitlines():
        if not re.match(r'^\[(?:Parsed_)?(?:black|freeze|silence)detect', line):
            continue
        event = re.search(r'(black|freeze|silence)_start:\s*([0-9.eE+-]+)', line)
        if event:
            events.append(dict(kind=event[1], seconds=round(float(event[2]), 3)))
    report = dict(decoded_frames=count, events=events)
    if sound:
        peak = re.search(r'^\[(?:Parsed_)?volumedetect[^\n]*max_volume:\s*(-?[0-9.]+) dB', log, re.M)
        if not peak:
            raise ValueError('audio did not decode to a measurable signal')
        report['peak_dbfs'] = float(peak[1])
        if report['peak_dbfs'] >= -0.1:
            events.append(dict(kind='near-full-scale'))
        if report['peak_dbfs'] < -50:
            events.append(dict(kind='very-quiet-track'))
    return report


def contact_sheet(path, duration, dest):
    if dest.suffix.lower() != '.png' or dest.exists() or dest.is_symlink():
        raise ValueError('choose a new .png contact sheet')
    filters = (f'fps=9/{duration:.6f},scale=320:180:force_original_aspect_ratio=decrease,'
               'pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=3x3')
    result = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', *local_input(path, 'mov'),
                             '-map', '0:v:0', '-vf', filters, '-frames:v', '1', '-c:v', 'png', '-f', 'image2pipe', 'pipe:1'],
                            capture_output=True, check=True, timeout=900)
    if not result.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('contact sheet unavailable')
    with dest.open('xb') as file:
        file.write(result.stdout)


def review(args):
    paths = {name: getattr(args, name) for name in ('video', 'srt', 'cuts', 'thumbnail') if getattr(args, name)}
    if any(not path.is_file() or path.is_symlink() for path in paths.values()):
        raise ValueError('select regular local files')
    if args.cuts and not args.srt:
        raise ValueError('--cuts needs the corresponding --srt')
    if args.max_bytes is not None and args.video.stat().st_size > args.max_bytes:
        raise ValueError('video exceeds byte limit')
    checksums = {name: sha(path) for name, path in paths.items()}
    video, audio = probe(args.video, 'mov')
    length = float(video['duration'])
    if not math.isfinite(length) or length <= 0:
        raise ValueError('invalid video length')
    if args.duration is not None and not (args.duration > 0 and abs(length - args.duration) <= 0.1):
        raise ValueError('unexpected video duration')
    dimensions = f"{video['width']}x{video['height']}"
    if args.size and dimensions != args.size:
        raise ValueError('unexpected video size')
    if (audio is not None) != (args.audio == 'required'):
        raise ValueError('audio presence differs from the requested delivery')
    if audio:
        offset = float(audio['start_time']) - float(video['start_time'])
        if not (abs(offset) <= 0.1 and abs(offset + float(audio['duration']) - length) <= 0.1):
            raise ValueError('audio/video endpoints differ by more than 100 ms')
    count = captions(args.srt, length, args.cuts) if args.srt else None
    if args.thumbnail:
        cover, _ = probe(args.thumbnail, 'jpeg_pipe')
        if (cover['width'], cover['height']) != (1280, 720) or args.thumbnail.stat().st_size > args.cover_max_bytes:
            raise ValueError('expected full 1280x720 cover within byte budget, not a small proof')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-err_detect', 'explode',
                        *local_input(args.thumbnail, 'jpeg_pipe'), '-f', 'null', '-'],
                       capture_output=True, check=True, timeout=30)
    report = scan(args.video, video, audio)
    report['expected'] = dict(audio=args.audio, duration=args.duration, size=args.size, max_bytes=args.max_bytes,
                              cover_max_bytes=args.cover_max_bytes if args.thumbnail else None)
    if audio:
        report.update(audio_start_offset=round(offset, 6), audio_end_offset=round(offset + float(audio['duration']) - length, 6))
    if args.sheet:
        contact_sheet(args.video, length, args.sheet)
    if any(sha(path) != checksums[name] for name, path in paths.items()):
        raise ValueError('input changed during review')
    report.update(duration=length, size=dimensions, audio=bool(audio), captions=count, sha256=checksums,
                  status='inspect-events' if report['events'] else 'technical-pass', manual_review_required=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--audio', required=True, choices=['required', 'forbidden'])
    parser.add_argument('--duration', type=float)
    parser.add_argument('--size', metavar='WIDTHxHEIGHT')
    parser.add_argument('--max-bytes', type=int)
    parser.add_argument('--srt', type=Path)
    parser.add_argument('--cuts', type=Path)
    parser.add_argument('--thumbnail', type=Path)
    parser.add_argument('--cover-max-bytes', type=int, default=2000000)
    parser.add_argument('--sheet', type=Path, metavar='NEW.png')
    args = parser.parse_args()
    try:
        result = review(args)
        print(json.dumps(result, indent=2))
        return int(bool(result['events']))
    except subprocess.SubprocessError:
        parser.error('probe or decode failed; check the local media and FFmpeg filters')
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
