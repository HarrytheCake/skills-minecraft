"""Tests for minecraft-style-art's preview_block.py.

    python -m unittest discover -s tests

Standard library only. Every texture here is made up.
"""
import io
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "art" / "minecraft-style-art" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_texture  # noqa: E402
import preview_block  # noqa: E402

RED, GREEN, BLUE, WHITE = (200, 0, 0, 255), (0, 200, 0, 255), (0, 0, 200, 255), (250, 250, 250, 255)
YELLOW, PINK, CLEAR = (200, 200, 0, 255), (200, 0, 200, 255), (0, 0, 0, 0)


def flat(colour, w=16, h=16):
    return [[colour] * w for _ in range(h)]


def dimmed(colour, k):
    return tuple(round(c * k) for c in colour[:3]) + (255,)


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)

    def png(self, name, rows):
        check_texture.write_png(self.dir / name, rows)
        return str(self.dir / name)


class Faces(Files):
    def test_one_texture_covers_the_block(self):
        faces = preview_block.load([f"all={self.png('a.png', flat(RED))}"])
        self.assertEqual(set(faces), set(preview_block.FACES))
        self.assertEqual(faces["down"], flat(RED))

    def test_named_face_wins_over_side_end_and_all(self):
        a, s, e, n = (self.png(f"{i}.png", flat(c)) for i, c in enumerate((RED, GREEN, BLUE, WHITE)))
        faces = preview_block.load([f"north={n}", f"all={a}", f"side={s}", f"end={e}"])
        self.assertEqual([faces[f][0][0] for f in ("north", "south", "up", "down")], [WHITE, GREEN, BLUE, BLUE])

    def test_top_bottom_front_are_the_model_names_for_up_down_north(self):
        a, t, f = (self.png(f"{i}.png", flat(c)) for i, c in enumerate((RED, GREEN, BLUE)))
        faces = preview_block.load([f"side={a}", f"bottom={a}", f"top={t}", f"front={f}"])
        self.assertEqual((faces["up"][0][0], faces["north"][0][0], faces["down"][0][0]), (GREEN, BLUE, RED))

    def test_folder_with_face_files(self):
        for f, c in zip(preview_block.FACES, (RED, GREEN, BLUE, WHITE, YELLOW, PINK)):
            self.png(f"{f}.png", flat(c))
        faces = preview_block.load(preview_block.from_folder(self.dir))
        self.assertEqual(len({faces[f][0][0] for f in preview_block.FACES}), 6)

    def test_animation_strip_shows_its_first_frame(self):
        faces = preview_block.load([f"all={self.png('s.png', flat(RED) + flat(GREEN))}"])
        self.assertEqual(faces["north"], flat(RED))

    def test_missing_face_is_named(self):
        with self.assertRaisesRegex(preview_block.BlockError, "up"):
            preview_block.load([f"side={self.png('a.png', flat(RED))}"])

    def test_unknown_face_is_named(self):
        with self.assertRaisesRegex(preview_block.BlockError, "nroth"):
            preview_block.load([f"nroth={self.png('a.png', flat(RED))}"])

    def test_non_square_texture_is_refused(self):
        with self.assertRaisesRegex(preview_block.BlockError, "16 x 10"):
            preview_block.load([f"all={self.png('a.png', flat(RED, 16, 10))}"])


class Cube(unittest.TestCase):
    def setUp(self):
        self.faces = dict(zip(("north", "south", "west", "east", "up", "down"),
                              map(flat, (RED, GREEN, BLUE, WHITE, YELLOW, PINK))))

    def at(self, img, fx, fy):
        return img[int(fy * (len(img) - 1))][int(fx * (len(img[0]) - 1))]

    def test_front_view_matches_the_inventory(self):
        img = preview_block.cube(self.faces, 64)
        self.assertEqual(self.at(img, .25, .65), dimmed(WHITE, .6))   # east on the left
        self.assertEqual(self.at(img, .75, .65), dimmed(RED, .8))     # north on the right
        self.assertEqual(self.at(img, .5, .2), dimmed(YELLOW, 1))
        self.assertIsNone(self.at(img, 0, 0))

    def test_back_view_shows_the_other_two_sides(self):
        img = preview_block.cube(self.faces, 64, back=True)
        self.assertEqual(self.at(img, .25, .65), dimmed(BLUE, .6))    # west on the left
        self.assertEqual(self.at(img, .75, .65), dimmed(GREEN, .8))   # south on the right

    def test_top_is_turned_with_the_block(self):
        up = flat(YELLOW)
        for y in range(4):
            for x in range(12, 16):
                up[y][x] = PINK                                       # the north-east corner of the top
        self.faces["up"] = up
        front, back = (preview_block.cube(self.faces, 64, back=b) for b in (False, True))
        mid = len(front[0]) // 2
        self.assertEqual(front[60][mid], PINK)                        # nearest corner from the front
        self.assertEqual(back[3][mid], PINK)                          # farthest corner from the back

    def test_side_textures_are_not_mirrored(self):
        left_half = [[PINK] * 8 + [RED] * 8 for _ in range(16)]
        self.faces["north"] = left_half
        img = preview_block.cube(self.faces, 64)
        self.assertEqual(self.at(img, .6, .65), dimmed(PINK, .8))
        self.assertEqual(self.at(img, .9, .55), dimmed(RED, .8))

    def test_clear_pixels_stay_clear(self):
        self.faces["north"] = flat(CLEAR)
        self.assertIsNone(self.at(preview_block.cube(self.faces, 64), .75, .65))


