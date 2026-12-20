"""Offline control replies and real lossless media; no game or live WebUI."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-recording/scripts'
sys.path.insert(0, str(SCRIPTS))
import native_take as native


class NativeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.track = dict(type='CAMERA', clips=[dict(start_time=1, duration=2)])
        self.script = dict(meta={'id':'shot'}, timeline=dict(tracks=[self.track]))
        self.job = native.request(self.script, 1, 24, 48, 960)

    def test_one_camera_interval_only(self):
        for start, fps, frames in [(0,24,48), (float('nan'),24,48), (1,24,49), (1,0,48), (1,24,0)]:
            with self.assertRaises(ValueError):
                native.request(self.script, start, fps, frames, 960)
        for obj, change in [(self.script, dict(rules=[{}])), (self.script['meta'], dict(triggers=[{}])),
                            (self.track, dict(type='EVENT')), (self.track, dict(clips=[]))]:
            with patch.dict(obj, change), self.assertRaises(ValueError):
                native.request(self.script, 1, 24, 48, 960)

    def test_offline_mode(self):
        shot = self.root / 'shot.json'
        shot.write_text(json.dumps(self.script))
        with patch.object(native.ws, 'game_token') as token, patch.object(sys, 'argv', [
                'native_take.py', str(shot), '--game-dir', str(self.root), '--start','1', '--frames','30']):
            native.main()
            token.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [shot])

    def test_session_progress_and_rejections(self):
        def status(n, state='progress', take='take-22'):
            return 0x81, json.dumps(dict(type='export.status',id=self.job['id'],data=dict(frames=n,state=state,take=take)))
        def simulate(*items):
            with patch.object(native.ws, 'game_token', return_value=b'a'*64), patch.object(native.ws, 'connect'), \
                    patch.object(native.socket,'create_connection') as dial, patch.object(native.ws, 'send') as send, \
                    patch.object(native.ws, 'receive', side_effect=items):
                name = native.export(self.job)
                dial.assert_called_once_with(('127.0.0.1',8765), timeout=10)
                self.assertEqual(json.loads(send.call_args.args[1]), self.job)
                return name
        self.assertEqual(simulate((0x82,b'preview'),(0x81,b'{}'),status(1),status(48,'done')), 'take-22')
        for items in [(status(25),status(24)), (status(47,'done'),), (status(48,'done','../x'),), (status(0,'error'),)]:
            with self.assertRaises(ValueError):
                simulate(*items)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'requires FFmpeg')
    def test_lossless_rgb_decode_and_timestamps(self):
        take = self.root / 'take-123'
        take.mkdir()
        video = take / 'camera.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=1920x1080:r=24',
                        '-frames:v','48','-an','-vf','scale=960:-2:flags=lanczos,format=rgb24','-c:v','libx264rgb',
                        '-preset','veryfast','-crf','0',str(video)], check=True)
        native.verify(self.root, take.name, set(), self.job['data'])
        for bad in ({'fps':30}, {'frames':47}, {'width':1280}):
            with self.assertRaises(ValueError):
                native.verify(self.root, take.name, set(), {**self.job['data'], **bad})
        with self.assertRaises(ValueError):
            native.verify(self.root, take.name, {take.name}, self.job['data'])
