"""Tests for the checkers agents trust before a release: mixins, sides, languages, packs and CI, on made-up projects.

A checker that says "0 errors" about something it never read is worse than none, so those cases come first.

    python -m unittest discover -s tests
"""
import hashlib
import json
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIXIN = "Lorg/spongepowered/asm/mixin/"


def class_file(name, annotations=(), methods=(), strings=()):
    """A minimal class file. annotations: [(type, {key: value})]; methods: [(name, annotations)]."""
    pool, index = [], {}

    def add(entry):
        if entry not in index:
            pool.append(entry)
            index[entry] = len(pool)
        return index[entry]

    def utf(text):
        raw = text.encode()
        return add(b"\x01" + struct.pack(">H", len(raw)) + raw)

    def value(v):
        if isinstance(v, int):
            return b"I" + struct.pack(">H", add(b"\x03" + struct.pack(">i", v)))
        if isinstance(v, list):
            return b"[" + struct.pack(">H", len(v)) + b"".join(value(x) for x in v)
        return (b"c" if v.startswith("L") else b"s") + struct.pack(">H", utf(v))

    def attributes(anns):
        if not anns:
            return struct.pack(">H", 0)
        body = struct.pack(">H", len(anns))
        for typ, vals in anns:
            body += struct.pack(">HH", utf(typ), len(vals))
            for k, v in vals.items():
                body += struct.pack(">H", utf(k)) + value(v)
        return struct.pack(">HHI", 1, utf("RuntimeInvisibleAnnotations"), len(body)) + body

    this = add(b"\x07" + struct.pack(">H", utf(name)))
    for s in strings:
        utf(s)
    body = struct.pack(">HHHHH", 0x21, this, this, 0, 0) + struct.pack(">H", len(methods))
    for method, anns in methods:
        body += struct.pack(">HHH", 1, utf(method), utf("()V")) + attributes(anns)
    body += attributes(list(annotations))
    return b"\xca\xfe\xba\xbe" + struct.pack(">HHH", 0, 61, len(pool) + 1) + b"".join(pool) + body


