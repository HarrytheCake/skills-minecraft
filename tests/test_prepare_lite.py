import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
prepare = runpy.run_path(str(ROOT / 'evals/zero-shot/prepare_lite.py'))['prepare']


class LiteComparison(unittest.TestCase):
    def test_isolated_arms_and_evaluator(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'pilot'
            prepare(out)
            for folder in ['baseline/profile', 'baseline/project', 'lite/project']:
                self.assertEqual(list((out / folder).iterdir()), [])
            names = {p.name for p in (out / 'lite/profile/skills').iterdir()}
            manifest = json.loads((ROOT / '.claude-plugin/plugin.json').read_bytes())
            self.assertEqual(names, {Path(s).name for s in manifest['skills']})
            prompt = (out / 'evaluator/prompt.txt').read_text(encoding='utf-8')
            self.assertIn('Stress Units', prompt)
            self.assertNotIn('video', prompt)
            self.assertNotIn('Evaluator', prompt)
            for name, digest in json.loads((out / 'evaluator/inputs.json').read_bytes()).items():
                self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)
            with self.assertRaises(FileExistsError):
                prepare(out)

    def test_refuses_in_repo_workspaces(self):
        with self.assertRaises(ValueError):
            prepare(ROOT / 'pilot')
