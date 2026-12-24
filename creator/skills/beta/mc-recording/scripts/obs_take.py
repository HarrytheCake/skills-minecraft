"""Check or record a dedicated Minecraft-only OBS Studio scene via local obs-websocket v5."""
import argparse
import base64
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import socket
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also works under python -I
import preview_socket as ws


# OBS Studio 31 window_priority and obs-websocket v5 EventSubscription.
MATCH_TITLE = 1
GENERAL, CONFIG, SCENES, INPUTS, TRANSITIONS, FILTERS, OUTPUTS, ITEMS = (1 << n for n in range(8))
WATCH = GENERAL | CONFIG | SCENES | INPUTS | TRANSITIONS | FILTERS | OUTPUTS | ITEMS


def check_window(selector, expected_pid):
    match = re.fullmatch(r'(Minecraft(?:\*|\s[^:]*|\* [^:]*)?):(GLFW30|LWJGL):(javaw?\.exe)', selector, re.I)
    if not match or expected_pid < 1 or os.name != 'nt':
        raise ValueError('require a Windows Minecraft Java window and its process ID')
    title, kind, exe = match.groups()
    title = title.replace('#3A', ':').replace('#22', '#')
    user = ctypes.WinDLL('user32')
    kernel = ctypes.WinDLL('kernel32')
    find = user.FindWindowExW
    find.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    find.restype = wintypes.HWND
    window = find(None, None, kind, title)
    if not window or find(None, window, kind, title):
        raise ValueError('game window missing or ambiguous')
    pid = wintypes.DWORD()
    user.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(pid))
    if pid.value != expected_pid or not user.IsWindowVisible(wintypes.HWND(window)):
        raise ValueError('game process changed or window hidden')
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ValueError('cannot verify the game executable')
    try:
        size = wintypes.DWORD(32768)
        name = ctypes.create_unicode_buffer(size.value)
        if (not kernel.QueryFullProcessImageNameW(wintypes.HANDLE(handle), 0, name, ctypes.byref(size))
                or Path(name.value).name.lower() != exe.lower()):
            raise ValueError('game executable mismatch')
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


def local_path(path, *, recording=False):
    if not path.is_absolute():
        raise ValueError('require an absolute local path')
    if os.name != 'nt':  # portable offline media checks
        return path.resolve()
    target = PureWindowsPath(path)
    if (not re.fullmatch('[a-zA-Z]:', target.drive) or not target.is_absolute()
            or any(':' in part or part.endswith(('.', ' ')) for part in target.parts[1:])):
        raise ValueError('require an absolute local drive path without redirects')
    kernel = ctypes.WinDLL('kernel32')
    drive = kernel.GetDriveTypeW
    drive.argtypes, drive.restype = [wintypes.LPCWSTR], wintypes.UINT
    if drive(target.anchor) not in (2, 3, 6):  # removable, fixed or RAM disk
        raise ValueError('require a known local drive')
    attributes = kernel.GetFileAttributesW
    attributes.argtypes, attributes.restype = [wintypes.LPCWSTR], wintypes.DWORD
    # Check each parent before asking about its child. Never resolve through a reparse point.
    for node in [*reversed(target.parents), target]:
        flags = attributes(str(node))
        if flags & 0x400 or bool(flags & 0x10) != (node != target or not recording):
            raise ValueError('require an existing local path without redirects')
    return path


class PollExpired(Exception):
    """No time left to issue another scene request."""


