"""Local PNG studies, on invented images only."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

SCRIPTS = Path(__file__).resolve().parents[1] / 'skills/beta/mc-inspect/scripts'
sys.path.insert(0, str(SCRIPTS))
import inspect_visual as visual  # noqa: E402
import png  # noqa: E402

INK = (15, 20, 30, 255)
GOLD = (239, 183, 50, 255)
HIDDEN = (255, 0, 255, 0)


def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))


class StudyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ref = self.root / 'ref.png'
        self.ring = [[INK if x in (1, 6) or y in (1, 6) else HIDDEN for x in range(8)] for y in range(8)]
        png.write_png(self.ref, self.ring)

    def test_comparison_and_swatches(self):
        block = self.root / 'block.png'
        png.write_png(block, [[GOLD] * 4] * 4)
        _, report = visual.style([block, self.ref])
        rows = [s for s in report if s.startswith('Row ')]
        self.assertIn('4x4', rows[0])
        self.assertIn('#efb732ff', rows[0])
        self.assertIn('8x8', rows[1])
        self.assertNotIn('#ff00ff', rows[1])

    def test_cluster_seams_and_hole_rim(self):
        rows = [[INK] * 5 for _ in range(5)]
        rows[2][2], rows[1][2] = HIDDEN, GOLD
        seams, rim = visual.construction(rows, 50)
        self.assertEqual(rim[1][2], GOLD)  # inner edge
        self.assertEqual(rim[1][1], visual.CLEAR)  # diagonals do not count
        self.assertEqual(rim[0][0], INK)
        self.assertNotEqual(seams[15][20], seams[15][21])  # colour change
        self.assertEqual(seams[15][10], seams[15][11])  # uninterrupted area

    def test_colour_and_coverage(self):
        self.assertEqual(visual.reduce_box([[HIDDEN, GOLD], [HIDDEN, GOLD]], 1), [[GOLD[:3] + (128,)]])
        self.assertEqual(visual.borders([[HIDDEN, visual.CLEAR]])[0][1], visual.grey(255))
        self.assertEqual(visual.borders([[GOLD, INK]])[0][1], visual.grey(0))
        self.assertEqual(visual.masses([[INK, (17, 22, 32, 255), GOLD]])[0], [(16, 21, 31, 255)] * 2 + [GOLD])
        self.assertEqual(visual.reduce_box([[INK] * 8] * 4, 4), [[INK] * 4] * 2)

    def test_subject_hole_and_opaque_fallback(self):
        sheet, _ = visual.subject(self.ref, 4)
        x = visual.GAP * 2 + 256
        self.assertEqual(sheet[visual.GAP + 48][x + 48], visual.grey(0))
        self.assertEqual(sheet[visual.GAP + 112][x + 112], visual.grey(255))
        png.write_png(self.ref, [[INK, GOLD] * 4] * 8)
        _, report = visual.subject(self.ref, 4)
        self.assertIn('opaque background', '\n'.join(report))
        png.write_png(self.ref, [[HIDDEN] * 8] * 8)
        with self.assertRaisesRegex(ValueError, 'fully transparent'):
            visual.subject(self.ref, 4)

    def test_malformed_and_bounded(self):
        for width, raw in [(4096, b''), (1, b'x' * 1000000), (1, b'\xff' * 5)]:
            data = png.PNG_SIG + chunk(b'IHDR', struct.pack('>IIBBBBB', width, 1, 8, 6, 0, 0, 0))
            data += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
            with self.assertRaises(png.PngError):
                png.read_png(data, max_side=1536)
        with self.assertRaises(png.PngError):
            png.read_png(self.ref.read_bytes()[:-1], max_side=256)

    def test_isolated_commands_and_existing_output(self):
        for script in ('png.py', 'inspect_visual.py'):
            shutil.copy(SCRIPTS / script, self.root)

        def run(*args):
            return subprocess.run([sys.executable, '-I', '-B', 'inspect_visual.py', *args], cwd=self.root,
                                  text=True, capture_output=True, timeout=20)

        original = self.ref.read_bytes()
        for mode in ('style', 'subject'):
            result = run(mode, self.ref, '--out', mode, *(['--target', '4'] if mode == 'subject' else []))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((self.root / mode / 'study.png').read_bytes().startswith(png.PNG_SIG))
            self.assertIn('study.png', (self.root / mode / 'report.md').read_text(encoding='utf-8'))
        saved = self.root / 'style/study.png'
        before = saved.read_bytes()
        self.assertNotEqual(run('style', saved, '--out', 'style').returncode, 0)
        self.assertIn('new output', run('style', self.ref, '--out', 'style').stderr)
        self.assertEqual(saved.read_bytes(), before)
        self.assertEqual(self.ref.read_bytes(), original)
        for args in [('subject', self.ref, '--target', '500'), ('style', *[self.ref] * 5)]:
            self.assertNotEqual(run(*args, '--out', 'bad').returncode, 0)
        self.assertFalse((self.root / 'bad').exists())
