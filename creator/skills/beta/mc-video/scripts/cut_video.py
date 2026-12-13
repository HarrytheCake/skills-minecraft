"""Preview a cut list locally. With --render, create a new MP4 and matching SRT."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys


def timestamp(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{ms:03}'


def timeline(cuts):
    if not isinstance(cuts, list) or not cuts:
        raise ValueError('expected a nonempty array of cuts')
    elapsed = 0
    captions = []
    for i, cut in enumerate(cuts, 1):
        start, end, caption = cut['start'], cut['end'], cut['caption']
        if not all(type(x) in (float, int) and math.isfinite(x) for x in (start, end)) or not 0 <= start < end:
            raise ValueError(f'cut {i}: expected start and end in seconds, 0 <= start < end')
        if not isinstance(caption, str) or not caption.strip() or len(caption.splitlines()) != 1:
            raise ValueError(f'cut {i}: expected a one-line caption')
        stop = elapsed + round((end - start) * 1000)
        if stop <= elapsed:
            raise ValueError(f'cut {i}: shorter than a millisecond')
        captions.append(f'{i}\n{timestamp(elapsed)} --> {timestamp(stop)}\n{caption}\n')
        elapsed = stop
    return elapsed / 1000, '\n'.join(captions)


def probe(path):
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_entries',
        'format=duration:stream=codec_type,width,height', '-of', 'json', str(path.resolve())]))
    video = next((s for s in info['streams'] if s['codec_type'] == 'video'), None)
    if not video:
        raise ValueError('missing video stream')
    audio = any(s['codec_type'] == 'audio' for s in info['streams'])
    return float(info['format']['duration']), (video['width'], video['height']), audio


def render(source, cuts, output, duration, captions, mute):
    subtitles = output.with_suffix('.srt')
    if output.suffix.lower() != '.mp4' or output.exists() or subtitles.exists():
        raise ValueError('choose new .mp4 and .srt paths')
    length, size, audio = probe(source)
    audio = audio and not mute
    filters, streams = [], []
    for i, cut in enumerate(cuts):
        if cut['end'] > length:
            raise ValueError(f'cut {i + 1} ends after the source')
        times = f"start={cut['start']}:end={cut['end']}"
        filters.append(f'[0:v:0]trim={times},setpts=PTS-STARTPTS[v{i}]')
        streams.append(f'[v{i}]')
        if audio:
            filters.append(f'[0:a:0]atrim={times},asetpts=PTS-STARTPTS[a{i}]')
            streams.append(f'[a{i}]')
    filters.append(''.join(streams) + f'concat=n={len(cuts)}:v=1:a={int(audio)}[v]' + ('[a]' if audio else ''))
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-n', '-protocol_whitelist', 'file', '-i', str(source.resolve()),
               '-filter_complex', ';'.join(filters), '-map', '[v]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p']
    if audio:
        command += ['-map', '[a]', '-c:a', 'aac']
    subprocess.run(command + ['-map_metadata', '-1', '-map_chapters', '-1', str(output.absolute())], check=True)
    actual, dimensions, sound = probe(output)
    if abs(actual - duration) > 0.25 or size != dimensions or sound != audio:
        raise ValueError(f'check output: {actual}s, {dimensions}, audio={sound}; expected {duration}s, {size}, audio={audio}')
    with subtitles.open('x', encoding='utf-8') as target:
        target.write(captions)
    print(f'PASS: {actual}s, {dimensions}, audio={sound}; {output}, {subtitles}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('cuts', type=Path)
    parser.add_argument('--render', type=Path, metavar='NEW.mp4')
    parser.add_argument('--mute', action='store_true')
    args = parser.parse_args()
    try:
        cuts = json.loads(args.cuts.read_text(encoding='utf-8'))
        duration, captions = timeline(cuts)
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
        print(captions)
        if args.render:
            render(args.source, cuts, args.render, duration, captions, args.mute)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