class Obs:
    scene_deadline = None

    def __init__(self, sock, reader, password):
        self.sock, self.reader = sock, reader
        self.sequence = 0
        self.changed = self.stopped = False
        self.finished_path = None
        ws.upgrade(sock, reader, 4455)
        hello = self.read(0)
        if not password or 'authentication' not in hello or hello['rpcVersion'] < 1:
            raise ValueError('require local OBS v5 with authentication enabled')
        auth = hello['authentication']

        def digest(text):
            return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()

        proof = digest(digest(password + auth['salt']) + auth['challenge'])
        self.send(1, dict(rpcVersion=1, authentication=proof, eventSubscriptions=WATCH))
        if self.read(2)['negotiatedRpcVersion'] != 1:
            raise ValueError('unsupported OBS protocol')

    def send(self, op, data):
        ws.send(self.sock, json.dumps(dict(op=op, d=data)).encode())

    def read(self, op):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            code, data = ws.receive(self.reader, self.sock)
            if code in (0x89, 0x8a):
                continue
            if code != 0x81:
                raise ValueError('expected OBS JSON')
            msg = json.loads(data)
            if msg['op'] == op:
                return msg['d']
            if msg['op'] != 5:
                raise ValueError('unexpected OBS response')
            event = msg['d']
            if event['eventType'] == 'RecordStateChanged':
                state = event['eventData']['outputState']
                if state in ('OBS_WEBSOCKET_OUTPUT_STOPPING', 'OBS_WEBSOCKET_OUTPUT_STOPPED'):
                    self.stopped = True
                if state == 'OBS_WEBSOCKET_OUTPUT_STOPPED' and event['eventData'].get('outputPath'):
                    self.finished_path = Path(event['eventData']['outputPath'])
                if self.stopped and state in ('OBS_WEBSOCKET_OUTPUT_STARTING', 'OBS_WEBSOCKET_OUTPUT_STARTED'):
                    self.changed = True
            elif event['eventType'] not in ('InputActiveStateChanged', 'InputShowStateChanged'):
                self.changed = True
        raise ValueError('OBS reply timed out')

    def call(self, request, **fields):
        self.sequence += 1
        key = str(self.sequence)
        self.send(6, dict(requestId=key, requestType=request, requestData=fields))
        reply = self.read(7)
        if (reply['requestId'] != key or reply['requestType'] != request
                or reply['requestStatus']['result'] is not True):
            raise ValueError(f'OBS refused or mismatched {request}')
        return reply.get('responseData', {})

    def require_idle(self):
        if self.call('GetRecordStatus')['outputActive'] or self.changed or self.stopped:
            raise ValueError('another recording or state change detected; leaving OBS alone')

    def start(self):
        self.require_idle()
        self.elapsed = 0
        try:
            self.call('StartRecord')
        except (Exception, KeyboardInterrupt) as exc:
            raise ValueError('start unconfirmed; check OBS immediately, do not retry blindly') from exc

    def progress(self):
        status = self.call('GetRecordStatus')
        if self.stopped or not status['outputActive'] or status['outputDuration'] < self.elapsed:
            self.stopped = True
            raise ValueError('recording ended or was replaced; inspect OBS')
        if status['outputPaused']:
            raise ValueError('recording paused')
        self.elapsed = status['outputDuration']
        return status

    def stop_owned(self, status=None):
        # Drain any queued stop/restart events before deciding whether we still own this take.
        if self.stopped:
            return None
        try:
            if status is None:
                status = self.call('GetRecordStatus')
            if self.stopped or not status['outputActive'] or status['outputDuration'] < self.elapsed:
                return None
            # StopRecord acknowledges the request before OBS has flushed the encoder and closed the file.
            path = Path(self.call('StopRecord')['outputPath'])
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                active = self.call('GetRecordStatus')['outputActive']
                if self.finished_path is not None:
                    if active or self.finished_path != path:
                        raise ValueError('recording restarted or output path changed')
                    return path
                time.sleep(0.1)
            raise TimeoutError('no recording completion event')
        except (Exception, KeyboardInterrupt) as exc:
            raise ValueError('stop unconfirmed; check OBS immediately, do not retry blindly') from exc


