"""Tests for minecraft-style-art's machine_block.py and the LOOK lines of preview_block.py.

    python -m unittest discover -s tests

Standard library only.
"""
import copy
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "art" / "minecraft-style-art" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_texture  # noqa: E402
import machine_block  # noqa: E402
import preview_block  # noqa: E402

BODY = {"layout": "split", "upper": "pale steel", "lower": "iron"}
MACHINE = {"body": BODY, "palette": {"K": "#101114", "O": "#e0661c"},
           "patches": {"front": {"at": [3, 2], "grid": ["KKKKKKKKKK"] * 7},
                       "front_on": {"at": [4, 3], "grid": ["OOOOOOOO", "O......O"]}}}
SIDES = ("north", "west", "south", "east")


def with_(**changes):
    data = copy.deepcopy(MACHINE)
    data.update(changes)
    return data


class Body(unittest.TestCase):
    def test_every_layout_and_material_gives_six_full_faces(self):
        for layout in machine_block.LAYOUTS:
            for name in machine_block.MATERIALS:
                faces = machine_block.build({"body": {"layout": layout, "upper": name, "lower": "iron", "band": "brass"}})
                self.assertEqual(set(faces), set(preview_block.FACES))
                for rows in faces.values():
                    self.assertEqual({len(rows)} | {len(r) for r in rows}, {16})
                    self.assertEqual({p[3] for r in rows for p in r}, {255})

    def test_sides_meet_at_all_four_corners(self):
        for layout in machine_block.LAYOUTS:
            for edge in ("dark", "light", "none"):
                f = machine_block.build({"body": {**BODY, "layout": layout, "edge": edge}})
                for a, b in zip(SIDES, SIDES[1:] + SIDES[:1]):
                    if edge != "none":
                        self.assertEqual([r[-1] for r in f[a]], [r[0] for r in f[b]], (layout, edge, a, b))

    def test_plain_bodies_are_quiet(self):
        for layout in machine_block.LAYOUTS:
            for name in machine_block.MATERIALS:
                faces = machine_block.build({"body": {"layout": layout, "upper": name, "lower": "iron"}})
                for f in preview_block.FACES:
                    self.assertLess(preview_block.busy(faces[f]), 9, (layout, name, f))

    def test_surfaces_are_full_tiles(self):
        for name, text in machine_block.SURFACES.items():
            rows = text.split("\n")
            self.assertEqual([len(r) for r in rows], [16] * 16, name)
            self.assertLessEqual(set(text), set(".ox-\n"), name)

    def test_seam_moves_the_base(self):
        high, low = (machine_block.draw_side(machine_block.read_body({**BODY, "seam": s}), "north") for s in (6, 12))
        self.assertTrue(high[8][5] in "ABCDEFG" and low[8][5] in "abcdefg")

    def test_the_lid_is_closed_and_has_one_plain_rim(self):
        up = machine_block.draw_end(machine_block.read_body({**BODY, "upper": "cream enamel"}), True)
        rim = {up[y][x] for y in range(16) for x in range(16) if min(x, y, 15 - x, 15 - y) == 0}
        self.assertEqual(rim, {"b"})
        self.assertLessEqual({c for row in up[1:-1] for c in row[1:-1]}, set("cfg"))

    def test_rivets_sit_near_the_corners(self):
        plain, dotted = (machine_block.build({"body": {**BODY, "rivets": r}}) for r in (False, True))
        moved = {(x, y) for y in range(16) for x in range(16) if plain["up"][y][x] != dotted["up"][y][x]}
        self.assertEqual(moved, {(2, 2), (13, 2), (2, 13), (13, 13)})

    def test_own_material(self):
        ramp = ["#101010", "#202020", "#303030", "#404040", "#505050"]
        faces = machine_block.build({"body": {**BODY, "upper": ramp}})
        self.assertIn((48, 48, 48, 255), {p for r in faces["north"] for p in r})


