"""Exercise the no-model cover route with local synthetic media."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-thumbnail/scripts/thumbnail.py'


class Thumbnail(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.frame = self.root / 'sample.png'
        self.frame.touch()
        self.out = self.root / 'cover.jpg'
        self.small = self.root / 'cover-small.jpg'

    def cli(self, *opts, source=None, title="It's 50%: [A], B", error=None):
        result = subprocess.run([sys.executable, '-I', SCRIPT, source or self.frame, '--title', title, *opts],
                                cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertIn(error.encode(), result.stderr)
        else:
            return json.loads(result.stdout)

    def test_preview_is_inert_and_validates_frame_selection(self):
        result = self.cli(title='合成燧石')
        self.assertEqual((result['mode'], result['title']), ('preview-only', '合成燧石'))
        self.assertEqual(list(self.root.iterdir()), [self.frame])
        self.cli('--at', '1', error='PNG/JPEG')
        self.cli(title='one\ntwo', error='one-line')
        self.cli(title='i' * 81, error='one-line')
        video = self.frame.rename(self.frame.with_suffix('.mp4'))
        self.cli(source=video, error='--at')
        for value in ['-1', 'nan', 'inf']:
            self.cli('--at', value, source=video, error='frame time')
        self.cli('--at', '1', source=video)

    def test_refuse_missing_font_or_existing_output(self):
        self.cli('--render', self.out, '--font', 'missing.ttf', error='--font')
        for target in (self.small, self.out):
            target.write_bytes(b'keep')
            self.cli('--render', self.out, error='unused')
            self.assertEqual(target.read_bytes(), b'keep')
            self.assertEqual(set(self.root.iterdir()), {target, self.frame})
            target.unlink()

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs FFmpeg and ffprobe')
    def test_render_literal_title_proof_and_inset(self):
        fonts = [Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                 Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')]
        if 'SystemRoot' in os.environ:
            fonts.append(Path(os.environ['SystemRoot']) / 'Fonts/arialbd.ttf')
        font = next((p for p in fonts if p.is_file()), None)
        filters = subprocess.check_output(['ffmpeg', '-hide_banner', '-filters'])
        if not font or not all(name in filters for name in (b'drawtext', b'bbox')):
            self.skipTest('need a local bold test font and drawtext/bbox')
        video = self.root / 'demo.mp4'
        for src, dest in [('color=blue:s=320x180', self.frame), ('testsrc2=s=320x180', video)]:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', src, '-frames:v', '1', dest], check=True)
        args = ['--font', font, '--render', self.out]
        self.cli(*args, '--max-bytes', '10', error='byte limit')
        self.cli(*args, title='W' * 60, error='too long')
        self.assertFalse(self.out.exists() or self.small.exists())
        result = self.cli(*args)
        self.assertEqual(result['sha256'], hashlib.sha256(self.out.read_bytes()).hexdigest())
        for path, size in [(self.out, b'1280x720'), (self.small, b'320x180')]:
            self.assertEqual(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height',
                                                      '-of', 'csv=p=0:s=x', path]).strip(), size)
        inset = self.cli('--font', font, '--render', 'inset.jpg', '--at', '0', '--background', self.frame, source=video)
        self.assertNotEqual(inset['sha256'], result['sha256'])
        self.assertTrue((self.root / 'inset-small.jpg').is_file())