def check_scene(obs, scene, source, window, directory):
    def call(request, **fields):
        if obs.scene_deadline is not None and time.monotonic() >= obs.scene_deadline:
            raise PollExpired
        return obs.call(request, **fields)

    if call('GetStreamStatus')['outputActive'] or call('GetVirtualCamStatus')['outputActive']:
        raise ValueError('stream or virtual camera active')
    scenes = call('GetSceneList')
    if (scenes['currentProgramSceneName'] != scene or len(scenes['scenes']) != 1
            or call('GetStudioModeEnabled')['studioModeEnabled']):
        raise ValueError('use a dedicated single program scene with studio mode off')
    items = call('GetSceneItemList', sceneName=scene)['sceneItems']
    inputs = call('GetInputList')['inputs']
    if (len(items) != 1 or not items[0]['sceneItemEnabled'] or items[0]['sourceName'] != source
            or len(inputs) != 1 or inputs[0]['inputName'] != source or any(call('GetSpecialInputs').values())):
        raise ValueError('require one enabled game input and no desktop, mic or other inputs')
    cfg = call('GetInputSettings', inputName=source)
    settings = cfg['inputSettings']
    kind = cfg['inputKind']
    if (kind not in ('game_capture', 'window_capture')
            or (kind == 'game_capture' and settings.get('capture_mode') != 'window')
            or settings.get('window') != window
            or settings.get('priority') != MATCH_TITLE or settings.get('capture_overlays')
            or settings.get('capture_audio') is not True):
        raise ValueError('require the exact Java game window, title match, no overlays and Capture Audio')
    if (not call('GetSourceActive', sourceName=source)['videoActive']
            or call('GetInputMute', inputName=source)['inputMuted']
            or any(call('GetSourceFilterList', sourceName=name)['filters'] for name in (source, scene))):
        raise ValueError('inactive, muted or filtered source/scene')
    if local_path(Path(call('GetRecordDirectory')['recordDirectory'])) != directory:
        raise ValueError('unexpected recording directory')
    if obs.changed or obs.stopped:
        raise ValueError('OBS state changed during the take; inspect locally')


def take(obs, seconds, check):
    obs.require_idle()
    check()
    before = obs.call('GetStats')
    final_status = None
    obs.start()
    try:
        # OBS counts encoded frames, not capture time. Buffered frames flush after StopRecord.
        started = time.monotonic()
        deadline = started + seconds
        unchanged = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(1, remaining))
            previous = obs.elapsed
            status = obs.progress()
            now = time.monotonic()
            if now >= deadline:
                final_status = status  # already drained events; no intervening scene requests
            if not obs.elapsed and now - started >= 3:
                raise ValueError('no video output after 3 seconds; check the OBS encoder')
            unchanged = unchanged + 1 if obs.elapsed == previous else 0
            if unchanged >= 3:
                raise ValueError('recording stalled for three consecutive checks')
            if final_status is not None:
                break
            obs.scene_deadline = deadline
            try:
                check()
            except PollExpired:
                pass  # finish with a fresh ownership and progress check
            finally:
                obs.scene_deadline = None
    finally:
        path = obs.stop_owned(final_status)
    if path is None or obs.changed:
        raise ValueError('recording changed; inspect OBS')
    after = obs.call('GetStats')
    for field in ('renderSkippedFrames', 'outputSkippedFrames'):
        if after[field] > before[field]:
            raise ValueError('OBS skipped frames; inspect the local file before retaking')
    return path


