"""Tests for minecraft-style-art's draw_grid.py and the stray-pixel check in check_texture.py.

    python -m unittest discover -s tests

Standard library only. Every sprite here is made up.
"""
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "art" / "minecraft-style-art" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_texture  # noqa: E402
import draw_grid  # noqa: E402

CLEAR = (0, 0, 0, 0)
DARK, MID, LIGHT = (40, 90, 30, 255), (70, 150, 60, 255), (150, 220, 110, 255)  # one green ramp
PINK = (230, 60, 200, 255)


def errors(data):
    try:
        draw_grid.load(data)
    except draw_grid.GridError as e:
        return "\n".join(e.args[0])
    return ""


def sprite(grid, palette=None, ramps=None):
    spec = {"grid": grid, "palette": palette or {"D": "#285a1e", "M": "#46963c", "L": "#96dc6e", "P": "#e63cc8"}}
    if ramps is not None:
        spec["ramps"] = ramps
    return {"sprites": {"test": spec}}


def strays_of(data):
    name, rows, ramps, grid, colours = draw_grid.load(data)[0]
    same = draw_grid.ramp_test(ramps, colours) if ramps else check_texture.same_ramp_by_hue
    return check_texture.find_strays(rows, same)


class Validation(unittest.TestCase):
    def test_row_length(self):
        msg = errors(sprite(["MMMM", "MMMM", "MMM", "MMMM"]))
        self.assertIn("row 2 has 3 characters, expected 4", msg)

    def test_unknown_code(self):
        msg = errors(sprite(["MQ..", "....", "....", "...Q"]))
        self.assertIn("code 'Q' at (x,y) (1,0), (3,3) is not in the palette", msg)

    def test_bad_colour(self):
        msg = errors(sprite(["M"], palette={"M": "#12345"}))
        self.assertIn("must be #rrggbb or #rrggbbaa", msg)

    def test_non_square(self):
        msg = errors(sprite(["MMMM", "MMMM", "MMMM"]))
        self.assertIn("4 wide and 3 tall", msg)

    def test_missing_sprites_and_bad_name(self):
        self.assertIn('"sprites"', errors({"test": {"grid": ["M"]}}))
        self.assertIn("lowercase resource name", errors({"sprites": {"Bad Name": {"grid": ["."]}}}))

    def test_ramp_code_missing(self):
        self.assertIn("ramp 'DMZ': Z not in the palette", errors(sprite(["M"], ramps=["DMZ"])))

    def test_all_problems_listed_and_nothing_written(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d) / "s.json"
            data = sprite(["MQ", "M"])
            data["sprites"]["second"] = {"grid": ["X"], "palette": {"X": "red"}}
            src.write_text(json.dumps(data), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = draw_grid.main([str(src), "--out", str(pathlib.Path(d) / "out")])
            self.assertEqual(code, 1)
            self.assertIn("[second]", buf.getvalue())
            self.assertIn("[test]", buf.getvalue())
            self.assertFalse((pathlib.Path(d) / "out").exists())

    def test_shared_palette_and_override(self):
        data = {"palette": {"M": "#46963c"}, "ramps": ["M"],
                "sprites": {"a": {"grid": ["M"]}, "b": {"grid": ["M"], "palette": {"M": "#000000"}}}}
        (_, rows_a, ramps_a, *_), (_, rows_b, *_) = draw_grid.load(data)
        self.assertEqual(rows_a[0][0], MID)
        self.assertEqual(rows_b[0][0], (0, 0, 0, 255))
        self.assertEqual(ramps_a, ["M"])


class RoundTrip(unittest.TestCase):
    def test_png_pixels_exact(self):
        grid = ["..D.", ".DML", "DMLA", ".LA."]
        data = sprite(grid, palette={"D": "#285a1e", "M": "#46963c", "L": "#96dc6e", "A": "#ffffff80"})
        with tempfile.TemporaryDirectory() as d:
            src, out = pathlib.Path(d) / "s.json", pathlib.Path(d) / "tex"
            src.write_text(json.dumps(data), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(draw_grid.main([str(src), "--out", str(out), "--scale", "2"]), 0)
            w, h, rows = check_texture.read_png(out / "test.png")
            colour = {".": CLEAR, "D": DARK, "M": MID, "L": LIGHT, "A": (255, 255, 255, 128)}
            self.assertEqual((w, h), (4, 4))
            self.assertEqual(rows, [[colour[c] for c in row] for row in grid])
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["test.png"])  # previews live elsewhere
            prev = pathlib.Path(d) / "tex-preview"
            self.assertEqual(check_texture.read_png(prev / "test.x2.png")[:2], (8, 8))
            self.assertEqual(check_texture.read_png(prev / "slots.png")[:2], (80, 80))


class Symmetry(unittest.TestCase):
    def rows(self, grid):
        return draw_grid.load(sprite(grid))[0][1]

    def test_perfect_mirror_half_integer_axis(self):
        b, sil, rgb, n = draw_grid.symmetry(self.rows([".MM.", "DMMD", "DLLD", ".DD."]))
        self.assertEqual((b, sil, rgb, n), (3, 1.0, 1.0, 12))  # axis x = 1.5

    def test_integer_axis_and_colour_share(self):
        b, sil, rgb, n = draw_grid.symmetry(self.rows(["..M..", ".DLD.", "..M..", ".....", "....."]))
        self.assertEqual((b, sil, rgb, n), (4, 1.0, 1.0, 5))  # axis x = 2: column 2 maps onto itself
        b, sil, rgb, n = draw_grid.symmetry(self.rows(["DMD.", "LMD.", "....", "...."]))
        self.assertEqual((b, sil, round(rgb, 4)), (2, 1.0, round(4 / 6, 4)))  # L/D pair disagree in colour

    def test_ties_take_larger_axis_and_outside_misses(self):
        b, sil, rgb, n = draw_grid.symmetry(self.rows(["M..", "..M", "..."]))
        self.assertEqual((b, sil), (4, 0.5))  # b = 0 and b = 4 both keep one of two pixels

    def test_empty(self):
        self.assertIsNone(draw_grid.symmetry(self.rows(["..", ".."])))


class StraysWithRamps(unittest.TestCase):
    def test_same_ramp_glint_is_fine(self):
        self.assertEqual(strays_of(sprite(["MMM", "MLM", "MMM"], ramps=["DML", "P"])), [])

    def test_other_ramp_pixel_is_a_stray(self):
        self.assertEqual(strays_of(sprite(["MMM", "MPM", "MMM"], ramps=["DML", "P"])), [(1, 1, "off-ramp")])

    def test_code_in_no_ramp_is_its_own_ramp(self):
        self.assertEqual(strays_of(sprite(["MMM", "MLM", "MMM"], ramps=["DM"])), [(1, 1, "off-ramp")])

    def test_detached_and_diagonal(self):
        grid = ["M...", ".M..", "....", "...L"]  # (1,1) touches (0,0) at a corner; (3,3) touches nothing
        self.assertEqual(strays_of(sprite(grid, ramps=["DML"])), [(3, 3, "detached")])

    def test_ramp_order_note(self):
        _, rows, ramps, grid, colours = draw_grid.load(sprite(["M"], ramps=["LMD"]))[0]
        self.assertIn("isn't dark to light", "\n".join(draw_grid.report(rows, ramps, grid, colours)))


class StraysInPng(unittest.TestCase):
    def field(self, centre, extra=None):
        rows = [[MID] * 5 for _ in range(5)]
        rows[0][0] = rows[4][4] = DARK
        rows[2][2] = centre
        for (x, y), p in (extra or {}).items():
            rows[y][x] = p
        return rows

    def check(self, rows, kind):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "t.png"
            big = [[CLEAR] * 16 for _ in range(16)]
            for y, row in enumerate(rows):
                big[y + 4][4:4 + len(row)] = row
            check_texture.write_png(p, big)
            res, _ = check_texture.check(p, kind, None, None, 8)
            return [(lvl, msg) for lvl, msg in res if "stray" in msg]

    def test_same_hue_glint_not_flagged(self):
        self.assertEqual(check_texture.find_strays(self.field(LIGHT)), [])
        self.assertEqual(self.check(self.field(LIGHT), "item"), [])

    def test_neutral_glint_not_flagged(self):
        self.assertEqual(check_texture.find_strays(self.field((245, 245, 240, 255))), [])

    def test_foreign_hue_flagged_with_position(self):
        self.assertEqual(check_texture.find_strays(self.field(PINK)), [(2, 2, "off-ramp")])
        (lvl, msg), = self.check(self.field(PINK), "item")
        self.assertEqual(lvl, "WARN")
        self.assertIn("(6,6) #e63cc8 off-ramp", msg)

    def test_detached_flagged_and_block_needs_two(self):
        rows = [row + [CLEAR, CLEAR] for row in self.field(LIGHT)]
        rows[2][6] = LIGHT
        self.assertEqual(check_texture.find_strays(rows), [(6, 2, "detached")])
        (lvl, msg), = self.check(rows, "block")
        self.assertEqual(lvl, "INFO")
        self.assertIn("(10,6) #96dc6e detached", msg)
        self.assertEqual(self.check(rows, "item")[0][0], "WARN")


class MirrorAndSlot(unittest.TestCase):
    def grid_of(self, grid, how):
        data = sprite(grid)
        data["sprites"]["test"]["mirror"] = how
        return draw_grid.load(data)[0][3]

    def test_mirror_fills_the_other_half_and_keeps_drawn_pixels(self):
        self.assertEqual(self.grid_of(["M...", "D..L", "....", "...."], "vertical"), ["M..M", "D..L", "....", "...."])
        self.assertEqual(self.grid_of(["....", "L...", "....", "...."], "falling"), [".L..", "L...", "....", "...."])
        # rising: (x, y) <-> (n-1-y, n-1-x), so the axis runs from the lower left to the upper right
        self.assertEqual(self.grid_of(["M...", "....", "D...", "...."], "rising"), ["M...", "....", "D...", ".D.M"][:2]
                         + ["D...", ".D.M"])

    def test_unknown_mirror_is_refused(self):
        for bad in ("sideways", ["rising"]):
            data = sprite(["M"])
            data["sprites"]["test"]["mirror"] = bad
            self.assertIn('"mirror" must be one of vertical, rising, falling', errors(data))

    def test_diagonal_axis_reported_only_when_it_fits_better(self):
        def report(grid):
            _, rows, ramps, codes, colours = draw_grid.load(sprite(grid))[0]
            return "\n".join(draw_grid.report(rows, ramps, codes, colours))
        arrow = ["..MMM", "...MM", "..M.M", ".M...", "M...."]  # its head breaks the falling axis, not the rising one
        self.assertIn("diagonal axes: rising 100.0%, falling ", report(arrow))
        self.assertNotIn("falling 100.0%", report(arrow))
        self.assertIn("falling 100.0%", report([row[::-1] for row in arrow]))
        self.assertNotIn("diagonal", report([".MM.", "MMMM", ".MM.", ".MM."]))

    def test_slot_grey_counts_only_the_rim(self):
        pal = {"G": "#82848b", "D": "#202020"}
        _, rows, *_ = draw_grid.load(sprite(["GDD", "DGD", "DDD"], palette=pal))[0]
        self.assertEqual(draw_grid.near_slot_grey(rows), [(0, 0)])

    def test_silhouette_sheet_is_flat(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d) / "s.json"
            src.write_text(json.dumps(sprite(["ML", ".D"])), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(draw_grid.main([str(src), "--out", str(pathlib.Path(d) / "out")]), 0)
            _, _, rows = check_texture.read_png(pathlib.Path(d) / "out-preview" / "silhouettes.png")
            self.assertEqual({p for row in rows for p in row},
                             {draw_grid.SHAPE, draw_grid.SLOT_BG, draw_grid.PANEL_BG})


class CommandLine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)

    def run_script(self, script, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
        return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True, env=env)

    def test_checker_reports_a_missing_file_and_still_checks_the_rest(self):
        check_texture.write_png(self.dir / "good.png", [[MID] * 16 for _ in range(16)])
        r = self.run_script(SCRIPTS / "check_texture.py", self.dir / "gone.png", self.dir / "good.png")
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        self.assertRegex(r.stdout, r"ERR  .*gone\.png\n +ERR +can't read: no such file or folder")
        self.assertIn("good.png", r.stdout)
        self.assertIn("2 texture(s), 1 with errors", r.stdout)

    def test_drawing_leaves_no_cache_in_the_skill_folder(self):
        scripts = self.dir / "scripts"
        scripts.mkdir()
        for name in ("draw_grid.py", "check_texture.py"):
            shutil.copy(SCRIPTS / name, scripts)
        source = self.dir / "sprites.json"
        source.write_text(json.dumps(sprite(["M" * 16] * 16)), encoding="utf-8")
        r = self.run_script(scripts / "draw_grid.py", source, "--out", self.dir / "out")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertEqual(sorted(f.name for f in scripts.iterdir()), ["check_texture.py", "draw_grid.py"])


if __name__ == "__main__":
    unittest.main()
