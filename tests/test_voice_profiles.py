"""Portable speech CLI fixture; no downloaded models or installed voices."""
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

SKILL = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-narration'
sys.path.insert(0, str(SKILL / 'scripts'))
import voice_profiles


class Presets(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.cfg = self.root / 'voices.json'
        self.plan = self.root / 'cuts.json'
        self.text = '砂礫 "$(echo)" --not-an-option; & | %'
        self.plan.write_text(json.dumps([dict(start=4, end=5, caption='Skip', say=''),
                                         dict(start=0, end=2, caption=self.text)]))
        self.driver = self.root / 'mock voice.py'
        self.driver.write_text('''import json, sys, wave
from pathlib import Path
out, audit, model, voice, *source = sys.argv[1:]
text = Path(source[0]).read_bytes() if source else sys.stdin.buffer.read().rstrip(b'\\n')
Path(audit).write_text(json.dumps([model, voice, text.decode('utf-8')]))
with wave.open(out, 'wb') as f:
    f.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
    f.writeframes(bytes([2, 3]) * 1600)
''', encoding='utf-8')
        self.audit = self.root / 'calls.json'
        command = [sys.executable, '-I', str(self.driver), '{output}', str(self.audit), '{model}', '{speaker}']
        self.profiles = {'first': dict(engine='cli', locale='zh-TW', command=command, model='tts model', speaker='0'),
                         'second': dict(engine='cli', locale='zh-TW', command=command + ['{input}'], model='v2', speaker='1'),
                         'native': dict(engine='windows', locale='en-US', speaker='Test')}
        self.cfg.write_text(json.dumps(self.profiles))

    def cli(self, *options, error=None):
        result = subprocess.run([sys.executable, '-I', SKILL / 'scripts/narrate.py', *options], cwd=self.root,
                                env=dict(os.environ, MC_NARRATION_PROFILES=str(self.cfg)), capture_output=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertIn(error.encode(), result.stderr)
        return result.stdout.decode('utf-8')

    def test_example_is_valid_and_preview_never_runs_the_cli(self):
        example = SKILL / 'voices.example.json'
        self.assertIn('kokoro', self.cli('--profiles', example, '--list-profiles'))
        self.assertIn('native\ten-US', self.cli('--list-profiles'))
        preview = self.cli(self.plan, '--profile', 'first', '--sample', '2')
        self.assertEqual(json.loads(preview), [dict(start=0, end=2000, number=2, text=self.text)])
        self.cli(self.plan, '--profile', 'first', '--sample', '1', error='spoken cut')
        self.cli(self.plan, '--profile', 'native', '--locale', 'zh-TW', error='locale mismatch')
        self.cli(self.plan, '--profile', 'native', '--model', 'test', error='unsupported')
        self.cli(self.plan, '--profile', 'missing', error='unknown voice')
        self.assertFalse(self.audit.exists())

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg not installed')
    def test_switch_profile_and_override_without_editing_cues(self):
        original = self.plan.read_bytes(), self.cfg.read_bytes()
        self.cli(self.plan, '--profile', 'first', '--render', 'full.wav')
        self.assertEqual(json.loads(self.audit.read_bytes()), ['tts model', '0', self.text])
        with wave.open(str(self.root / 'full.wav')) as audio:
            self.assertEqual(audio.getnframes(), 72000)
            self.assertFalse(any(audio.readframes(24000)))
            self.assertTrue(any(audio.readframes(24000)))
        self.cli(self.plan, '--profile', 'second', '--sample', '2', '--model', 'alternate model',
                 '--speaker', 'another voice', '--render', 'take.wav')
        self.assertEqual(json.loads(self.audit.read_bytes()), ['alternate model', 'another voice', self.text])
        with wave.open(str(self.root / 'take.wav')) as audio:
            self.assertEqual(audio.getnframes(), 48000)
        self.assertEqual(original, (self.plan.read_bytes(), self.cfg.read_bytes()))

    def test_init_checks_flite_and_preserves_existing_config(self):
        with patch('voice_profiles.shutil.which', return_value=sys.executable), patch('voice_profiles.subprocess.run') as run:
            new = self.root / 'new.json'
            run.return_value.stdout = b'no speech support'
            with self.assertRaisesRegex(ValueError, 'lacks Flite'):
                voice_profiles.init_profiles(new)
            self.assertFalse(new.exists())
            run.return_value.stdout = b' .. flite    |->A   Synthesize voice'
            voice_profiles.init_profiles(new)
            self.assertEqual(set(voice_profiles.load(new)), {'flite-slt', 'flite-rms'})
            with self.assertRaises(FileExistsError):
                voice_profiles.init_profiles(self.cfg)
            self.assertEqual(voice_profiles.load(self.cfg), self.profiles)

    def test_bad_settings_and_duplicate_names(self):
        for command in ['sh -c test', ['app', '{text}', '{output}'], ['app', '{input}']]:
            self.cfg.write_text(json.dumps({'bad': dict(engine='cli', command=command, locale='en-US')}))
            with self.assertRaises(ValueError):
                voice_profiles.load(self.cfg)
        self.cfg.write_text('{"repeat":{},"repeat":{}}')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            voice_profiles.load(self.cfg)
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(ValueError, 'trusted'):
            voice_profiles.load(None)

    def test_engine_failure_no_fallback_no_output(self):
        for app in ['relative', str(self.root / 'engine.cmd')]:
            preset = dict(command=[app, '{output}'])
            with self.assertRaisesRegex(ValueError, 'executable'):
                voice_profiles.synthesize(self.root, [], preset)
        self.driver.write_text('import sys; sys.exit("private engine log")')
        self.cli(self.plan, '--profile', 'first', '--render', 'failed.wav', error='cut 2: TTS CLI failed')
        self.driver.write_text('pass')
        self.cli(self.plan, '--profile', 'first', '--render', 'failed.wav', error='nonempty WAV')
        self.assertFalse((self.root / 'failed.wav').exists())
