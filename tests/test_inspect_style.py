"""Tests for mc-inspect's style parts: png.py, nbt.py, inspect_textures.py, inspect_multiblock.py, agent_job.py.

    python -m unittest discover -s tests

Standard library only. Every texture, structure, script and report is invented here.
"""
import gzip
import io
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "beta" / "mc-inspect" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import agent_job  # noqa: E402
import inspect_textures  # noqa: E402
import nbt  # noqa: E402
import png  # noqa: E402


def run(script, *args, env=None):
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8", env=env)
    return r.returncode, r.stdout + r.stderr


def png_bytes(rows):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "t.png"
        png.write_png(p, rows)
        return p.read_bytes()


def framed_panel():
    """16x16 solid grey panel with a dark 1-pixel border, lighter on the top-left edge."""
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                v = 70 if (x == 0 or y == 0) else 40
            else:
                v = 160 if (x + y) % 5 else 140
            row.append((v, v, v, 255))
        rows.append(row)
    return rows


def outlined_item():
    """A 16x16 orange disc with a dark outline on a clear background."""
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            d = (x - 7.5) ** 2 + (y - 7.5) ** 2
            row.append((0, 0, 0, 0) if d > 36 else (60, 30, 10, 255) if d > 25 else (230, 140, 40, 255))
        rows.append(row)
    return rows


# --- a tiny NBT writer for structure templates ---

def _s(name):
    b = name.encode()
    return struct.pack(">H", len(b)) + b


def _tag(t, name, payload):
    return bytes([t]) + _s(name) + payload


def _compound(items):
    return b"".join(items) + b"\x00"


def _list_ints(name, values):
    return _tag(9, name, bytes([3]) + struct.pack(">i", len(values)) + b"".join(struct.pack(">i", v) for v in values))


def structure_nbt(size, palette, blocks):
    pal = bytes([10]) + struct.pack(">i", len(palette)) + b"".join(
        _compound([_tag(8, "Name", _s(n))]) for n in palette)
    blk = bytes([10]) + struct.pack(">i", len(blocks)) + b"".join(
        _compound([_list_ints("pos", list(p)), _tag(3, "state", struct.pack(">i", s))]) for p, s in blocks)
    root = _compound([_list_ints("size", list(size)), _tag(9, "palette", pal), _tag(9, "blocks", blk)])
    return gzip.compress(bytes([10]) + _s("") + root)


GT_SCRIPT = """// a made-up machine
StartupEvents.registry('gtceu:machine', event => {
    event.create('mock_press', 'multiblock')
        .pattern(definition => FactoryBlockPattern.start()
            .aisle('CCC', 'CGC', 'CCC')
            .aisle('CCC', 'G G', 'CCC')
            .aisle('CCC', 'C@C', 'CCC')
            .where('C', Predicates.blocks('gtceu:mock_casing').or(Predicates.abilities(PartAbility.IMPORT_ITEMS)))
            .where('G', Predicates.blocks('gtceu:tempered_glass'))
            .where(' ', Predicates.air())
            .where('@', Predicates.controller(Predicates.blocks(definition.get())))
            .build());
});
// event.create('old_machine', 'multiblock').pattern(d => FactoryBlockPattern.start().aisle('XX').build())
/* event.create('older', 'multiblock').pattern(d => FactoryBlockPattern.start().aisle('YY').build()) */
"""

PATCHOULI_PAGE = {"name": "Mock altar", "pages": [
    {"type": "text", "text": "x"},
    {"type": "multiblock", "multiblock": {"mapping": {"P": "mockmod:pedestal", "0": "mockmod:altar"},
                                          "pattern": [["P P", " 0 ", "P P"]]}},
    {"type": "multiblock", "multiblock_id": "mockmod:big_ritual"}]}


def make_pack(root):
    gd = root / "minecraft"
    (gd / "mods").mkdir(parents=True)
    with zipfile.ZipFile(gd / "mods" / "mockmod-1.0.jar", "w") as z:
        z.writestr("fabric.mod.json", json.dumps({"id": "mockmod", "name": "Mock Mod", "version": "1.0"}))
        z.writestr("assets/mockmod/textures/block/casings/steel_casing.png", png_bytes(framed_panel()))
        z.writestr("assets/mockmod/textures/item/gear.png", png_bytes(outlined_item()))
        z.writestr("assets/mockmod/textures/block/broken.png", b"not a png")
        z.writestr("data/mockmod/structures/multiblocks/press.nbt", structure_nbt(
            (3, 2, 1), ["mockmod:steel_casing", "mockmod:item_port", "minecraft:air"],
            [((0, 0, 0), 0), ((1, 0, 0), 1), ((2, 0, 0), 0), ((0, 1, 0), 0), ((1, 1, 0), 2), ((2, 1, 0), 0)]))
        z.writestr("assets/mockmod/patchouli_books/guide/en_us/entries/altar.json", json.dumps(PATCHOULI_PAGE))
        z.writestr("assets/mockmod/patchouli_books/guide/zh_cn/entries/altar.json", json.dumps(PATCHOULI_PAGE))
    (gd / "kubejs" / "startup_scripts").mkdir(parents=True)
    (gd / "kubejs" / "startup_scripts" / "press.js").write_text(GT_SCRIPT, encoding="utf-8")
    (root / "instance.cfg").write_text("name=Mock\n", encoding="utf-8")
    return root