class Net(unittest.TestCase):
    def test_sides_join_as_you_walk_round_the_block(self):
        faces = dict(zip(preview_block.FACES, (flat((i, 0, 0, 255), 4, 4) for i in range(6))))
        img = preview_block.net(faces, 4)
        middle = [img[6][x][0] for x in (1, 5, 9, 13)]
        self.assertEqual(middle, [preview_block.FACES.index(f) for f in ("north", "west", "south", "east")])
        self.assertEqual(img[1][1][0], preview_block.FACES.index("up"))
        self.assertEqual(img[10][1][0], preview_block.FACES.index("down"))

    def test_top_and_bottom_meet_the_front_edge(self):
        # On the up face, v = 0 is the north edge; above the front it has to be at the bottom.
        up, down = flat(RED, 4, 4), flat(RED, 4, 4)
        up[0] = [PINK] * 4       # north edge of the top
        down[3] = [PINK] * 4     # north edge of the underside
        faces = {f: flat(WHITE, 4, 4) for f in preview_block.FACES}
        img = preview_block.net({**faces, "up": up, "down": down}, 4)
        self.assertEqual(img[3][0], PINK)
        self.assertEqual(img[8][0], PINK)


class Busy(unittest.TestCase):
    def test_flat_is_zero_and_a_checkerboard_is_the_full_step(self):
        black, white = (0, 0, 0, 255), (255, 255, 255, 255)
        self.assertEqual(preview_block.busy(flat(RED)), 0)
        checks = [[(black, white)[(x + y) % 2] for x in range(16)] for y in range(16)]
        self.assertAlmostEqual(preview_block.busy(checks), 100, delta=.5)

    def test_clear_pixels_do_not_count(self):
        half = [[CLEAR] * 8 + [RED] * 8 for _ in range(16)]
        self.assertEqual(preview_block.busy(half), 0)
        self.assertEqual(preview_block.busy(flat(CLEAR)), 0)


class Command(Files):
    def run_main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = preview_block.main(list(args))
        return code, out.getvalue()

    def test_writes_a_readable_sheet(self):
        out = self.dir / "sheet.png"
        code, text = self.run_main(f"all={self.png('a.png', flat(RED))}", "--out", str(out))
        self.assertEqual(code, 0, text)
        w, h, rows = check_texture.read_png(out)
        self.assertTrue(400 < w < 1600 and 400 < h < 1200, (w, h))
        self.assertIn(RED, {p for row in rows for p in row})

    def test_hd_and_plain_textures_share_a_sheet(self):
        a, b, out = self.png("a.png", flat(RED)), self.png("b.png", flat(GREEN, 128, 128)), self.dir / "sheet.png"
        code, text = self.run_main(f"side={a}", f"end={b}", "--out", str(out))
        self.assertEqual(code, 0, text)

    def test_on_state_changes_only_the_faces_it_names(self):
        a, b, out = self.png("a.png", flat(RED)), self.png("b.png", flat(GREEN)), self.dir / "sheet.png"
        code, text = self.run_main(f"all={a}", "--on", f"north={b}", "--out", str(out))
        self.assertEqual(code, 0, text)
        seen = {p for row in check_texture.read_png(out)[2] for p in row}
        self.assertIn(dimmed(GREEN, .8), seen)
        self.assertIn(dimmed(RED, .6), seen)

    def test_folder_shows_its_working_state(self):
        for name, colour in (("side", RED), ("end", BLUE), ("front_on", GREEN)):
            self.png(f"{name}.png", flat(colour))
        out = self.dir / "sheet" / "s.png"
        out.parent.mkdir()
        code, text = self.run_main(str(self.dir), "--out", str(out))
        self.assertEqual(code, 0, text)
        self.assertIn(dimmed(GREEN, .8), {p for row in check_texture.read_png(out)[2] for p in row})

    def test_a_mistake_is_reported_without_a_traceback(self):
        code, text = self.run_main("all=missing.png", "--out", str(self.dir / "x.png"))
        self.assertEqual(code, 2)
        self.assertIn("missing.png", text)


if __name__ == "__main__":
    unittest.main()
