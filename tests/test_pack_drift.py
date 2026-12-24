"""Tests for mc-pack-ci's pack_drift.py on made-up packs.

    python -m unittest discover -s tests
"""
import io
import pathlib
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "beta" / "mc-pack-ci" / "scripts"))
import pack_drift  # noqa: E402

CHAPTERS = "config/ftbquests/quests/chapters/"


class Drift(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.game = self.dir / "game"
        self.write({CHAPTERS + "start.snbt": "{ a: 1 }\r\n", CHAPTERS + "relay.snbt": "{ quests: 2 }\n",
                    "kubejs/startup.js": "x\n", "options.txt": "private\n"})

    def write(self, files):
        for name, text in files.items():
            p = self.game / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode())

    def mrpack(self, files, index=True):
        path = self.dir / "pack.mrpack"
        with zipfile.ZipFile(path, "w") as z:
            if index:
                z.writestr("modrinth.index.json", "{}")
            for name, text in files.items():
                z.writestr(name, text)
        return path

    def run_it(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = pack_drift.main([str(a) for a in args])
        return code, buf.getvalue()

    def test_same_content_with_other_line_endings(self):
        pack = self.mrpack({"overrides/" + CHAPTERS + "start.snbt": "{ a: 1 }\n",
                            "overrides/" + CHAPTERS + "relay.snbt": "{ quests: 2 }\n", "overrides/kubejs/startup.js": "x\n"})
        code, text = self.run_it(pack, self.game)
        self.assertEqual(code, 0, text)

    def test_chapter_edited_in_game_is_reported(self):
        # the failure this script was made for: a fixed chapter list shipped the old copy of one chapter
        pack = self.mrpack({"overrides/" + CHAPTERS + "start.snbt": "{ a: 1 }\n",
                            "overrides/" + CHAPTERS + "relay.snbt": "{ quests: 1 }\n", "overrides/kubejs/old.js": "y\n"})
        code, text = self.run_it(pack, self.game)
        self.assertEqual(code, 1)
        self.assertIn("DIFFERS  " + CHAPTERS + "relay.snbt", text)
        self.assertIn("MISSING  kubejs/startup.js", text)
        self.assertIn("EXTRA    kubejs/old.js", text)
        self.assertNotIn("options.txt", text)

    def test_side_overrides_win(self):
        files = {"overrides/kubejs/startup.js": "old\n", "client-overrides/kubejs/startup.js": "x\n"}
        self.assertEqual(self.run_it(self.mrpack(files), self.game, "--watch", "kubejs")[0], 0)
        self.assertEqual(self.run_it(self.mrpack(files), self.game, "--watch", "kubejs", "--server")[0], 1)

    def test_packwiz_folder(self):
        pack = self.dir / "packwiz" / "kubejs"
        pack.mkdir(parents=True)
        (pack / "startup.js").write_bytes(b"x\n")
        self.assertEqual(self.run_it(pack.parent, self.game, "--watch", "kubejs")[0], 0)

    def test_wrong_inputs_never_pass(self):
        good = {"overrides/kubejs/startup.js": "x\n"}
        self.assertEqual(self.run_it(self.mrpack(good, index=False), self.game)[0], 2)
        self.assertEqual(self.run_it(self.mrpack(good), self.dir / "nowhere")[0], 2)
        self.assertEqual(self.run_it(self.mrpack(good), self.game, "--watch", "kubejz")[0], 2)
        self.assertEqual(self.run_it(self.mrpack(good), self.game, "--watch", "../other")[0], 2)
        empty = self.dir / "empty"
        empty.mkdir()
        self.assertEqual(self.run_it(self.mrpack({}), empty)[0], 2)


if __name__ == "__main__":
    unittest.main()
