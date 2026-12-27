"""Tests for minecraft-style-art's machine_block.py and the LOOK lines of preview_block.py.

    python -m unittest discover -s tests

Standard library only.
"""
import copy
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "art" / "minecraft-style-art" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_texture  # noqa: E402
import block_styles  # noqa: E402
import face_layers  # noqa: E402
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
        self.assertEqual(len(files), 5)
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


def layered(*layers, face="front", **more):
    return machine_block.build({"body": BODY, "palette": {"K": "#101010", "W": "#f0f0f0", "R": "#c80000"},
                                "layers": {face: list(layers)}, **more})


HOLE = {"name": "hole", "fill": "K", "at": [4, 4], "size": [4, 4]}
WHOLE = {"fill": "K"}
PINNED = {"stone bricks": 1697275401, "bricks": 1323113396, "planks": 216329847}


class Layers(unittest.TestCase):
    def moved(self, faces, face="north", other=None):
        other = other or machine_block.build({"body": BODY})[face]
        return {(x, y) for y in range(16) for x in range(16) if faces[face][y][x] != other[y][x]}

    def box(self, x, y, w, h):
        return {(i, j) for i in range(x, x + w) for j in range(y, y + h)}

    def test_patches_and_the_same_layers_give_the_same_block(self):
        for f in (SCRIPTS.parent / "examples").glob("furnace_*.json"):
            data = json.loads(f.read_text(encoding="utf-8"))
            patches = data.pop("patches")
            layers = {"front": [patches["front"], {**patches["front_on"], "when": "on"}]}
            self.assertEqual(machine_block.build({**data, "layers": layers}), machine_block.build({**data, "patches": patches}))

    def test_a_layer_s_mask_limits_that_layer_only(self):
        faces = layered({**WHOLE, "mask": {"at": [2, 2], "size": [5, 3]}}, {"fill": "W", "at": [12, 12], "size": [1, 1]})
        self.assertEqual(self.moved(faces), self.box(2, 2, 5, 3) | {(12, 12)})

    def test_mask_forms(self):
        cases = [({"at": [3, 3], "grid": ["##", ".#"]}, {(3, 3), (4, 3), (4, 4)}),
                 ({"layer": "hole"}, self.box(4, 4, 4, 4)),
                 ({"layer": "hole", "shift": [1, 1]}, self.box(5, 5, 4, 4)),
                 ({"layer": "hole", "invert": True}, self.box(0, 0, 16, 16) - self.box(4, 4, 4, 4)),
                 ([{"layer": "hole"}, {"at": [0, 0], "size": [6, 16]}], self.box(4, 4, 2, 4))]
        for mask, expected in cases:
            with self.subTest(mask):
                faces = layered(HOLE, {"fill": "R", "mask": mask})
                red = {(x, y) for y in range(16) for x in range(16) if faces["north"][y][x][:3] == (200, 0, 0)}
                self.assertEqual(red, expected)

    def test_a_mask_layer_changes_everything_under_it_and_nothing_above(self):
        faces = layered({**WHOLE, "fill": "W"}, HOLE, {"shade": -50}, {"fill": "W", "at": [0, 0], "size": [1, 1]})["north"]
        self.assertEqual([faces[0][0][0], faces[0][1][0], faces[5][5][0]], [240, 120, 8])

    def test_an_effect_on_a_drawn_layer_stays_in_that_layer(self):
        faces = layered({**WHOLE, "fill": "W"}, {**HOLE, "fill": "W", "shade": -50})["north"]
        self.assertEqual([faces[0][0][0], faces[5][5][0]], [240, 120])

    def test_opacity_and_soft_masks_let_the_layers_under_show(self):
        half = layered({"fill": "K"}, {"fill": "W", "opacity": 0.5})["north"][0][0]
        soft = layered({"fill": "K"}, {"fill": "W", "mask": {"grid": ["5"]}})["north"]
        self.assertEqual((half, soft[0][0], soft[0][1]), ((128, 128, 128, 255), (128, 128, 128, 255), (16, 16, 16, 255)))

    def test_gradient_runs_in_even_steps_each_way(self):
        for toward, at in {"down": (0, 15), "up": (0, 0), "right": (15, 0), "left": (0, 0)}.items():
            face = layered({**WHOLE, "gradient": {"from": "K", "to": "W", "toward": toward, "steps": 4}})["north"]
            self.assertEqual(len({p for r in face for p in r}), 4)
            self.assertEqual(face[at[1]][at[0]][0], 240, toward)
        shades = layered({"fill": "W"}, {"gradient": {"from": 0, "to": -50}, "mask": {"at": [0, 4], "size": [16, 6]}})["north"]
        self.assertEqual([shades[y][3][0] for y in (3, 4, 7, 9, 10)], [240, 240, 180, 120, 240])

    def test_recolor_by_material_or_by_swap(self):
        plain = machine_block.build({"body": BODY})["south"]
        brass = set(machine_block.read_body({**BODY, "upper": "brass"})["codes"].values())
        body = layered({"recolor": "brass"}, face="back")["south"]
        self.assertLessEqual({p for r in body for p in r}, brass)
        self.assertNotEqual(body, plain)
        swapped = layered(HOLE, {"recolor": {"K": "R"}})["north"]
        self.assertEqual((swapped[5][5], swapped[0][0]), ((200, 0, 0, 255), plain[0][0]))

    def test_drawn_style_repeats_with_its_seed_and_changes_with_another(self):
        for kind in block_styles.STYLES:
            with self.subTest(kind):
                first = block_styles.tones(kind, 7)
                block_styles.tones.cache_clear()
                self.assertEqual(first, block_styles.tones(kind, 7))
                self.assertEqual(len({block_styles.tones(kind, s) for s in range(12)}), 12)

    def test_drawn_pixels_never_change_between_versions(self):
        # A shipped texture must come out the same later. If this fails, the generator changed: put it back.
        self.assertEqual({k: zlib.crc32(repr(block_styles.tones(k, 7)).encode()) for k in block_styles.STYLES}, PINNED)

    def test_every_included_picture_is_credited(self):
        names = {p.stem.replace("_", " ") for p in block_styles.BASES.glob("*.png")}
        self.assertEqual(names, set(block_styles.PICTURES))
        credits = (block_styles.BASES / "CREDITS.md").read_text(encoding="utf-8")
        for name in names:
            self.assertIn(f"`{name.replace(' ', '_')}.png`", credits)

    def test_every_surface_works_on_any_colour(self):
        for kind in [*block_styles.STYLES, *block_styles.PICTURES]:
            for colour in ((122, 79, 168), (240, 236, 220), (20, 20, 24), (128, 128, 128)):
                with self.subTest(kind=kind, colour=colour):
                    pixels = [p for r in block_styles.tile(kind, colour) for p in r]
                    self.assertGreater(len(set(pixels)), 3)
                    if kind in block_styles.PICTURES:       # the drawn ones keep their approved pixels, also on near-white
                        self.assertLess(pixels.count((255, 255, 255, 255)), 8)
                        for k in range(3):
                            self.assertAlmostEqual(sum(p[k] for p in pixels) / 256, colour[k], delta=20)
                    flat = block_styles.tile(kind, colour, strength=0)
                    self.assertEqual({p for r in flat for p in r}, {(*colour, 255)})

    def test_a_picture_without_a_colour_stays_itself(self):
        rows = check_texture.read_png(block_styles.BASES / "dirt.png")[2]
        self.assertEqual(block_styles.tile("dirt"), rows)
        self.assertEqual(layered({"fill": "dirt"})["north"], rows)

    def test_style_as_a_layer(self):
        faces = layered({"style": "dirt", "mask": {"at": [4, 4], "size": [6, 6]}})
        self.assertLessEqual(self.moved(faces), self.box(4, 4, 6, 6))
        self.assertEqual(layered({"fill": "#7a4fa8", "style": "dirt"})["north"], block_styles.tile("dirt", (122, 79, 168)))
        self.assertEqual(layered({"fill": "K", "style": {"kind": "bricks", "seed": 5}})["north"],
                         block_styles.tile("bricks", (16, 16, 16), 5))
        brass = layered({"fill": "K", "recolor": "brass", "style": "stone bricks"})["north"]
        self.assertEqual(brass, block_styles.tile("stone bricks", machine_block.colour("#b38736")))

    def test_blocks_from_a_jar_and_from_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp, blue = pathlib.Path(tmp), [[(0, 0, 200 + (x + y) % 9, 255) for x in range(16)] for y in range(16)]
            check_texture.write_png(tmp / "a.png", blue * 2)                    # two frames, so an animated block
            check_texture.write_png(tmp / "glass.png", [[(0, 0, 0, 0)] * 16] * 16)
            check_texture.write_png(tmp / "big.png", [[(0, 0, 0, 255)] * 32] * 32)
            with zipfile.ZipFile(tmp / "mod.jar", "w") as z:
                z.write(tmp / "a.png", "assets/mymod/textures/block/ore/blue.png")
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(out):
                run = lambda *a: block_styles.main([*a, "--out", str(tmp / "t.png")])  # noqa: E731
                self.assertEqual(run("mymod:ore/blue", "--jar", str(tmp / "mod.jar")), 0)
                self.assertEqual(check_texture.read_png(tmp / "t.png")[2], blue)
                self.assertEqual(run(str(tmp / "a.png"), "--color", "#7a4fa8"), 0)
                self.assertEqual(run("mymod:gone", "--jar", str(tmp / "mod.jar")), 2)
                self.assertEqual(run("mymod:x", "--jar", str(tmp / "none.jar")), 2)
                self.assertEqual(run(str(tmp / "glass.png")), 2)
                self.assertEqual(run(str(tmp / "big.png")), 2)
                self.assertEqual(run(str(tmp / "none.png")), 2)
                self.assertEqual(run("lava"), 2)
                self.assertEqual(run("dirt", "--seed", "3"), 2)
                self.assertEqual(run("dirt", "--color", "brown"), 2)
                self.assertEqual(run("bricks", "--seed", "3"), 0)
                self.assertEqual(block_styles.main(["--list"]), 0)
            for words in ("private use only", "mymod:block/ore/blue", "no block picture", "can't read the jar", "see-through",
                          "is 32x32", "unknown style 'lava'", "has no seed", "isn't #rrggbb"):
                self.assertIn(words, out.getvalue())

    def test_the_game_is_looked_for_in_one_place_when_told(self):
        with mock.patch.dict("os.environ", {"MINECRAFT_JAR": "/nowhere/client.jar"}):
            self.assertEqual(block_styles.find_jar(), pathlib.Path("/nowhere/client.jar"))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"APPDATA": tmp}, clear=False), \
                mock.patch.object(pathlib.Path, "home", return_value=pathlib.Path(tmp)):
            block_styles.os.environ.pop("MINECRAFT_JAR", None)
            with self.assertRaises(block_styles.StyleError):
                block_styles.find_jar()

    def test_a_machine_names_the_credit_it_needs(self):
        used = {"layers": {"front": [{"fill": "dirt"}, {"style": {"kind": "minecraft:stone"}}, {"fill": "#112233", "style": "bricks"}]}}
        self.assertEqual(face_layers.surfaces(used), ["bricks", "dirt", "minecraft:stone"])
        self.assertIn("CC BY 4.0", block_styles.credit("dirt"))
        self.assertIsNone(block_styles.credit("bricks"))

    def test_recolor_keeps_a_material_s_tones_in_place(self):
        data = {"body": BODY, "layers": {"front": [{"grid": ["bcd"], "recolor": "brass"}]}}
        ramp = [machine_block.colour(c) for c in machine_block.MATERIALS["brass"][1].split()]
        self.assertEqual(machine_block.build(data)["north"][0][:3], ramp[1:4])
        bronze = machine_block.build({"body": {**BODY, "upper": "bronze", "lower": "bronze"}})["south"]
        painted = machine_block.build({"body": BODY, "layers": {"back": [{"recolor": "bronze"}]}})["south"]
        self.assertEqual(painted, bronze)

    def test_one_odd_pixel_does_not_change_the_rest_of_a_recolor(self):
        greys = {"palette": {"1": "#505050", "2": "#808080", "3": "#b0b0b0", "K": "#000000"}}
        plain = layered({"grid": ["1223", "2212"], "recolor": "brass"}, **greys)["north"]
        odd = layered({"grid": ["1223", "221K"], "recolor": "brass"}, **greys)["north"]
        self.assertEqual((plain[0], plain[1][:3]), (odd[0], odd[1][:3]))

    def test_all_and_around(self):
        faces = machine_block.build({"body": BODY, "layers": {"all": [{"fill": "#808080"}], "around": [{"fill": "#404040"}],
                                                              "front": [{"fill": "#ffffff"}]}})
        self.assertEqual([faces[f][8][8][0] for f in ("up", "down", "south", "west", "north")], [128, 128, 64, 64, 255])

    def test_cut_shows_the_bare_body(self):
        faces = layered(WHOLE, {"cut": True, "mask": {"at": [0, 0], "size": [8, 16]}})
        self.assertEqual(self.moved(faces), self.box(8, 0, 8, 16))

    def test_states(self):
        faces = layered(HOLE, {"when": "idle", "fill": "W", "at": [0, 0], "size": [1, 1]},
                        {"when": "on", "fill": "R", "at": [1, 0], "size": [1, 1]})
        self.assertEqual(self.moved(faces, "north_on", faces["north"]), {(0, 0), (1, 0)})
        self.assertNotIn("north_on", layered(HOLE))

    def test_left_and_sides_stack_in_both_states(self):
        faces = machine_block.build({"body": BODY, "palette": {"K": "#101010", "W": "#f0f0f0"}, "layers": {
            "left": [{"when": "on", "fill": "K", "at": [2, 2], "size": [1, 1]}],
            "sides": [{"fill": "W", "at": [5, 5], "size": [1, 1]}]}})
        self.assertNotIn("west_on", faces)
        self.assertEqual((faces["east_on"][5][5][0], faces["east_on"][2][2][0], faces["east"][5][5][0]), (240, 16, 240))

    def test_mistakes_are_named(self):
        cases = {
            "does nothing": [{"name": "x"}],
            "unknown key 'colour'": [{"colour": "K"}],
            "not both": [{"fill": "K", "grid": ["K"]}],
            "unknown colour 'Q'": [{"fill": "Q"}],
            "row 0, column 1: unknown colour": [{"grid": ["KQ"]}],
            "falls outside": [{"grid": ["K" * 17]}],
            "needs a 'size'": [{"fill": "K", "at": [1, 1]}],
            "inside its mask": [{"shade": 5, "at": [1, 1], "size": [2, 2]}],
            "no layer is called": [{"fill": "K", "mask": {"layer": "gone"}}],
            "leads back to itself": [{"name": "a", "fill": "K", "mask": {"layer": "b"}},
                                     {"name": "b", "fill": "K", "mask": {"layer": "a"}}],
            "already has this name": [HOLE, HOLE],
            "one of size, grid or layer": [{"fill": "K", "mask": {"at": [1, 1]}}],
            "use #, 1-9": [{"fill": "K", "mask": {"grid": ["K"]}}],
            "opacity": [{"fill": "K", "opacity": 2}],
            "on or idle": [{"fill": "K", "when": "off"}],
            "cut is for a mask layer": [{"fill": "K", "cut": True}],
            "two numbers or two colours": [{"gradient": {"from": 1, "to": "K"}}],
            "steps": [{"gradient": {"from": 1, "to": 2, "steps": 1}}],
            "unknown style 'lava'": [{"style": "lava"}],
            "seed has to be": [{"style": {"kind": "bricks", "seed": -1}}],
            "row 1 has 3 characters": [{"grid": ["KKKK", "KKK"]}],
            "only there when idle": [{**HOLE, "when": "idle"}, {"fill": "K", "mask": {"layer": "hole"}}],
            "unknown material": [{"recolor": "adamantium"}],
            "has to be text": [{"fill": "K", "name": ["a"]}],
        }
        for words, layers in cases.items():
            with self.subTest(words), self.assertRaises(machine_block.LayerError) as caught:
                layered(*layers)
            self.assertIn(words, str(caught.exception))
        for words, data in {"same face": {"layers": {"sides": [WHOLE]}, "patches": {"left_on": {"grid": ["K"]}}},
                            "unknown face": {"layers": {"frnt": [WHOLE]}}}.items():
            with self.subTest(words), self.assertRaises(machine_block.LayerError) as caught:
                machine_block.build({"body": BODY, "palette": {"K": "#101010"}, **data})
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
        done = subprocess.run([sys.executable, str(SCRIPTS / "check_texture.py"), "--kind", "block", str(self.dir / "out")],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("7 texture(s)", done.stdout)

    def test_the_top_meets_the_front_as_the_guide_says(self):
        # The game's own mapping: the top's row 0 is north, and the north face is seen from outside, so it is mirrored.
        red = (200, 0, 0, 255)
        faces = machine_block.build({"body": BODY, "palette": {"R": "#c80000"}, "layers": {
            "front": [{"fill": "R", "at": [3, 0], "size": [1, 16]}], "top": [{"fill": "R", "at": [12, 0], "size": [1, 16]}]}})
        joined = preview_block.cube(faces, 64)
        columns = [{x for x, p in enumerate(row) if p and p[0] > 90 and p[1] < 5} for row in joined]
        rows = [c for c in columns if c]
        self.assertTrue(rows and all(min(b) <= max(a) + 1 and min(a) <= max(b) + 1 for a, b in zip(rows, rows[1:])))
        self.assertEqual(faces["north"][0][3], red)

    def test_compares_several_versions(self):
        code, text = self.run_main(self.file, self.file, self.file, "--out", self.dir / "c.png")
        self.assertEqual(code, 0, text)
        self.assertGreater(check_texture.read_png(self.dir / "c.png")[0], 600)

    def test_names_a_leftover_working_face(self):
        self.run_main(self.file, "--out", self.dir / "out")
        self.file.write_text(json.dumps({"body": BODY}), encoding="utf-8")
        self.assertIn("north_on.png is from an earlier run", self.run_main(self.file, "--out", self.dir / "out")[1])

    def test_a_palette_letter_that_hides_a_body_colour_is_named(self):
        self.assertNotIn("replaces the body's own", self.run_main(self.file, "--out", self.dir / "out")[1])
        self.file.write_text(json.dumps(with_(palette={**MACHINE["palette"], "d": "#884422"})), encoding="utf-8")
        self.assertIn("replaces the body's own d in grids", self.run_main(self.file, "--out", self.dir / "out")[1])

    def test_mistakes_and_list(self):
        self.file.write_text("{", encoding="utf-8")
        code, text = self.run_main(self.file, "--out", self.dir / "out")
        self.assertEqual((code, text[:3]), (2, "ERR"))
        self.assertIn("pale steel", self.run_main("--list")[1])


if __name__ == "__main__":
    unittest.main()
