"""Send one reviewed, camera-only shot to a private game with the experimental export adapter."""
import argparse
import json
import math
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works under python -I
import preview_socket as ws
import record_take


def request(script, start, fps, frames, width):
    if (not math.isfinite(start) or start < 0 or not 1 <= fps <= 60 or not 1 <= frames <= 120 * fps
            or width not in (960, 1280, 1920)):
        raise ValueError('choose 1–60 fps, at most 120 seconds and a supported width')
    if set(script) != {'meta', 'timeline'} or 'triggers' in script['meta']:
        raise ValueError('use a new camera-only shot without rules or triggers')
    track, = script['timeline']['tracks']
    clip, = track['clips']
    begin = float(clip['start_time'])
    end = begin + float(clip['duration'])
    if track['type'] != 'CAMERA' or not (0 <= begin <= start and start + frames / fps <= end < math.inf):
        raise ValueError('the entire interval must be inside one camera clip')
    return dict(type='export.start', id=secrets.token_hex(16),
                data=dict(script=script, start=start, fps=fps, frames=frames, width=width))


def export(job):
    message = json.dumps(job, allow_nan=False).encode()
    token = ws.game_token()
    with socket.create_connection(ws.GAME, timeout=10) as sock, sock.makefile('rb') as reader:
        ws.connect(sock, reader, token)
        ws.send(sock, message)
        count = job['data']['frames']
        last = -1
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            opcode, payload = ws.receive(reader, sock)
            if opcode != 0x81:
                continue
            reply = json.loads(payload)
            if reply.get('id') != job['id']:
                continue
            data = reply['data']
            if reply['type'] != 'export.status' or data['state'] not in ('progress', 'done'):
                raise ValueError('native export refused or failed; check the local fork, world, script and FFmpeg')
            n = data['frames']
            if type(n) is not int or not 0 <= n <= count or n < last:
                raise ValueError('invalid export progress')
            if data['state'] == 'done':
                if n != count or not re.fullmatch(r'take-[0-9]+', data['take']):
                    raise ValueError('incomplete or unexpected take')
                return data['take']
            if n > last:
                print(f'Camera frames submitted: {n}/{count}', flush=True)
                last = n
                deadline = time.monotonic() + 60
    raise ValueError('export stalled; inspect the game before retrying')


def verify(root, take, existing, data):
    directory = root / take
    video = directory / 'camera.mp4'
    if (take in existing or not video.is_file() or video.is_symlink() or directory.is_symlink()
            or video.resolve().parent.parent != root.resolve()):
        raise ValueError('expected a new local camera export')
    width, count, fps = data['width'], data['frames'], data['fps']
    times = [round(i * 1000 / fps) for i in range(count)]
    duration = record_take.inspect(video, (width, width * 9 // 16), times, count / fps)
    print(f'PASS: {video}, {duration:.3f}s, {count} frames at {fps} fps, no audio; check framing and world motion')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot', type=Path)
    parser.add_argument('--game-dir', type=Path, required=True)
    parser.add_argument('--start', type=float, default=0)
    parser.add_argument('--fps', type=int, default=30)
    parser.add_argument('--frames', type=int, required=True)
    parser.add_argument('--width', type=int, default=1920)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    try:
        if not args.game_dir.is_absolute() or not args.game_dir.is_dir() or args.shot.stat().st_size > 65535:
            parser.error('choose the absolute game directory and a small local shot')
        script = json.loads(args.shot.read_text(encoding='utf-8'))
        job = request(script, args.start, args.fps, args.frames, args.width)
        if len(json.dumps(job, allow_nan=False)) > 65535:
            parser.error('reduce the shot to fit a single control message')
        if not args.record:
            print(f'Preview only: {args.frames} silent camera frames, {args.frames / args.fps:.3f}s; no connection')
            return
        if not shutil.which('ffprobe'):
            parser.error('ffprobe required')
        root = args.game_dir / 'camera-exports'
        if root.is_symlink() or root.resolve().parent != args.game_dir.resolve():
            parser.error('choose a local export directory inside the test instance')
        existing = {p.name for p in root.iterdir()} if root.exists() else set()
        verify(root, export(job), existing, job['data'])
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError):
        parser.error('check the camera-only shot, opt-in build, isolated game session, take and frame times')


if __name__ == '__main__':
    main()
