"""Tests for mc-inspect (snbt.py, inspect_pack.py) and mc-quests (quests.py) on made-up packs and quest books.

    python -m unittest discover -s tests

Standard library only. Every fixture is invented here; real quest books are only used in local checks.
"""
import hashlib
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
INSPECT = ROOT / "skills" / "beta" / "mc-inspect" / "scripts"
QUESTS = ROOT / "skills" / "beta" / "mc-quests" / "scripts"
sys.path.insert(0, str(QUESTS))
import snbt  # noqa: E402

CHAPTER_2101 = """{
\tdefault_quest_shape: "circle"
\tfilename: "getting_started"
\tgroup: ""
\ticon: {
\t\tid: "minecraft:oak_log"
\t}
\tid: "1111111111111111"
\torder_index: 0
\tquest_links: [ ]
\tquests: [
\t\t{
\t\t\tid: "AAAAAAAAAAAAAAAA"
\t\t\ttasks: [{
\t\t\t\tcount: 4L
\t\t\t\tid: "A1A1A1A1A1A1A1A1"
\t\t\t\titem: { count: 1, id: "minecraft:oak_log" }
\t\t\t\ttype: "item"
\t\t\t}]
\t\t\tx: 0.0d
\t\t\ty: 0.0d
\t\t}
\t\t{
\t\t\tdependencies: ["AAAAAAAAAAAAAAAA"]
\t\t\tid: "BBBBBBBBBBBBBBBB"
\t\t\tsize: 1.5d
\t\t\ttasks: [{
\t\t\t\tid: "B1B1B1B1B1B1B1B1"
\t\t\t\ttype: "checkmark"
\t\t\t}]
\t\t\tx: 1.5d
\t\t\ty: 0.0d
\t\t}
\t]
}
"""
DATA = """{
\tdefault_quest_shape: "circle"
\tfallback_locale: "en_us"
\tgrid_scale: 0.5d
\tversion: 13
}
"""
LANG_EN = """{
\tchapter.1111111111111111.title: "Getting Started"
\tquest.AAAAAAAAAAAAAAAA.quest_desc: [
\t\t"Punch a tree."
\t\t""
\t\t"Mock_Pl4yer did it first."
\t]
\tquest.AAAAAAAAAAAAAAAA.title: "Wood"
}
"""


def make_book(root):
    q = root / "quests"
    (q / "chapters").mkdir(parents=True)
    (q / "lang").mkdir()
    (q / "data.snbt").write_text(DATA, encoding="utf-8", newline="\n")
    (q / "chapter_groups.snbt").write_text("{\n\tchapter_groups: [ ]\n}\n", encoding="utf-8", newline="\n")
    (q / "chapters" / "getting_started.snbt").write_text(CHAPTER_2101, encoding="utf-8", newline="\n")
    (q / "lang" / "en_us.snbt").write_text(LANG_EN, encoding="utf-8", newline="\n")
    return q