def verify(path, directory, old, seconds):
    if (local_path(path, recording=True).parent != directory or path.name in old
            or path.is_symlink() or not path.is_file() or path.suffix.lower() not in ('.mkv', '.mp4', '.mov')):
        raise ValueError('expected a new local recording in the approved directory')
    args = ['-v', 'error', '-protocol_whitelist', 'file', '-format_whitelist', 'matroska,webm,mov,mp4,m4a,3gp,3g2,mj2']
    result = subprocess.run(['ffprobe', *args, '-show_entries', 'stream=codec_type,nb_frames:packet=stream_index,pts_time',
                             '-of', 'json', str(path)], check=True, capture_output=True, timeout=60)
    info = json.loads(result.stdout)
    if result.stderr or sorted(s['codec_type'] for s in info['streams']) != ['audio', 'video']:
        raise ValueError('require one game video and one audio stream')
    bounds = []
    for i in (0, 1):
        pts = sorted(float(p['pts_time']) for p in info['packets'] if p['stream_index'] == i)
        if (not pts or not (abs(pts[0]) <= .25 and abs(pts[-1] - seconds) <= .5)
                or any(not 0 <= b - a <= .25 for a, b in zip(pts, pts[1:]))):
            raise ValueError('unexpected audio/video bounds or packet gap; review sync and duration')
        bounds.append((pts[0], pts[-1]))
    if any(abs(a - b) > .15 for a, b in zip(*bounds)):
        raise ValueError('audio/video timestamps disagree; review sync')
    # Count displayed frames, not packets: a Hybrid MP4 can mark a final sample for discard.
    decoded = subprocess.run(['ffmpeg', *args, '-nostdin', '-nostats', '-xerror', '-progress', 'pipe:2',
                              '-i', str(path), '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'null', '-',
                              '-map', '0:a:0', '-t', str(seconds), '-ar', '8000', '-ac', '1', '-f', 's16le', 'pipe:1'],
                             capture_output=True, check=True, timeout=180)
    frames = re.findall(rb'^frame=\s*(\d+)', decoded.stderr, re.M)
    if not frames or b'progress=end' not in decoded.stderr or int(frames[-1]) < 1:
        raise ValueError('incomplete video decode')
    count = int(frames[-1])
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    if 'nb_frames' in video and count != int(video['nb_frames']):
        raise ValueError(f"decoded frame count {count} differs from declared {video['nb_frames']}")
    audio = decoded.stdout
    if not audio.strip(b'\0') or bytes(2 * 8000 * 2) in audio:
        raise ValueError('silent audio interval; inspect game sound and routing')
    print(f'PASS: {path.name}, {count} decoded frames and nonzero audio; check content, levels and cue sync manually')
    print(json.dumps(dict(source=path.name, seconds=seconds, audio='review-required', publish=False)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('scene', 'source', 'window'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--pid', type=int, required=True, help='approved Minecraft Java process ID')
    parser.add_argument('--directory', required=True, type=Path)
    parser.add_argument('--seconds', type=int, required=True, choices=range(1, 121), metavar='1..120')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--check', action='store_true')
    action.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if not args.record and not args.check:
        print('Preview only: no connection. Require isolated OBS with one Java window and game audio.')
        return
    password = os.environ.pop('OBS_WEBSOCKET_PASSWORD', None)
    try:
        directory = local_path(args.directory)
    except (OSError, ValueError):
        parser.error('require an existing absolute local recording directory without redirects')
    if not password or not directory.is_dir():
        parser.error('supply OBS_WEBSOCKET_PASSWORD and an existing absolute local recording directory')
    if not all(shutil.which(tool) for tool in ('ffprobe', 'ffmpeg')):
        parser.error('local FFmpeg and ffprobe required')
    try:
        old = {p.name for p in directory.iterdir()}
        with socket.create_connection(('127.0.0.1', 4455), timeout=5) as sock, sock.makefile('rb') as reader:
            obs = Obs(sock, reader, password)
            version = obs.call('GetVersion')
            if version.get('platform') != 'windows' or not version['obsWebSocketVersion'].startswith('5.'):
                raise ValueError('require a running Windows OBS Studio with obs-websocket v5')
            print('Connected: OBS Studio', version['obsVersion'])

            def check():
                check_window(args.window, args.pid)
                check_scene(obs, args.scene, args.source, args.window, directory)

            if args.check:
                check()
                obs.require_idle()
                print('Ready: scene configuration only; verify game and audio with a short sample')
                return
            path = take(obs, args.seconds, check)
        verify(path, directory, old, args.seconds)
    except (OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError, json.JSONDecodeError):
        parser.error('connection or media check failed; check OBS recording state immediately')
    except ValueError as exc:
        parser.error(str(exc) + '; check OBS before retrying')


if __name__ == '__main__':
    main()