class Checker(unittest.TestCase):
    script = None

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name).resolve()

    def write(self, files, base="."):
        for name, content in files.items():
            p = self.dir / base / name
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, dict):
                content = json.dumps(content)
            p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return self.dir / base

    def jar(self, files, name="mod.jar"):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w") as z:
            for n, content in files.items():
                z.writestr(n, json.dumps(content) if isinstance(content, dict) else content)
        return path

    def run_script(self, *args):
        r = subprocess.run([sys.executable, "-I", "-B", str(ROOT / self.script), *map(str, args)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertNotIn("Traceback", r.stderr)
        return r.returncode, r.stdout + r.stderr

    def check(self, *args, code, has=(), lacks=()):
        got, text = self.run_script(*args)
        for part in has:
            self.assertIn(part, text)
        for part in lacks:
            self.assertNotIn(part, text)
        self.assertEqual(got, code, text)
        return text


class Mixins(Checker):
    script = "skills/dev/mc-mixin/scripts/mixin_check.py"
    GOOD = {"required": True, "package": "a.mixin", "compatibilityLevel": "JAVA_17", "mixins": ["M"],
            "injectors": {"defaultRequire": 1}}
    RES, SRC = "src/main/resources/a.mixins.json", "src/main/java/a/mixin/M.java"

    def source(self, java, config=None, base="mod"):
        return self.write({self.RES: config or self.GOOD, self.SRC: "package a.mixin;\n" + java}, base)

    def mod_jar(self, config=None, classes=None, **more):
        files = {"fabric.mod.json": {"id": "a", "mixins": ["a.mixins.json"], **more}}
        if config is not False:
            files["a.mixins.json"] = config or self.GOOD
        for name, data in (classes or {}).items():
            files[name + ".class"] = data
        return self.jar(files)

    def test_says_when_there_was_nothing_to_check(self):
        self.check(self.write({"readme.txt": "x"}, "empty"), code=0, has=["no mixin config found"])
        self.check(self.jar({"fabric.mod.json": {"id": "a"}}), code=0, has=["no mixin config found"])

    def test_missing_path_and_corrupt_jar_fail(self):
        self.check(self.dir / "nope.jar", code=1)
        self.check(self.write({"x.jar": "not a zip"}) / "x.jar", code=1, has=["not a zip"])

    def test_good_source_passes(self):
        self.check(self.source("@Mixin(Foo.class)\nclass M { @Inject(method = \"x\", at = @At(\"HEAD\")) void x() {} }"),
                   code=0, has=["@Inject 1", "0 warning(s)"], lacks=["INFO"])

    def test_folder_names_above_the_project_do_not_matter(self):
        for base in ("build/mod", "bin/mod", "java/mod"):
            with self.subTest(base=base):
                self.check(self.source("@Mixin(Foo.class) class M { @Overwrite void x() {} }", base=base),
                           code=0, has=["@Overwrite replaces"])

    def test_build_output_inside_the_project_is_skipped(self):
        folder = self.source("@Mixin(Foo.class) class M {}")
        self.write({"build/resources/old.mixins.json": "broken"}, "mod")
        self.check(folder, code=0, lacks=["old.mixins.json"])

    def test_source_client_target_in_the_common_list(self):
        for java in ("import net.minecraft.client.Minecraft;\n@Mixin(Minecraft.class) class M {}",
                     "@Mixin(net.minecraft.client.Minecraft.class) class M {}",
                     "@Mixin(targets = \"net.minecraft.client.Minecraft$1\") class M {}",
                     "import net.minecraft.client.gui.Gui;\n@Mixin(value = {Foo.class, Gui.Inner.class}, priority = 5) class M {}"):
            with self.subTest(java=java):
                self.check(self.source(java), code=0, has=["client class", "1 warning(s)"])
        self.check(self.source("import net.minecraft.client.Minecraft;\n@Mixin(Foo.class) class M {}"),
                   code=0, has=["0 warning(s)"])

    def test_source_require_zero_after_at(self):
        java = "class M { @Inject(method = \"x()V\", at = @At(value = \"HEAD\"), require = 0) void x() {} }"
        self.check(self.source("@Mixin(Foo.class) " + java), code=0, has=["require = 0"])
        self.check(self.source("@Pseudo @Mixin(Foo.class) " + java), code=0, lacks=["require = 0"])

    def test_source_comments_and_strings_are_not_annotations(self):
        self.check(self.source("// @Overwrite no\n/* @Redirect(no) */\n@Mixin(Foo.class) class M { String s = \"// \"; "
                               "@Redirect(method = \"x\", at = @At(\"HEAD\")) void x() {} }"),
                   code=0, has=["@Redirect 1", "1 warning(s)"], lacks=["Overwrite"])

    def test_config_problems(self):
        self.check(self.source("", {**self.GOOD, "mixins": ["Gone"]}), code=1, has=["lists Gone"])
        self.check(self.source("", {**self.GOOD, "required": False, "mixins": ["Gone"]}), code=0,
                   has=["lists Gone", "isn't true"])
        self.check(self.source("", "{ not json"), code=1, has=["not valid JSON"])
        self.check(self.source("", "[]"), code=1, has=["must be one JSON object"])
        self.check(self.source("", '{"required": true, // why\n "package": "a.mixin", "mixins": ["M",], }'), code=0,
                   has=["trailing commas", "no compatibilityLevel", "no injectors.defaultRequire"])

    def test_jar_annotations(self):
        mixin = class_file("a/mixin/M", [(MIXIN + "Mixin;", {"value": ["Lnet/minecraft/client/Minecraft;"]})],
                           [("one", [(MIXIN + "Overwrite;", {})]), ("two", [(MIXIN + "injection/Redirect;", {})]),
                            ("three", [(MIXIN + "injection/Inject;", {"require": 0})])])
        found = ["Overwrite", "Redirect", "require = 0"]
        self.check(self.mod_jar(classes={"a/mixin/M": mixin}), code=0,
                   has=[*found, "targets net/minecraft/client/Minecraft", "3 warning(s)"])
        self.check(self.mod_jar(classes={"a/mixin/M": mixin}, environment="client"), code=0,
                   has=[*found, "2 warning(s)"], lacks=["targets net/minecraft/client"])

    def test_jar_with_missing_config_or_class_fails(self):
        self.check(self.mod_jar(False), code=1, has=["not in the jar"])
        self.check(self.mod_jar(), code=1, has=["lists M"])

    def test_forge_descriptors(self):
        m = {"a/mixin/M.class": class_file("a/mixin/M"), "a.mixins.json": self.GOOD}
        for name, text in (("META-INF/neoforge.mods.toml", '[[mixins]]\nconfig = "gone.mixins.json"\n'),
                           ("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nMixinConfigs: a.mixins.json,go\r\n ne.mixins.json\r\n")):
            with self.subTest(name=name):
                self.check(self.jar({**m, name: text}), code=1, has=["gone.mixins.json"])


class Sides(Checker):
    script = "skills/beta/mc-sides/scripts/side_check.py"

    def pack(self, side="both"):
        return self.write({"mods/a.pw.toml": f'name = "A"\nfilename = "a.jar"\nside = "{side}"\n'}, "pack")

    def test_unreadable_input_is_not_a_pass(self):
        self.check(self.dir / "nope.jar", code=1, has=["can't be read"])
        self.check(self.write({"x.jar": "not a zip"}) / "x.jar", code=1, has=["can't be read"])
        self.check(self.write({"readme.txt": "x"}, "empty"), code=1, has=["no .jar"])

    def test_declared_sides(self):
        for env, text in (("client", "client only"), ("server", "server only"), ("*", "both / not declared")):
            with self.subTest(env=env):
                self.check(self.jar({"fabric.mod.json": {"id": "a", "environment": env}}), code=0, has=[text])

    def test_client_code_in_a_common_entrypoint(self):
        data = class_file("a/Main", strings=["net/minecraft/client/Minecraft"])
        meta = {"id": "a", "entrypoints": {"main": ["a.Main"]}}
        self.check(self.jar({"fabric.mod.json": meta, "a/Main.class": data}), code=0, has=["WARN", "a.Main"])
        toml = '[[mods]]\nmodId = "a"\n'
        note = [("Lnet/neoforged/fml/common/Mod;", {})]
        open_ = class_file("a/Main", note, strings=["net/minecraft/client/Minecraft"])
        guarded = class_file("a/Main", note, strings=["net/minecraft/client/Minecraft", "CLIENT"])
        self.check(self.jar({"META-INF/neoforge.mods.toml": toml, "a/Main.class": open_}), code=0, has=["no dist guard"])
        self.check(self.jar({"META-INF/neoforge.mods.toml": toml, "a/Main.class": guarded}), code=0, lacks=["WARN"])

    @unittest.skipIf(sys.version_info < (3, 11), "--pack needs tomllib")
    def test_pack(self):
        self.jar({"fabric.mod.json": {"id": "a", "environment": "client"}}, "mods/a.jar")
        self.check("--pack", self.pack(), "--mods", self.dir / "mods", code=0,
                   has=["declares itself client-only", "1 of 1 metafiles matched"])
        self.check("--pack", self.pack("client"), "--mods", self.dir / "mods", code=0, has=["0 warning(s)"])
        self.check("--pack", self.pack("clinet"), code=1, has=["clinet"])

    @unittest.skipIf(sys.version_info < (3, 11), "--pack needs tomllib")
    def test_pack_with_wrong_paths_is_not_a_pass(self):
        self.check("--pack", self.dir / "nope", code=1, has=["no *.pw.toml"])
        self.check("--pack", self.pack(), "--mods", self.dir / "nope", code=1, has=["not a folder"])
        self.jar({"fabric.mod.json": {"id": "b"}}, "other/b.jar")
        self.check("--pack", self.pack(), "--mods", self.dir / "other", code=0, has=["WARN", "0 of 1 metafiles matched"])

    def test_unknown_side_option(self):
        self.check("--sides", "sever", self.dir, code=2, has=["client, server or both"])
        self.check("--sides", code=2, has=["client, server or both"])


class Languages(Checker):
    script = "skills/dev/mc-translation/scripts/lang_check.py"

    def langs(self, base="mod", **files):
        return self.write({f"assets/m/lang/{k}.json": v for k, v in files.items()}, base)

    def test_says_when_there_was_nothing_to_check(self):
        self.check(self.write({"readme.txt": "x"}, "empty"), code=0, has=["no language files found"])

    def test_broken_inputs_fail(self):
        self.check(self.write({"x.jar": "not a zip"}) / "x.jar", code=1, has=["not a zip"])
        folder = self.langs(en_us={"m.a": "A"})
        self.check(folder, "--src", self.dir / "nope", code=1, has=["--src"])
        self.check(self.dir / "nope", code=1)

    def test_folder_names_above_the_project_do_not_matter(self):
        self.check(self.langs("build/mod", en_us="{ broken"), code=1, has=["not valid JSON"])
        folder = self.langs("build/src", en_us={"m.a": "A"})
        self.write({"M.java": 'Component.translatable("m.gone")'}, "build/src")
        self.check(folder, "--src", folder, code=0, has=["m.gone"])

    def test_file_errors(self):
        self.check(self.langs(en_us='{"m.a": "A", "m.a": "B"}'), code=1, has=["appears twice"])
        self.check(self.langs(en_us={"m.a": 5}), code=1, has=["must be one object"])
        self.check(self.langs("caps", en_US={"m.a": "A"}), code=1, has=["capitals"])

    def test_placeholders(self):
        en = {"m.a": "%s hits %s", "m.b": "%1$s of %2$s", "m.c": "100%% of %s"}
        self.check(self.langs(en_us=en, de_de=en), code=0, has=["0 warning(s)"])
        self.check(self.langs(en_us=en, de_de={**en, "m.a": "%s trifft"}), code=0, has=["leaves out argument(s) [2]"])
        self.check(self.langs(en_us=en, de_de={**en, "m.a": "%s %s %s"}), code=0, has=["uses argument(s) [3]"])
        self.check(self.langs(en_us=en, de_de={**en, "m.a": "%d %s"}), code=0, has=["%d"])

    def test_lone_percent_beside_a_placeholder(self):
        self.check(self.langs(en_us={"m.a": "Deals %s damage, 50% faster"}), code=0, has=["a lone %", "1 warning(s)"])
        self.check(self.langs(en_us={"m.a": "50% faster"}), code=0, has=["0 warning(s)"])

    def test_coverage(self):
        text = self.check(self.langs(en_us={"m.a": "Alpha", "m.b": "Beta"}, de_de={"m.a": "Alpha", "m.old": "Alt"}),
                          code=0, has=["1 of 2 keys missing", "1 identical", "1 key(s) not in en_us"])
        self.assertIn("1 warning(s)", text)


class Packs(Checker):
    script = "skills/dev/mc-datapack/scripts/pack_check.py"
    copy = "skills/dev/mc-resource-pack/scripts/pack_check.py"

    def pack(self, files, fmt=48):
        base = tempfile.mkdtemp(dir=self.dir)
        return self.write({"pack.mcmeta": {"pack": {"description": "d", "pack_format": fmt}}, **files}, base)

    def test_pack_mcmeta(self):
        self.check(self.pack({}), code=0)
        self.check(self.write({"data/m/function/a.mcfunction": "say hi"}, "none"), code=1, has=["no pack.mcmeta"])
        self.check(self.write({"pack.mcmeta": {"pack": {"description": "d"}}}, "nofmt"), code=1, has=["no pack_format"])

    def test_names(self):
        self.check(self.pack({"assets/m/textures/item/Ruby.png": b""}), code=1, has=["path must be lowercase"])

    def test_function_calls(self):
        f = "data/m/function/a.mcfunction"
        self.check(self.pack({f: "function m:gone\n"}), code=1, has=["a.mcfunction:1: calls m:gone"])
        self.check(self.pack({f: "execute as @a run function m:a\nfunction other:x\n"}), code=0)
        self.check(self.pack({f: "/say hi\n"}), code=1, has=["without '/'"])

    def test_comments_and_macros_are_not_calls(self):
        self.check(self.pack({"data/m/function/a.mcfunction": "# old: function m:gone\n$function m:part_$(n)\n"}),
                   code=0, has=["0 error(s)"])
        self.check(self.pack({"data/m/function/a.mcfunction": "$function m:gone {x:$(n)}\n"}), code=1, has=["m:gone"])

    def test_folder_rename(self):
        self.check(self.pack({"data/m/functions/a.mcfunction": "say hi"}), code=1, has=["rename to function/"])
        self.check(self.pack({"data/m/function/a.mcfunction": "say hi"}, 26), code=1, has=["rename to functions/"])

    def test_recipe_result(self):
        recipe = "data/m/recipe/a.json"
        self.check(self.pack({recipe: {"result": {"item": "m:a"}}}), code=1, has=['recipes use "id"'])
        self.check(self.pack({recipe: {"result": {"id": "m:a"}}}), code=0)

    def test_models_and_textures(self):
        model = "assets/m/models/item/a.json"
        self.check(self.pack({model: {"textures": {"layer0": "m:item/a"}}}), code=1, has=["texture m:item/a not found"])
        self.check(self.pack({model: {"textures": {"layer0": "m:item/a"}}, "assets/m/textures/item/a.png": b""}), code=0)
        self.check(self.pack({"assets/m/blockstates/a.json": {"variants": {"": {"model": "m:block/a"}}}}), code=1,
                   has=["model m:block/a not found"])


class ResourcePacks(Packs):
    """The same checks through mc-resource-pack's copy."""
    script = Packs.copy


class ReleaseSetup(Checker):
    script = "skills/dev/mc-mod-ci/scripts/ci_check.py"
    FLOW = ".github/workflows/r.yml"

    def flow(self, on="on: [push]", extra="", run="./gradlew build"):
        return self.write({self.FLOW: f"{on}\npermissions:\n  contents: read\njobs:\n  go:\n{extra}    steps:\n"
                                      f"      - uses: actions/checkout@v4\n      - run: {run}\n"}, "repo")

    def git(self, folder, *args):
        subprocess.run(["git", "-C", str(folder), "-c", "safe.directory=*", *args], check=True, capture_output=True)

    def test_wrong_folder_is_not_a_pass(self):
        self.check(self.dir / "nope", code=1, has=["not a folder"])

    def test_good_workflow(self):
        self.check(self.flow(), code=0, has=["0 error(s), 0 warning(s)"])

    def test_publishing_from_a_pull_request(self):
        for on in ("on: [push, pull_request]", '"on": [push, pull_request]', "'on':\n  push:\n  pull_request:",
                   "on:\n  pull_request:\n  push:"):
            with self.subTest(on=on):
                self.check(self.flow(on, run="gh release create v1"), code=1, has=["pull requests trigger"])
        self.check(self.flow("on: [push, pull_request]", "    if: github.event_name == 'push'\n", "gh release create v1"),
                   code=0)

    def test_secrets(self):
        self.check(self.flow(run="echo ${{ secrets.TOKEN }}"), code=0, has=["prints a secret"])
        self.check(self.flow(extra="    env:\n      api_key: abcdefghijklmnop1234\n"), code=1, has=["written into the workflow"])

    def test_tracked_files(self):
        repo = self.write({"libs/mod.jar": b"x", "gradle/wrapper/gradle-wrapper.jar": b"x", "notes.txt": "nothing",
                           "说明.txt": "key mrp_" + "a" * 24}, "repo")
        self.git(repo, "init", "-q")
        self.git(repo, "add", ".")
        self.check(repo, code=1, has=["libs/mod.jar: built jar", "looks like a committed token", "2 error(s)"])

    @unittest.skipIf(sys.version_info < (3, 11), "the packwiz check needs tomllib")
    def test_packwiz_hashes(self):
        def digest(text):
            return hashlib.sha256(text.encode()).hexdigest()
        index = f'hash-format = "sha256"\n[[files]]\nfile = "config/a.txt"\nhash = "{digest("one")}"\n'
        pack = (f'name = "P"\nversion = "1"\n[index]\nfile = "index.toml"\nhash-format = "sha256"\n'
                f'hash = "{digest(index)}"\n[versions]\nminecraft = "1.20.1"\n')
        files = {"pack.toml": pack, "index.toml": index, "config/a.txt": "one", ".gitattributes": "* -text\n"}
        self.check(self.write(files, "pack"), code=0, has=["0 error(s)"])
        self.check(self.write({"config/a.txt": "two"}, "pack"), code=1, has=["changed since the last refresh"])
        self.check(self.write({"index.toml": index + "\n"}, "pack"), code=1, has=["[index] hash doesn't match"])


class PackReleaseSetup(ReleaseSetup):
    """The same checks through mc-pack-ci's copy."""
    script = "skills/beta/mc-pack-ci/scripts/ci_check.py"


if __name__ == "__main__":
    unittest.main()
