"""Offline creator workflows. No real footage, platform or credentials."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

CREATOR = Path(__file__).resolve().parents[1] / 'creator/skills/beta'
sys.path.insert(0, str(CREATOR / 'mc-social-publish/scripts'))
sys.path.insert(0, str(CREATOR / 'mc-video/scripts'))
import cut_video
import social_post


ADAPTER = '''
import json, sys
from pathlib import Path
root = Path(__file__).parent
request = json.load(sys.stdin)
action = request['action']
with (root / 'calls').open('a') as log:
    print(action, file=log)
if action == 'check':
    if (root / 'no-token').exists():
        sys.exit('secret detail')
    print(json.dumps({'platform':'demo', 'account':'example', 'ready':True}))
elif action == 'publish':
    assert (Path(request['media_dir']) / 'clip.mp4').read_bytes() == b'fixture'
    if (root / 'timeout').exists():
        sys.exit('unknown delivery')
    print('{}')
elif action == 'status':
    status = 'review' if (root / 'moderating').exists() else 'published'
    print(json.dumps({'key':request['key'], 'status':status, 'id':'demo-post'}))
'''


class Creator(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.state = self.root / 'state'
        self.adapter = self.root / 'adapter.py'
        self.adapter.write_text(ADAPTER)
        self.staging = self.root / 'staging'
        self.staging.mkdir()
        self.job = self.staging / 'post.json'
        self.job.write_text(json.dumps(dict(platform='demo', account='example', visibility='private',
                                            when='now', text='Test', release_url='https://example.org/release',
                                            media=['clip.mp4'])))
        self.media = self.staging / 'clip.mp4'
        self.media.write_bytes(b'fixture')
        self.post, self.key = social_post.preview(self.job)
        self.calls = self.root / 'calls'

    def send(self):
        return social_post.deliver(self.job, *social_post.preview(self.job), self.key, self.state, self.adapter)

    def test_offline_and_approval_binding(self):
        self.assertFalse(self.calls.exists())
        self.assertFalse(self.state.exists())
        self.media.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'approval'):
            self.send()
        self.media.write_bytes(b'fixture')
        self.job.write_text(self.job.read_text().replace('private', 'public'))
        with self.assertRaisesRegex(ValueError, 'approval'):
            self.send()
        self.assertFalse(self.calls.exists())

    def test_reject_untrusted_delivery_inputs(self):
        local = self.staging / 'adapter.py'
        local.write_text(ADAPTER)
        with self.assertRaisesRegex(ValueError, 'outside staging'):
            social_post.deliver(self.job, self.post, self.key, self.key, self.state, local)
        self.job.write_text(self.job.read_text().replace('now', '2030-07-18T12:00:00'))
        with self.assertRaisesRegex(ValueError, 'time zone'):
            social_post.preview(self.job)
        self.assertFalse(self.state.exists())

    def test_once(self):
        self.assertEqual(self.send()['id'], 'demo-post')
        self.assertEqual(self.send()['status'], 'published')
        self.assertEqual(self.calls.read_text().splitlines(), ['check', 'publish', 'status'])
        self.assertEqual(len(list(self.state.glob('*.json'))), 1)

    def test_missing_credentials(self):
        (self.root / 'no-token').touch()
        with self.assertRaisesRegex(ValueError, 'adapter failed') as error:
            self.send()
        self.assertNotIn('secret detail', str(error.exception))
        self.assertFalse(self.state.exists())

    def test_moderation_is_not_publication(self):
        waiting = self.root / 'moderating'
        waiting.touch()
        with self.assertRaisesRegex(ValueError, 'unconfirmed delivery'):
            self.send()
        self.assertFalse(list(self.state.glob('*.json')))
        waiting.unlink()
        self.assertEqual(self.send()['status'], 'published')
        self.assertEqual(self.calls.read_text().splitlines().count('publish'), 1)

    def test_uncertain_delivery(self):
        (self.root / 'timeout').touch()
        with self.assertRaisesRegex(ValueError, 'adapter failed'):
            self.send()
        self.assertEqual(self.send()['id'], 'demo-post')
        self.assertEqual(self.calls.read_text().splitlines(), ['check', 'publish', 'check', 'status'])

    cuts = [dict(start=1, end=1.75, caption='Result'), dict(start=0, end=0.5, caption='Setup')]

    def test_captions(self):
        duration, captions = cut_video.timeline(self.cuts)
        self.assertEqual(duration, 1.25)
        self.assertIn('00:00:00,750 --> 00:00:01,250\nSetup', captions)
        with self.assertRaises(ValueError):
            cut_video.timeline([dict(start=1, end=0, caption='Invalid')])

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'optional local FFmpeg tools')
    def test_render(self):
        encoders = subprocess.check_output(['ffmpeg', '-hide_banner', '-encoders'])
        if b'libx264 ' not in encoders:
            self.skipTest('libx264 unavailable')
        source = self.root / 'test.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=160x90:rate=24',
                        '-f', 'lavfi', '-i', 'sine', '-t', '2', '-c:v', 'libx264', str(source)], check=True)
        original = source.read_bytes()
        for mute in (False, True):
            output = self.root / f'new-{mute}.mp4'
            cut_video.render(source, self.cuts, output, *cut_video.timeline(self.cuts), mute)
            self.assertEqual(cut_video.probe(output)[2], not mute)
            self.assertIn('Result', output.with_suffix('.srt').read_text())
        with self.assertRaises(ValueError):
            cut_video.render(source, self.cuts, source, *cut_video.timeline(self.cuts), True)
        self.assertEqual(source.read_bytes(), original)