def run(script, *args):
    r = subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def digest(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


class SnbtTest(unittest.TestCase):
    def test_round_trip(self):
        for text in (CHAPTER_2101, DATA, LANG_EN, "{\n\tx: [[I;\n\t\t1\n\t\t2\n\t]]\n}",
                     '{\n\ta: [ { b: 1b }, { c: "q\\"x" } ]\n\t"ns:key": [L;4L]\n}\n'):
            self.assertEqual(snbt.dumps(snbt.loads(text)), text)

    def test_types(self):
        d = snbt.loads(CHAPTER_2101)
        task = d["quests"][0]["tasks"][0]
        self.assertEqual(task["count"].suffix, "L")
        self.assertTrue(task["item"].inline)
        self.assertEqual(snbt.plain(d)["quests"][1]["size"], 1.5)

    def test_comments_reported(self):
        d = snbt.loads("{\n\t// note\n\ta: 1\n}\n")
        self.assertEqual(d.comments, 1)


class QuestsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.q = make_book(self.tmp)
        self.spec = self.tmp / "spec"
        rc, out = run(QUESTS / "quests.py", "import", self.q, self.spec)
        self.assertEqual(rc, 0, out)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def chapter(self):
        return json.loads((self.spec / "chapters" / "getting_started.json").read_text(encoding="utf-8"))

    def save(self, ch):
        (self.spec / "chapters" / "getting_started.json").write_text(json.dumps(ch, indent=1), encoding="utf-8")

    def hand_edit(self, qid, key, num):
        f = self.q / "chapters" / "getting_started.snbt"
        t = snbt.load(f)
        for quest in t["quests"]:
            if quest["id"] == qid:
                quest[key] = snbt.Num.d(num)
        snbt.dump(t, f)

    def test_unchanged_plans_nothing(self):
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q)
        self.assertIn("0 field changes, 0 new objects, 0 deletions, 0 conflicts", out)

    def test_merge_keeps_hand_edits_and_adds_quests(self):
        ch = self.chapter()
        ch["quests"][0]["x"] = -1.5
        ch["quests"].append({"id": "stone", "dependencies": ["BBBBBBBBBBBBBBBB"],
                             "tasks": [{"type": "item", "item": {"count": 1, "id": "minecraft:cobblestone"}, "count": 8}]})
        self.save(ch)
        lang = json.loads((self.spec / "lang" / "en_us.json").read_text(encoding="utf-8"))
        lang["quest.stone.title"] = "Stone Age"
        (self.spec / "lang" / "en_us.json").write_text(json.dumps(lang), encoding="utf-8")
        self.hand_edit("BBBBBBBBBBBBBBBB", "size", 2.0)
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q, "--apply")
        self.assertEqual(rc, 0, out)
        t = snbt.load(self.q / "chapters" / "getting_started.snbt")
        qs = {quest["id"]: quest for quest in t["quests"]}
        self.assertEqual(qs["AAAAAAAAAAAAAAAA"]["x"].literal(), "-1.5d")
        self.assertEqual(qs["BBBBBBBBBBBBBBBB"]["size"].value, 2.0)  # hand edit kept
        new = [quest for quest in t["quests"] if quest["id"] not in ("AAAAAAAAAAAAAAAA", "BBBBBBBBBBBBBBBB")][0]
        self.assertRegex(new["id"], r"^[0-9A-F]{16}$")
        self.assertEqual(new["dependencies"], ["BBBBBBBBBBBBBBBB"])
        self.assertEqual(new["x"].value, 3.0)  # 1.5 to the right of its parent, the chapter's spacing
        self.assertEqual(new["tasks"][0]["count"].literal(), "8L")
        self.assertEqual(new["tasks"][0]["item"]["count"].literal(), "1")
        en = snbt.load(self.q / "lang" / "en_us.snbt")
        self.assertEqual(en[f"quest.{new['id']}.title"], "Stone Age")
        self.assertEqual(list(en), sorted(en))
        self.assertTrue(list((self.spec / ".backups").iterdir()))
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q)
        self.assertIn("0 field changes, 0 new objects, 0 deletions, 0 conflicts", out)

    def test_conflict_writes_nothing(self):
        ch = self.chapter()
        ch["quests"][1]["x"] = 9.0
        self.save(ch)
        self.hand_edit("BBBBBBBBBBBBBBBB", "x", 4.0)
        before = digest(self.q)
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q, "--apply")
        self.assertEqual(rc, 1)
        self.assertIn("CONFLICT quest BBBBBBBBBBBBBBBB field 'x'", out)
        self.assertEqual(digest(self.q), before)

    def test_delete_needs_flag(self):
        ch = self.chapter()
        ch["quests"] = ch["quests"][:1]
        self.save(ch)
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q, "--apply")
        self.assertIn("--allow-delete", out)
        rc, out = run(QUESTS / "quests.py", "write", self.spec, self.q, "--apply", "--allow-delete")
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(snbt.load(self.q / "chapters" / "getting_started.snbt")["quests"]), 1)

    def test_import_guards(self):
        ch = self.chapter()
        ch["quests"][0]["x"] = 5.0
        self.save(ch)
        rc, out = run(QUESTS / "quests.py", "import", self.q, self.spec)
        self.assertNotEqual(rc, 0)
        self.assertIn("never written", out)
        rc, out = run(QUESTS / "quests.py", "import", self.q, self.q / "spec")
        self.assertNotEqual(rc, 0)
        self.assertTrue((self.q / "chapters" / "getting_started.snbt").exists())

    def test_check_finds_dangling_dependency(self):
        ch = self.chapter()
        ch["quests"][1]["dependencies"] = ["CCCCCCCCCCCCCCCC"]
        self.save(ch)
        rc, out = run(QUESTS / "quests.py", "check", self.spec)
        self.assertEqual(rc, 1)
        self.assertIn("depends on CCCCCCCCCCCCCCCC", out)


class InspectTest(unittest.TestCase):
    def test_report_and_query(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            gd = tmp / "minecraft"
            (gd / "mods").mkdir(parents=True)
            with zipfile.ZipFile(gd / "mods" / "mockmod-1.0.jar", "w") as z:
                z.writestr("fabric.mod.json", json.dumps({"id": "mockmod", "name": "Mock Mod", "version": "1.0"}))
                z.writestr("assets/mockmod/lang/en_us.json", json.dumps({"item.mockmod.gear": "§6Gear",
                                                                         "block.mockmod.press": "Press"}))
                z.writestr("assets/mockmod/models/item/press.json", "{}")
                z.writestr("data/mockmod/recipe/gear.json", json.dumps({
                    "type": "minecraft:crafting_shaped", "key": {"#": {"tag": "c:ingots/iron"}},
                    "pattern": ["##"], "result": {"id": "mockmod:gear", "count": 2}}))
                z.writestr("data/c/tags/item/ingots/iron.json", json.dumps({"values": ["minecraft:iron_ingot"]}))
            make_book(gd / "config" / "ftbquests")
            out = tmp / "out"
            rc, text = run(INSPECT / "inspect_pack.py", gd, "--out", out)
            self.assertEqual(rc, 0, text)
            r = json.loads((out / "pack-report.json").read_text(encoding="utf-8"))
            self.assertEqual(r["items"]["mockmod:gear"]["names"]["en_us"], "Gear")
            self.assertEqual(r["items"]["mockmod:press"]["names"]["en_us"], "Press")
            self.assertEqual(r["recipes"]["mockmod:gear"]["out"], [{"id": "mockmod:gear", "count": 2}])
            self.assertEqual(r["quests"]["quests"], 2)
            self.assertIn("minecraft:oak_log", r["quests"]["unknown_items"])  # no vanilla jar in this fixture
            rc, text = run(INSPECT / "inspect_pack.py", "query", out, "item", "mockmod:gear")
            self.assertIn("#c:ingots/iron", text)
            rc, text = run(INSPECT / "inspect_pack.py", "check", out, gd)
            self.assertIn("FRESH", text)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
