"""Save a bounded, silent ImmersiveCinematics H.264 preview. Preview only unless --record."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works under python -I
import preview_socket


def tag(file, timestamp, body):
    if len(body) >= 1 << 24:
        raise ValueError('frame too large')
    file.write(b'\x09' + len(body).to_bytes(3, 'big') + timestamp.to_bytes(3, 'big') + bytes(4))
    file.write(body)
    file.write(struct.pack('>I', 11 + len(body)))


def avc_header(units):
    sps = next((n for n in units if n[0] & 31 == 7), b'')
    pps = next((n for n in units if n[0] & 31 == 8), b'')
    if not (4 <= len(sps) <= 65535 and 0 < len(pps) <= 65535 and any(n[0] & 31 == 5 for n in units)):
        raise ValueError('expected inline H.264 parameters and an IDR frame')
    return (b'\x01' + sps[1:4] + b'\xff\xe1' + struct.pack('>H', len(sps)) + sps
            + b'\x01' + struct.pack('>H', len(pps)) + pps)


def capture(frames, file, seconds):
    # Raw Annex B loses timing on remux. FLV carries millisecond PTS; upstream baseline has no B-frames.
    file.write(b'FLV\x01\x01\x00\x00\x00\x09' + bytes(4))
    times = []
    for pts, size, key, payload in frames:
        if not times:
            if not key:
                continue
            start, dimensions = pts, size
        ms = round((pts - start) / 1000)
        if size != dimensions or (times and not 0 < ms - times[-1] <= 250):
            raise ValueError('preview changed dimensions, stalled or lost timing; retake')
        if ms >= seconds * 1000:
            if len(times) < 2:
                raise ValueError('too few frames')
            return dimensions, times
        units = [n for n in re.split(rb'\x00\x00\x00?\x01', payload) if n]
        if not units or not any(n[0] & 31 in (1, 5) for n in units):
            raise ValueError('missing H.264 picture')
        if key:
            params = avc_header(units)
            if not times:
                initial = params
                tag(file, 0, b'\x17' + bytes(4) + params)
            elif params != initial:
                raise ValueError('preview encoder changed; retake')
        picture = b''.join(struct.pack('>I', len(n)) + n for n in units if n[0] & 31 not in (7, 8, 9))
        tag(file, ms, (b'\x17' if key else b'\x27') + b'\x01' + bytes(3) + picture)
        times.append(ms)
    raise ValueError('incomplete preview; no take saved')


def inspect(movie, dimensions, times, seconds):
    result = subprocess.run(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_entries',
                             'format=duration:stream=codec_name,width,height:frame=best_effort_timestamp_time',
                             '-of', 'json', str(movie)], capture_output=True, check=True, timeout=120)
    data = json.loads(result.stdout)
    streams = data['streams']
    duration = float(data['format']['duration'])
    actual = [round(float(f['best_effort_timestamp_time']) * 1000) for f in data['frames']]
    if (result.stderr or len(streams) != 1 or streams[0]['codec_name'] != 'h264'
            or (streams[0]['width'], streams[0]['height']) != dimensions or actual != times
            or not abs(duration - seconds) <= 0.1):
        raise ValueError('decoded video, timing or stream check failed; retake')
    return duration


def record(output, seconds):
    if not 1 <= seconds <= 120 or output.suffix.lower() != '.mp4' or output.exists() or output.is_symlink():
        raise ValueError('choose 1–120 seconds and a new .mp4')
    if not all(shutil.which(name) for name in ('ffmpeg', 'ffprobe')):
        raise ValueError('install FFmpeg and ffprobe locally first')
    with tempfile.TemporaryDirectory(dir=output.absolute().parent) as folder:
        source, movie = Path(folder) / 'take.flv', Path(folder) / 'take.mp4'
        with source.open('xb') as file, closing(preview_socket.frames(seconds)) as frames:
            dimensions, times = capture(frames, file, seconds)
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-xerror', '-protocol_whitelist', 'file',
                        '-f', 'flv', '-i', str(source), '-map', '0:v:0', '-c:v', 'copy', '-an',
                        '-map_metadata', '-1', str(movie)], check=True, timeout=120)
        duration = inspect(movie, dimensions, times, seconds)
        with movie.open('rb') as src, output.open('xb') as dest:
            shutil.copyfileobj(src, dest)
    longest = max(b - a for a, b in zip(times, times[1:]))
    print(f'PASS: {duration:.3f}s, {dimensions}, {len(times)} frames, max gap {longest}ms, no audio')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=int, required=True, choices=range(1, 121), metavar='1..120')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if not args.record:
        print(f'Preview only: local game WebUI, {args.seconds}s from first keyframe, HUD possible, no audio; no connection')
        return
    try:
        record(args.output, args.seconds)
    except (OSError, subprocess.SubprocessError):
        parser.error('check local game connection, token file, output directory and FFmpeg tools')
    except (ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
