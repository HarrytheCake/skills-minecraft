"""Local protocol and media fixtures only. No OBS profile or live source."""
import base64
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

SCRIPTS = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-recording/scripts'
sys.path.insert(0, str(SCRIPTS))
import obs_take as obs


def text(op, data):
    payload = json.dumps(dict(op=op, d=data)).encode()
    return b'\x81\x7e' + struct.pack('>H', len(payload)) + payload


def sent(frame):
    assert frame[1] & 128
    start = 2 if frame[1] < 254 else 4
    mask = frame[start:start + 4]
    return json.loads(bytes(b ^ mask[i % 4] for i, b in enumerate(frame[start + 4:])))


class ObsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.window = 'Minecraft:GLFW30:javaw.exe'
        self.settings = dict(window=self.window, priority=1, capture_mode='window', capture_audio=True)
        self.state = dict(
            GetStreamStatus=dict(outputActive=False), GetVirtualCamStatus=dict(outputActive=False),
            GetSceneList=dict(currentProgramSceneName='Take', scenes=[{}]),
            GetStudioModeEnabled=dict(studioModeEnabled=False),
            GetSceneItemList=dict(sceneItems=[dict(sceneItemEnabled=True, sourceName='Game')]),
            GetInputList=dict(inputs=[dict(inputName='Game')]), GetSpecialInputs=dict(mic1=None),
            GetInputSettings=dict(inputKind='game_capture', inputSettings=self.settings),
            GetSourceActive=dict(videoActive=True), GetInputMute=dict(inputMuted=False),
            GetSourceFilterList=dict(filters=[]), GetRecordDirectory=dict(recordDirectory=str(self.root)),
            GetStats=dict(outputSkippedFrames=0, renderSkippedFrames=0),
            GetRecordStatus=dict(outputActive=False), StopRecord=dict(outputPath=str(self.root / 'new.mkv')))
        self.calls = []
        self.client = object.__new__(obs.Obs)
        self.client.stopped = self.client.changed = False
        self.client.call = Mock(side_effect=self.handle)

    def handle(self, request, **fields):
        self.calls.append(request)
        if request == 'StartRecord':
            self.state['GetRecordStatus'] = dict(outputActive=True, outputDuration=1000, outputPaused=False)
            return {}
        if request == 'StopRecord':
            self.client.stopped = True
            self.client.finished_path = Path(self.state[request]['outputPath'])
            self.state['GetRecordStatus'] = dict(outputActive=False)
        return self.state[request]

    def check(self):
        obs.check_scene(self.client, 'Take', 'Game', self.window, self.root)

    def test_offline_default(self):
        with patch.object(socket, 'create_connection') as dial:
            with patch.object(sys, 'argv', ['obs_take.py', '--scene', 'Take', '--source', 'Game',
                     '--pid', '1234', '--window', self.window, '--directory', str(self.root), '--seconds', '2']):
                obs.main()
            dial.assert_not_called()

    def test_auth_masking_events_ping_and_correlation(self):
        accept = base64.b64encode(hashlib.sha1(base64.b64encode(b'x'*16) + obs.ws.MAGIC).digest())
        wire = (b'HTTP/1.1 101 OK\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Accept: '
                + accept + b'\r\n\r\n' + text(0, dict(rpcVersion=1, authentication=dict(salt='salt', challenge='nonce')))
                + text(2, dict(negotiatedRpcVersion=1)) + b'\x89\x01p' + text(5, dict(eventType='SceneCreated'))
                + text(7, dict(requestId='1', requestType='GetVersion', requestStatus=dict(result=True), responseData={'ok':1}))
                + text(7, dict(requestId='3', requestType='StartRecord', requestStatus=dict(result=True))))
        sock = Mock()
        with patch.object(obs.ws.os, 'urandom', side_effect=lambda n: b'x'*n):
            client = obs.Obs(sock, io.BytesIO(wire), 'secret')
            self.assertEqual(client.call('GetVersion'), {'ok':1})
            self.assertTrue(client.changed)
            with self.assertRaises(ValueError):
                client.call('StartRecord')
        packets = [args[0][0] for args in sock.sendall.call_args_list]
        proof = base64.b64encode(hashlib.sha256(b'secretsalt').digest())
        self.assertEqual(sent(packets[1])['d']['authentication'], base64.b64encode(hashlib.sha256(proof+b'nonce').digest()).decode())
        self.assertEqual(packets[3][0], 0x8a)

    def test_wrong_capture_source_or_idle_state_refused_before_start(self):
        for target, change in [(self.settings, dict(priority=0)), (self.settings, dict(window='Other:GLFW30:javaw.exe')),
                (self.settings, dict(capture_audio=False)), (self.settings, dict(capture_mode='any_fullscreen')),
                (self.settings, dict(capture_overlays=True)), (self.state, dict(GetSpecialInputs={'desktop1':'Desktop'})),
                (self.state, dict(GetStreamStatus={'outputActive': True})), (self.state, dict(GetRecordStatus={'outputActive': True})),
                (self.state, dict(GetSceneItemList={'sceneItems':[{},{}]})), (self.state, dict(GetInputList={'inputs':[{},{}]})),
                (self.state, dict(GetInputSettings={'inputKind':'monitor_capture','inputSettings':self.settings})),
                (self.state, dict(GetRecordDirectory={'recordDirectory':str(self.root.parent)}))]:
            with self.subTest(change=change), patch.dict(target, change), self.assertRaises(ValueError):
                obs.take(self.client, 1, self.check)
        self.assertNotIn('StartRecord', self.calls)
        self.assertNotIn('StopRecord', self.calls)

    def timed_take(self, seconds, durations, **status):
        self.clock = 0
        readings = iter(durations)

        def advance(delay):
            self.clock += delay
            current = self.state['GetRecordStatus']
            current.update(status, outputDuration=next(readings))

        with patch.object(time, 'monotonic', side_effect=lambda: self.clock), patch.object(time, 'sleep', advance):
            return obs.take(self.client, seconds, self.check)

    def test_reject_remote_and_redirected_paths_before_access(self):
        drive = 'x:' + r'\takes\private'
        for raw, kind, redirect in [(r'\\host\share\takes', 3, None), ('//?/' + drive, 3, None),
                                    (drive, 4, None), (drive, 0, None), (drive, 3, 'takes'),
                                    (drive, 3, 'private'), (drive, 3, 'clip.mkv')]:
            path = PureWindowsPath(raw)
            kernel = Mock()
            kernel.GetDriveTypeW.return_value = kind
            def attributes(name):
                self.assertEqual(kind, 3)
                self.assertEqual(PureWindowsPath(name).drive.lower(), 'x:')
                self.assertNotIn(redirect, PureWindowsPath(name).parts[:-1])
                return 0x410 if PureWindowsPath(name).name == redirect else 0x10
            kernel.GetFileAttributesW.side_effect = attributes
            with self.subTest(raw=raw, kind=kind, redirect=redirect), patch.object(obs, 'Path', PureWindowsPath), \
                    patch.object(obs.os, 'name', 'nt'), patch.object(obs.ctypes, 'WinDLL', create=True, return_value=kernel), \
                    patch.object(PureWindowsPath, 'resolve', create=True, side_effect=AssertionError('resolved')), \
                    patch.object(PureWindowsPath, 'is_dir', create=True, side_effect=AssertionError('probed')):
                if redirect != 'clip.mkv':
                    argv = ['obs_take.py', '--scene', 'Take', '--source', 'Game', '--pid', '1', '--window', self.window,
                            '--directory', raw, '--seconds', '1', '--check']
                    with patch.object(sys, 'argv', argv), patch.dict(obs.os.environ, OBS_WEBSOCKET_PASSWORD='fake'), \
                            patch.object(sys, 'stderr', io.StringIO()), patch.object(socket, 'create_connection',
                            side_effect=AssertionError('connected')), self.assertRaises(SystemExit):
                        obs.main()
                    self.state['GetRecordDirectory']['recordDirectory'] = raw
                    with self.assertRaises(ValueError):
                        obs.check_scene(self.client, 'Take', 'Game', self.window, path)
                with self.assertRaises(ValueError):
                    obs.verify(path / 'clip.mkv', path, set(), 1)
                if raw.startswith('\\\\'):
                    kernel.GetDriveTypeW.assert_not_called()

    def test_no_scene_poll_at_expiry_or_after_slow_request(self):
        for seconds in (1, 2):
            with self.subTest(seconds=seconds):
                self.client.stopped = False
                self.calls.clear()
                def slow(request, **fields):
                    if self.state['GetRecordStatus']['outputActive'] and request == 'GetStreamStatus':
                        self.clock += 1
                    return self.handle(request, **fields)
                self.client.call.side_effect = slow
                self.timed_take(seconds, [1000, 2000])
                self.assertEqual(self.clock, seconds)
                self.assertEqual(self.calls.count('GetVirtualCamStatus'), 1)  # preflight only
                self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_pause_at_deadline_still_fails_and_stops(self):
        with self.assertRaisesRegex(ValueError, 'paused'):
            self.timed_take(1, [0], outputPaused=True)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_bounded_take_and_cleanup(self):
        self.assertEqual(self.timed_take(1, [1000]), self.root / 'new.mkv')
        self.assertEqual(self.clock, 1)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_encoder_warmup_does_not_extend_capture_while_frames_are_buffered(self):
        readings = [0] + list(range(566, 11000, 1000))
        self.assertEqual(self.timed_take(12, readings), self.root / 'new.mkv')
        self.assertEqual(self.client.elapsed, 10566)
        self.assertEqual(self.clock, 12)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_startup_with_no_output_times_out(self):
        with self.assertRaisesRegex(ValueError, 'no video output'):
            self.timed_take(12, [0, 0, 0])
        self.assertEqual(self.clock, 3)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_stall_counter_resets_when_output_resumes(self):
        self.timed_take(6, [1000, 1000, 3000, 3000, 3000, 5000])
        self.assertEqual(self.clock, 6)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_repeated_stall_stops_owned_take(self):
        with self.assertRaisesRegex(ValueError, 'stalled'):
            self.timed_take(12, [1000, 1000, 1000, 1000])
        self.assertEqual(self.clock, 4)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_output_on_third_check_is_not_a_stall(self):
        self.timed_take(4, [0, 0, 16, 1016])
        self.assertEqual(self.clock, 4)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_short_take_stops_on_time_even_if_encoder_is_buffering(self):
        self.timed_take(1, [0])
        self.assertEqual(self.clock, 1)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_pause_during_warmup_stops_immediately(self):
        with self.assertRaisesRegex(ValueError, 'paused'):
            self.timed_take(12, [0], outputPaused=True)
        self.assertEqual(self.clock, 1)
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_duration_rollback_never_stops_replacement(self):
        with self.assertRaisesRegex(ValueError, 'replaced'):
            self.timed_take(12, [1000, 0])
        self.assertNotIn('StopRecord', self.calls)

    def test_stop_owned_take_on_interruption_but_not_replacement(self):
        for replaced in (False, True):
            self.client.stopped = False
            self.state['GetRecordStatus'] = dict(outputActive=False)
            self.calls.clear()
            def interrupt(_):
                self.client.stopped = replaced
                raise KeyboardInterrupt
            with patch.object(time, 'sleep', side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
                obs.take(self.client, 1, self.check)
            self.assertEqual(self.calls.count('StopRecord'), int(not replaced))

    def test_queued_external_restart_is_drained_before_cleanup(self):
        self.stop_wire(
            text(5, dict(eventType='RecordStateChanged', eventData={'outputState':'OBS_WEBSOCKET_OUTPUT_STOPPED'})),
            text(5, dict(eventType='RecordStateChanged', eventData={'outputState':'OBS_WEBSOCKET_OUTPUT_STARTED'})),
            text(7, dict(requestId='1', requestType='GetRecordStatus', requestStatus=dict(result=True),
                         responseData=dict(outputActive=True, outputDuration=2000))))
        self.assertIsNone(self.client.stop_owned())
        self.assertTrue(self.client.stopped)
        self.assertEqual(self.client.sock.sendall.call_count, 1)

    def stop_wire(self, *events):
        self.client.sock = Mock()
        self.client.sequence = self.client.elapsed = 0
        self.client.finished_path = None
        self.client.reader = io.BytesIO(b''.join(events))
        del self.client.call

    def test_stop_ack_is_not_finalization(self):
        path = self.root / 'new.mp4'
        def reply(n, name, **data):
            return text(7, dict(requestId=str(n), requestType=name, requestStatus=dict(result=True), responseData=data))
        self.stop_wire(
            reply(1, 'GetRecordStatus', outputActive=True, outputDuration=10566),
            reply(2, 'StopRecord', outputPath=str(path)),
            text(5, dict(eventType='RecordStateChanged', eventData=dict(outputState='OBS_WEBSOCKET_OUTPUT_STOPPING'))),
            reply(3, 'GetRecordStatus', outputActive=False),
            text(5, dict(eventType='RecordStateChanged', eventData=dict(outputState='OBS_WEBSOCKET_OUTPUT_STOPPED',
                                                                      outputPath=str(path)))),
            reply(4, 'GetRecordStatus', outputActive=False))
        with patch.object(time, 'sleep'):
            self.assertEqual(self.client.stop_owned(), path)
        self.assertEqual([sent(c.args[0])['d']['requestType'] for c in self.client.sock.sendall.call_args_list],
                         ['GetRecordStatus', 'StopRecord', 'GetRecordStatus', 'GetRecordStatus'])

    def test_mismatched_stop_event_refuses_handoff(self):
        def stop(request, **fields):
            result = self.handle(request, **fields)
            if request == 'StopRecord':
                self.client.finished_path = self.root / 'different.mkv'
            return result
        self.client.call.side_effect = stop
        with self.assertRaisesRegex(ValueError, 'unconfirmed'):
            self.timed_take(1, [1000])
        self.assertEqual(self.calls.count('StopRecord'), 1)

    def test_missing_finalization_times_out_without_repeating_stop(self):
        self.client.elapsed = 0
        self.state['GetRecordStatus'] = dict(outputActive=True, outputDuration=1000)
        def stop(request, **fields):
            result = self.handle(request, **fields)
            if request == 'StopRecord':
                self.client.finished_path = None
            return result
        self.client.call.side_effect = stop
        with patch.object(time, 'monotonic', side_effect=[0, 1, 20]), patch.object(time, 'sleep'):
            with self.assertRaisesRegex(ValueError, 'unconfirmed'):
                self.client.stop_owned()
        self.assertEqual(self.calls.count('StopRecord'), 1)
        self.assertEqual(self.calls.count('GetRecordStatus'), 2)

    def test_unknown_start_does_not_issue_a_blind_stop(self):
        def lose_response(request, **fields):
            if request == 'StartRecord':
                raise TimeoutError
            return self.handle(request, **fields)
        self.client.call.side_effect = lose_response
        with self.assertRaisesRegex(ValueError, 'start unconfirmed'):
            obs.take(self.client, 1, self.check)
        self.assertNotIn('StopRecord', self.calls)

    def test_window_identity_offline(self):
        for selector in ('IDE:GLFW30:javaw.exe', 'Minecraft:GLFW30:obs64.exe', 'Minecraft:OTHER:java.exe'):
            with self.assertRaises(ValueError):
                obs.check_window(selector, 1)
        user, kernel = Mock(), Mock()
        user.FindWindowExW.side_effect = [5, 6, 5, 0, 5, 0]
        user.GetWindowThreadProcessId.side_effect = lambda _, pid: setattr(pid._obj, 'value', 12)
        kernel.OpenProcess.return_value = 30
        def image(_, flags, name, size):
            name.value = 'javaw.exe'
            return True
        kernel.QueryFullProcessImageNameW.side_effect = image
        with patch.object(obs.ctypes, 'WinDLL', create=True, side_effect=[user,kernel]*3), patch.object(obs.os, 'name', 'nt'):
            with self.assertRaisesRegex(ValueError, 'ambiguous'):
                obs.check_window(self.window, 12)
            with self.assertRaisesRegex(ValueError, 'changed'):
                obs.check_window(self.window, 13)
            with patch.object(obs, 'Path', return_value=Mock(name='ignored')) as path:
                path.return_value.name = 'javaw.exe'
                obs.check_window(self.window, 12)
            kernel.CloseHandle.assert_called_once()

    def test_internal_packet_gap_rejected(self):
        path = self.root / 'missing.mkv'
        path.touch()
        meta = dict(streams=[dict(codec_type='video'),dict(codec_type='audio')], packets=[
            dict(stream_index=i, pts_time=j/10) for i in range(2) for j in range(10) if not (i == 1 and 2 < j < 8)])
        with patch.object(subprocess, 'run', return_value=Mock(stdout=json.dumps(meta), stderr=b'')):
            with self.assertRaisesRegex(ValueError, 'packet gap'):
                obs.verify(path, self.root, set(), 1)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_mp4_with_discarded_video_frame_rejected(self):
        source = self.root / 'source.mp4'
        cut = self.root / 'cut.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=30',
                        '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'libx264', '-bf', '0',
                        '-c:a', 'aac', str(source)], check=True)
        obs.verify(source, self.root, set(), 1)
        # The edit list hides one frame but the MP4 still declares all 30 samples.
        subprocess.run(['ffmpeg', '-v', 'error', '-ss', '0.033333', '-i', str(source),
                        '-c', 'copy', str(cut)], check=True)
        with self.assertRaisesRegex(ValueError, 'decoded frame count'):
            obs.verify(cut, self.root, set(), 1)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_real_av_and_rejections(self):
        for sample in ('sine', 'anullsrc'):
            path = self.root / (sample+'.mkv')
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=160x90:r=30','-f','lavfi',
                            '-i',sample,'-t','1','-c:v','libx264','-c:a','aac',str(path)], check=True)
            if sample == 'sine':
                obs.verify(path, self.root, set(), 1)
            else:
                with self.assertRaises(ValueError):
                    obs.verify(path, self.root, set(), 1)
            with self.assertRaises(ValueError):
                obs.verify(path, self.root, {path.name}, 1)
            with self.assertRaises(ValueError):
                obs.verify(path, self.root, set(), 4)
