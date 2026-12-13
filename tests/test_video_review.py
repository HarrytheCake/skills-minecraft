"""Technical delivery checks, including the cut → narration → final MP4 handoff."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BETA = Path(__file__).resolve().parents[1] / 'creator/skills/beta'
sys.path.insert(0, str(BETA / 'mc-video-review/scripts'))
import review_video


class FilterOutput(unittest.TestCase):
    def test_short_filter_names_and_full_scale_signal(self):
        log = (b'    comment: black_start:0\n[blackdetect @ xyz] black_start:3.2 black_end:4\n'
               b'[silencedetect @ xyz] silence_start: 1.5\n[volumedetect @ xyz] max_volume: -0.0 dB\n')
        with patch.object(review_video.subprocess, 'run') as run:
            run.return_value.stdout = b'frame=42\nprogress=end\n'
            run.return_value.stderr = log
            report = review_video.scan(Path('demo.mp4'), {'nb_frames': '42'}, True)
            self.assertEqual(report['events'], [dict(kind='black', seconds=3.2), dict(kind='silence', seconds=1.5),
                                                dict(kind='near-full-scale')])
            with self.assertRaisesRegex(ValueError, 'frame count'):
                review_video.scan(Path('demo.mp4'), {'nb_frames': '50'}, True)


class Captions(unittest.TestCase):
    def test_rounded_edit_clock_and_exact_text(self):
        with tempfile.TemporaryDirectory() as folder:
            cuts, srt = Path(folder) / 'cuts.json', Path(folder) / 'edit.srt'
            text = '1\n00:00:00,000 --> 00:00:00,500\n燧石\n\n2\n00:00:00,500 --> 00:00:01,000\nNext\n'
            cuts.write_text(json.dumps([dict(start=5, end=5.5004, caption='燧石', say='flint'),
                                        dict(start=0, end=0.5004, caption='Next')]))
            srt.write_text(text, encoding='utf-8-sig')
            self.assertEqual(review_video.captions(srt, 1, cuts), 2)
            with self.assertRaisesRegex(ValueError, 'duration'):
                review_video.captions(srt, 3, cuts)
            for change in [text.replace('Next', 'stale'), text.replace('500', '501')]:
                srt.write_text(change, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'differs from edit'):
                    review_video.captions(srt, 1, cuts)
            for change in ['', text.replace('2\n', '3\n'), text.replace('\n\n', '\n'), text.replace('Next', ''),
                           text.replace('500 -->', '499 -->'), text.replace('01,000', '01,300'), text.replace(',', '.')]:
                srt.write_text(change, encoding='utf-8')
                with self.subTest(change=change), self.assertRaises(ValueError):
                    review_video.captions(srt, 1, None)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs FFmpeg and ffprobe')
class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def media(self, *args):
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', *args], cwd=self.root, check=True)

    def check(self, name, *args, audio='required', status=0, error=None):
        result = subprocess.run([sys.executable, '-I', review_video.__file__, name, '--audio', audio, *args],
                                cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 2 if error else status, result.stderr)
        if error:
            self.assertIn(error.encode(), result.stderr)
            self.assertNotIn(b'Traceback', result.stderr)
        else:
            return json.loads(result.stdout)

    def test_cut_and_narration_delivery(self):
        self.media('-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=24:d=2', '-c:v', 'libx264', 'source.mp4')
        self.media('-f', 'lavfi', '-i', 'sine=frequency=330:duration=0.45', '1.wav')
        self.media('-f', 'lavfi', '-i', 'color=blue:s=1280x720', '-frames:v', '1', 'cover.jpg')
        cuts = [dict(start=1, end=1.5, caption='燧石'), dict(start=0, end=0.5, caption='Done', say='')]
        (self.root / 'cuts.json').write_text(json.dumps(cuts))
        subprocess.run([sys.executable, '-I', BETA / 'mc-video/scripts/cut_video.py', 'source.mp4', 'cuts.json',
                        '--render', 'edit.mp4'], cwd=self.root, check=True, capture_output=True)
        subprocess.run([sys.executable, '-I', BETA / 'mc-narration/scripts/narrate.py', 'cuts.json', '--locale', 'en-US',
                        '--clips', '.', '--video', 'edit.mp4', '--render', 'final.wav'], cwd=self.root, check=True, capture_output=True)
        result = self.check('final.mp4', '--duration', '1', '--size', '320x180', '--srt', 'edit.srt', '--cuts', 'cuts.json',
                            '--thumbnail', 'cover.jpg', '--sheet', 'proof.png')
        self.assertEqual(result['status'], 'technical-pass')
        self.assertTrue(result['manual_review_required'])
        self.assertEqual((result['decoded_frames'], result['captions']), (24, 2))
        self.assertEqual(set(result['sha256']), {'video', 'thumbnail', 'cuts', 'srt'})
        self.assertEqual(result['sha256']['video'], hashlib.sha256((self.root / 'final.mp4').read_bytes()).hexdigest())
        proof = (self.root / 'proof.png').read_bytes()
        self.assertEqual(struct.unpack('>II', proof[16:24]), (960, 540))
        self.check('final.mp4', '--sheet', 'proof.png', error='new .png')
        self.assertEqual((self.root / 'proof.png').read_bytes(), proof)
        self.check('final.mp4', '--thumbnail', 'cover.jpg', '--cover-max-bytes', '1', error='cover')
        self.check('final.mp4', audio='forbidden', error='audio presence')

    def test_black_frozen_and_silent_need_review(self):
        self.media('-f', 'lavfi', '-i', 'color=black:s=160x90:r=24', '-f', 'lavfi', '-i', 'anullsrc',
                   '-t', '3', '-c:v', 'libx264', '-c:a', 'aac', 'defects.mp4')
        result = self.check('defects.mp4', status=1)
        self.assertEqual(result['status'], 'inspect-events')
        self.assertEqual({e['kind'] for e in result['events']}, {'black', 'freeze', 'silence', 'very-quiet-track'})
        self.assertEqual([e['seconds'] for e in result['events'] if 'seconds' in e], [0, 0, 0])

    def test_silent_delivery_damage_and_constraints(self):
        self.media('-f', 'lavfi', '-i', 'testsrc2=s=160x90:r=24:d=1', '-movflags', '+faststart', 'mute.mp4')
        self.assertFalse(self.check('mute.mp4', audio='forbidden')['audio'])
        self.check('mute.mp4', error='audio presence')
        self.check('mute.mp4', '--duration', '4', error='duration')
        self.check('mute.mp4', '--size', '1280x720', error='video size')
        self.check('mute.mp4', '--max-bytes', '1', error='byte limit')
        self.media('-i', 'mute.mp4', '-f', 'lavfi', '-i', 'sine=duration=0.6', '-c:v', 'copy', 'short.mp4')
        self.check('short.mp4', error='endpoints')
        data = (self.root / 'mute.mp4').read_bytes()
        (self.root / 'broken.mp4').write_bytes(data[:len(data)//2])
        self.check('broken.mp4', audio='forbidden', error='failed')
