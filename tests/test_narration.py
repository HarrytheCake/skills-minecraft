"""Voiceover timeline and synthetic audio tests; no installed voice required."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

BETA = Path(__file__).resolve().parents[1] / 'creator/skills/beta'
sys.path.insert(0, str(BETA / 'mc-narration/scripts'))
sys.path.insert(0, str(BETA / 'mc-video/scripts'))
import cut_video
import narrate


class Narration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cuts = [dict(start=3, end=3.5, caption='JEI: 燧石'), dict(start=0, end=0.5, caption='Finish', say='')]
        self.plan = self.root / 'cuts.json'
        self.plan.write_text(json.dumps(self.cuts))

    def cli(self, *args, error=None):
        result = subprocess.run([sys.executable, narrate.__file__, self.plan, '--locale', 'zh-TW', *args],
                                cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertIn(error.encode(), result.stderr)
        return result.stdout

    def test_glossary_and_silent_cut_keep_caption_timing(self):
        glossary = self.root / 'terms.json'
        glossary.write_text(json.dumps({'JEI': 'J E I', '燧石': 'flint'}))
        preview = json.loads(self.cli('--glossary', glossary))
        self.assertEqual([cue['text'] for cue in preview], ['J E I: flint', ''])
        length, srt = cut_video.timeline(self.cuts)
        self.assertIn('JEI: 燧石', srt)
        self.assertEqual(preview[1]['start'], 500)
        self.assertEqual(preview[1]['end'], length * 1000)
        self.assertEqual(set(self.root.iterdir()), {glossary, self.plan})

    def test_mandarin_subtitle_preview_on_legacy_console(self):
        out = subprocess.check_output([sys.executable, cut_video.__file__, 'source.mp4', self.plan],
                                      env=dict(os.environ, PYTHONIOENCODING='cp1252'))
        self.assertIn('燧石', out.decode('utf-8'))

    def test_rejects_invalid_cues_and_glossary(self):
        for change in [dict(say=None), dict(end=float('inf')), dict(start=True), dict(end=3), dict(caption='')]:
            with self.assertRaises(ValueError):
                narrate.timeline([dict(self.cuts[0], **change)], {})
        for glossary in [{'': 'bad'}, {'A': ''}, []]:
            with self.assertRaises(ValueError):
                narrate.timeline(self.cuts, glossary)

    def test_requested_voice_and_locale_are_data(self):
        job = dict(voice="Example ' $(test)", locale='zh-CN', cues=narrate.timeline(self.cuts, {}))
        with patch.object(narrate, 'os') as system, patch('narrate.subprocess.run') as run:
            system.name = 'nt'
            system.environ = {'SystemRoot': str(self.root)}
            run.return_value.returncode = 1
            with self.assertRaisesRegex(ValueError, 'locale'):
                narrate.native(self.root, job)
            self.assertNotIn(job['voice'], ' '.join(run.call_args.args[0]))
            self.assertEqual(json.loads((self.root / 'job.json').read_bytes()), job)

    def test_existing_output_prevents_synthesis(self):
        out = self.root / 'voice.wav'
        out.write_bytes(b'keep')
        self.cli('--voice', 'demo', '--render', out, error='new .wav')
        self.assertEqual(out.read_bytes(), b'keep')

    def clip(self, frames=2000, sample=b'\x11\x11'):
        with wave.open(str(self.root / '1.wav'), 'wb') as f:
            f.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
            f.writeframes(sample * frames)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg not installed')
    def test_missing_silent_or_oversize_clips_leave_no_output(self):
        args = ['--clips', self.root, '--render', 'out.wav']
        self.cli(*args, error='missing regular')
        self.clip(sample=bytes(2))
        self.cli(*args, error='silent voice')
        self.clip(frames=16000)
        self.cli(*args, error='speech exceeds')
        self.assertFalse((self.root / 'out.wav').exists())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg not installed')
    def test_audio_alignment_mix_and_video_mismatch(self):
        self.clip()
        source = self.root / 'edit.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=160x90:rate=24',
                        '-f', 'lavfi', '-i', 'sine=frequency=400', '-t', '1', '-c:v', 'libx264',
                        '-pix_fmt', 'yuv420p', '-c:a', 'aac', source], check=True)
        args = ['--clips', self.root, '--video', source, '--render']
        for name, opts in [('replace.wav', []), ('mix.wav', ['--mix-game'])]:
            self.assertIn(b'PASS', self.cli(*args, name, *opts))
            with wave.open(str(self.root / name), 'rb') as f:
                self.assertEqual(f.getnframes(), 24000)
                self.assertTrue(any(f.readframes(12000)))
                self.assertFalse(any(f.readframes(12000)))
            self.assertTrue((self.root / name).with_suffix('.mp4').is_file())
        self.cuts[1]['end'] = 1.5
        self.plan.write_text(json.dumps(self.cuts))
        self.cli(*args, 'bad.wav', error='durations differ')
        self.assertFalse((self.root / 'bad.wav').exists())
        self.assertFalse((self.root / 'bad.mp4').exists())