def adam7_png(rows):
    """Encode RGBA rows as an interlaced (Adam7) PNG, filter 0 on every line."""
    import zlib
    h, w = len(rows), len(rows[0])
    raw = b""
    for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)):
        for y in range(y0, h, dy):
            line = [rows[y][x] for x in range(x0, w, dx)]
            if line:
                raw += b"\x00" + bytes(v for p in line for v in p)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 1))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class PngNbtTest(unittest.TestCase):
    def test_interlaced(self):
        rows = [[(x * 16, y * 16, (x + y) * 8, 255 if (x + y) % 3 else 0) for x in range(13)] for y in range(11)]
        self.assertEqual(png.read_png(adam7_png(rows)), (13, 11, rows))

    def test_png_round_trip(self):
        rows = outlined_item()
        w, h, back = png.read_png(png_bytes(rows))
        self.assertEqual((w, h), (16, 16))
        self.assertEqual(back, rows)

    def test_structure_template(self):
        size, blocks = nbt.structure(nbt.read_nbt(structure_nbt((2, 1, 1), ["a:x", "a:y"], [((0, 0, 0), 0), ((1, 0, 0), 1)])))
        self.assertEqual(size, (2, 1, 1))
        self.assertEqual([b[1] for b in blocks], ["a:x", "a:y"])


class MeasureTest(unittest.TestCase):
    def test_framed_panel(self):
        m = inspect_textures.measure(png_bytes(framed_panel()), None)
        self.assertLess(m["ring"], -8)
        self.assertGreater(m["light"], 0)
        self.assertNotIn("edge", m)
        self.assertEqual(m["clear"], 0)

    def test_outlined_item(self):
        m = inspect_textures.measure(png_bytes(outlined_item()), None)
        self.assertLess(m["edge"], -10)
        self.assertNotIn("ring", m)
        self.assertIn("orange", m["hues"])


class PackRunTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = make_pack(pathlib.Path(cls.tmp.name) / "inst")
        cls.out = pathlib.Path(cls.tmp.name) / "out"

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_textures(self):
        code, text = run("inspect_textures.py", self.root, "--mod", "mockmod", "--out", self.out)
        self.assertEqual(code, 0, text)
        md = (self.out / "textures" / "mockmod.md").read_text(encoding="utf-8")
        self.assertIn("## block/casings (1 textures)", md)
        self.assertIn("## item (1 textures)", md)
        self.assertIn("Unreadable: 1", md)
        self.assertTrue((self.out / "textures" / "sheets" / "mockmod" / "block_casings.png").exists())
        code, text = run("inspect_textures.py", "list", self.root)
        self.assertIn("mockmod", text)

    def test_multiblocks(self):
        code, text = run("inspect_multiblock.py", self.root, "--out", self.out)
        self.assertEqual(code, 0, text)
        data = json.loads((self.out / "multiblocks" / "multiblocks.json").read_text(encoding="utf-8"))
        by = {(s["mod"], s["name"]): s for s in data["structures"]}
        self.assertEqual(sorted(by), [("kubejs/gtceu", "mock_press"), ("mockmod", "altar#1"), ("mockmod", "press")])
        press = by[("kubejs/gtceu", "mock_press")]["m"]
        self.assertEqual(press["size"], [3, 3, 3])
        self.assertEqual(press["controller"]["faces"], ["front"])  # the last aisle is the front
        self.assertEqual(press["controller"]["layer"], "2/3")
        self.assertTrue(press["controller"]["centred"])
        self.assertTrue(press["mirror_left_right"])
        self.assertIn("glass", press["roles"])
        self.assertEqual(press["roles"]["casing+port"], 18 + 4)
        tpl = by[("mockmod", "press")]["m"]
        self.assertEqual(tpl["blocks"], 5)
        self.assertEqual(tpl["roles"], {"casing": 4, "port": 1})
        self.assertEqual(by[("mockmod", "altar#1")]["m"]["controller"]["role"], "centre")
        self.assertEqual(len(data["unreadable"]), 1)  # the multiblock_id page, counted once (en_us only)
        self.assertNotIn("old_machine", json.dumps(data))  # commented out
        self.assertTrue((self.out / "multiblocks" / "kubejs-gtceu.md").exists())


class AgentJobTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = pathlib.Path(self.tmp.name) / "out"
        (self.out / "textures").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_brief_scrubs_own_paths_and_refuses_personal_data(self):
        good = self.out / "textures" / "mockmod.md"
        good.write_text(f"# Textures\nsheet {self.out.resolve() / 'textures' / 'x.png'}\n", encoding="utf-8")
        code, text = run("agent_job.py", "brief", self.out, "--name", "job1", "--about", "Describe mockmod.",
                         "--input", good)
        self.assertEqual(code, 0, text)
        staged = (self.out / "jobs" / "job1" / "inputs" / "textures" / "mockmod.md").read_text(encoding="utf-8")
        self.assertIn("sheet textures", staged)
        self.assertNotIn(str(self.out.resolve()), staged)
        bad = self.out / "bad.md"
        home_path = "/" + "home/mock/x"  # built here so the repo's own path check doesn't flag this file
        bad.write_text(f"by Mock_Pl4yer mock@example.com 123e4567-e89b-12d3-a456-426614174000 {home_path}\n",
                       encoding="utf-8")
        opts = self.out / "options.txt"
        opts.write_text("lastServer:x\n", encoding="utf-8")
        code, text = run("agent_job.py", "brief", self.out, "--name", "job2", "--about", "x", "--input", bad,
                         "--input", opts)
        self.assertEqual(code, 1)
        for word in ("e-mail", "UUID", "path", "options.txt"):
            self.assertIn(word, text)
        self.assertFalse((self.out / "jobs" / "job2").exists())

    def test_brief_needs_a_rights_note_for_images(self):
        sheet = self.out / "sheet.png"
        sheet.write_bytes(b"made up")
        base = ("agent_job.py", "brief", self.out, "--name", "job3", "--about", "x", "--input", sheet)
        for extra in ((), ("--image-rights", " ")):
            code, text = run(*base, *extra)
            self.assertEqual(code, 1)
            self.assertIn("--image-rights", text)
            self.assertFalse((self.out / "jobs" / "job3").exists())
        code, text = run(*base, "--image-rights", "asked mock@example.com")
        self.assertEqual(code, 1)
        self.assertIn("--image-rights: e-mail", text)
        code, text = run(*base, "--image-rights", "Mock Mod textures: MIT, LICENSE in its repository")
        self.assertEqual(code, 0, text)
        job = json.loads((self.out / "jobs" / "job3" / "job.json").read_text(encoding="utf-8"))
        self.assertIn("MIT", job["image_rights"])

    def test_check(self):
        job = self.out / "jobs" / "j"
        job.mkdir(parents=True)
        body = "\n".join(f"## {s}\n\n- rule [textures/mockmod.md, item: edge -20]\n" for s in agent_job.SECTIONS)
        (job / "report.md").write_text(body, encoding="utf-8")
        code, text = run("agent_job.py", "check", job)
        self.assertEqual(code, 0, text)
        (job / "report.md").write_text(body.replace("## Don'ts", "## Other") + "\n## Palette\n- no source here\n",
                                       encoding="utf-8")
        code, text = run("agent_job.py", "check", job)
        self.assertEqual(code, 1)
        self.assertIn("missing section: Don'ts", text)
        self.assertIn("without a [source]", text)

    def test_run_without_agy_gives_manual_route(self):
        job = self.out / "jobs" / "j"
        job.mkdir(parents=True)
        (job / "job.json").write_text(json.dumps({"name": "j", "model": None}), encoding="utf-8")
        env = dict(os.environ, PATH=str(pathlib.Path(sys.executable).parent), LOCALAPPDATA=self.tmp.name,
                   HOME=self.tmp.name, USERPROFILE=self.tmp.name)
        code, text = run("agent_job.py", "run", job, env=env)
        self.assertEqual(code, 2, text)
        self.assertIn("Manual route", text)

    def test_answer_text_shapes(self):
        self.assertEqual(agent_job.answer_text(json.dumps({"status": "SUCCESS", "response": "## Palette"})), "## Palette")
        self.assertEqual(agent_job.answer_text(json.dumps([{"x": 1}, {"result": "done"}])), "done")


if __name__ == "__main__":
    unittest.main()