class Patches(unittest.TestCase):
    def test_a_patch_changes_its_own_pixels_only(self):
        plain, faces = machine_block.build({"body": BODY}), machine_block.build(MACHINE)
        moved = {(x, y) for y in range(16) for x in range(16) if plain["north"][y][x] != faces["north"][y][x]}
        self.assertEqual(moved, {(x, y) for x in range(3, 13) for y in range(2, 9)})
        self.assertEqual([plain[f] for f in SIDES[1:]], [faces[f] for f in SIDES[1:]])

    def test_working_state_starts_from_the_idle_face(self):
        faces = machine_block.build(MACHINE)
        moved = {(x, y) for y in range(16) for x in range(16) if faces["north"][y][x] != faces["north_on"][y][x]}
        self.assertEqual(moved, {(x, 3) for x in range(4, 12)} | {(4, 4), (11, 4)})
        self.assertNotIn("south_on", faces)

    def test_sides_patch_lands_on_both_sides_and_body_colours_work(self):
        faces = machine_block.build({"body": BODY, "patches": {"sides": {"at": [5, 5], "grid": ["aa"]}}})
        dark = machine_block.colour(machine_block.MATERIALS["pale steel"][1].split()[0])
        self.assertEqual((faces["east"][5][5], faces["west"][5][6]), (dark, dark))
        self.assertNotEqual(faces["south"][5][5], dark)

    def test_own_colour_wins_over_a_body_letter_in_patches_only(self):
        plain = machine_block.build({"body": BODY})
        faces = machine_block.build({"body": BODY, "palette": {"c": "#ff00ff"}, "patches": {"front": {"grid": ["c"]}}})
        self.assertEqual(faces["north"][0][0], (255, 0, 255, 255))
        self.assertEqual(faces["south"], plain["south"])

    def test_the_guide_s_example_builds(self):
        text = (SCRIPTS.parent / "BLOCKS.md").read_text(encoding="utf-8")
        faces = machine_block.build(json.loads(text.split("```json")[1].split("```")[0]))
        self.assertIn("north_on", faces)

    def test_the_example_machines_build_without_notes(self):
        files = sorted((SCRIPTS.parent / "examples").glob("*.json"))
        self.assertEqual(len(files), 3)
        for f in files:
            faces, on = machine_block.split_states(machine_block.build(json.loads(f.read_text(encoding="utf-8"))))
            self.assertIsNotNone(on)
            self.assertEqual(preview_block.look(faces, on), [], f.name)

    def test_mistakes_are_named(self):
        cases = {
            "adamantium": with_(body={**BODY, "upper": "adamantium"}),
            "five colours": with_(body={**BODY, "upper": ["#000000"]}),
            "sideways": with_(body={**BODY, "layout": "sideways"}),
            "seam": with_(body={**BODY, "seam": 40}),
            "'lower'": with_(body={"upper": "iron"}),
            "'Q' at row 0, column 1": with_(patches={"front": {"at": [0, 0], "grid": [".Q"]}}),
            "outside the face": with_(patches={"front": {"at": [15, 0], "grid": ["KK"]}}),
            "frnt": with_(patches={"frnt": {"grid": ["K"]}}),
            "isn't #rrggbb": with_(palette={"K": "black", "O": "#ffffff"}),
        }
        for words, data in cases.items():
            with self.subTest(words), self.assertRaises(machine_block.MachineError) as caught:
                machine_block.build(data)
            self.assertIn(words, str(caught.exception))


class Look(unittest.TestCase):
    def notes(self, faces, on=None):
        return "\n".join(preview_block.look(faces, on))

    def test_a_built_machine_has_no_notes(self):
        self.assertEqual(self.notes(*machine_block.split_states(machine_block.build(MACHINE))), "")

    def test_loud_sides(self):
        faces, _ = machine_block.split_states(machine_block.build(MACHINE))
        stripes = [[((0, 0, 0, 255), (200, 200, 200, 255))[y % 2]] * 16 for y in range(16)]
        self.assertIn("no face leads", self.notes({**faces, **{f: stripes for f in SIDES[1:]}}))

    def test_body_that_stops_at_the_corner(self):
        faces, _ = machine_block.split_states(machine_block.build(MACHINE))
        self.assertIn("don't meet", self.notes({**faces, "west": [[(120, 20, 20, 255)] * 16] * 16}))

    def test_front_with_little_on_it(self):
        faces, _ = machine_block.split_states(machine_block.build(
            {"body": BODY, "palette": {"K": "#000000"}, "patches": {"front": {"at": [6, 6], "grid": ["KKK", "KKK"]}}}))
        self.assertIn("opening bigger", self.notes(faces))

    def test_repeating_spot_in_a_natural_block(self):
        rows = [[(110, 110, 110, 255)] * 16 for _ in range(16)]
        self.assertEqual(self.notes({f: rows for f in preview_block.FACES}), "")
        spot = [[(40, 200, 60, 255) if 4 <= x < 9 and 6 <= y < 11 else p for x, p in enumerate(r)] for y, r in enumerate(rows)]
        self.assertIn("(6, 8) stands out", self.notes({f: spot for f in preview_block.FACES}))


class Command(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.file = self.dir / "m.json"
        self.file.write_text(json.dumps(MACHINE), encoding="utf-8")

    def run_main(self, *args):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = machine_block.main([str(a) for a in args])
        return code, out.getvalue()

    def test_writes_faces_and_sheet_that_the_checker_accepts(self):
        code, text = self.run_main(self.file, "--out", self.dir / "out")
        self.assertEqual(code, 0, text)
        names = {p.stem for p in (self.dir / "out").glob("*.png")}
        self.assertEqual(names, {*preview_block.FACES, "north_on", "sheet"})
        self.assertEqual(check_texture.read_png(self.dir / "out" / "north.png")[:2], (16, 16))

    def test_compares_several_versions(self):
        code, text = self.run_main(self.file, self.file, self.file, "--out", self.dir / "c.png")
        self.assertEqual(code, 0, text)
        self.assertGreater(check_texture.read_png(self.dir / "c.png")[0], 600)

    def test_names_a_leftover_working_face(self):
        self.run_main(self.file, "--out", self.dir / "out")
        self.file.write_text(json.dumps({"body": BODY}), encoding="utf-8")
        self.assertIn("north_on.png is from an earlier run", self.run_main(self.file, "--out", self.dir / "out")[1])

    def test_mistakes_and_list(self):
        self.file.write_text("{", encoding="utf-8")
        code, text = self.run_main(self.file, "--out", self.dir / "out")
        self.assertEqual((code, text[:3]), (2, "ERR"))
        self.assertIn("pale steel", self.run_main("--list")[1])


if __name__ == "__main__":
    unittest.main()
