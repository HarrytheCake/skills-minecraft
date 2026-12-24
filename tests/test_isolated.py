"""Every skill script that imports a neighbour must also start under `python -I`, which drops the script's folder.

    python -m unittest discover -s tests
"""
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def with_neighbours():
    for folder in sorted([*ROOT.glob("skills/*/*/scripts"), *ROOT.glob("creator/skills/*/*/scripts")]):
        names = {p.stem for p in folder.glob("*.py")}
        for script in sorted(folder.glob("*.py")):
            text = script.read_text(encoding="utf-8")
            used = set(re.findall(r"^\s*(?:from|import)\s+(\w+)", text, re.M)) & names - {script.stem}
            if used:
                yield script, text


class Isolated(unittest.TestCase):
    def test_neighbour_imports_set_the_path(self):
        found = list(with_neighbours())
        self.assertGreater(len(found), 10)
        for script, text in found:
            with self.subTest(script=script.relative_to(ROOT).as_posix()):
                self.assertIn("sys.path.insert(0,", text)

    def test_scripts_that_failed_before_start(self):
        for rel in ("skills/beta/mc-readme/scripts/check_readme.py",
                    "creator/skills/beta/mc-recording/scripts/native_take.py",
                    "creator/skills/beta/mc-recording/scripts/obs_take.py",
                    "creator/skills/beta/mc-recording/scripts/record_take.py"):
            with self.subTest(script=rel):
                r = subprocess.run([sys.executable, "-I", "-B", str(ROOT / rel), "--help"], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
