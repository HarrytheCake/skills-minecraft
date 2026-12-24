"""Check a mod's mixins for the habits that break other mods or fail silently.

    python scripts/mixin_check.py <mod.jar | mods folder | source folder> [...]
    --all        list every finding (default: at most 5 lines per kind per mod)

What is read:
  mixin configs   *.mixins.json named by fabric.mod.json "mixins", META-INF/*mods.toml [[mixins]], or any
                  *.mixins.json in a source folder: required, compatibilityLevel, injectors.defaultRequire,
                  listed classes that don't exist, common-list mixins that target client classes
  jars            mixin annotations in the class files (Mixin keeps them in the bytecode)
  source          the same annotations in .java files (regex; good enough for a review list)
ERR  = will crash or fail to apply; WARN = blocks other mods or hides failures; INFO = worth a look.
Exit code 1 on any ERR. Standard library only.
"""
import io
import json
import pathlib
import re
import struct
import sys
import zipfile

MIXIN = "Lorg/spongepowered/asm/mixin/"
ANN = {
    MIXIN + "Overwrite;": "Overwrite",
    MIXIN + "injection/Redirect;": "Redirect",
    MIXIN + "injection/ModifyConstant;": "ModifyConstant",
    MIXIN + "injection/Inject;": "Inject",
    MIXIN + "injection/ModifyArg;": "ModifyArg",
    MIXIN + "injection/ModifyArgs;": "ModifyArgs",
    MIXIN + "injection/ModifyVariable;": "ModifyVariable",
    MIXIN + "Mixin;": "Mixin",
    MIXIN + "Pseudo;": "Pseudo",
    MIXIN + "gen/Accessor;": "Accessor",
    MIXIN + "gen/Invoker;": "Invoker",
}
EXTRAS = "Lcom/llamalad7/mixinextras/"
LIMIT = 5
counts = {"ERR": 0, "WARN": 0, "INFO": 0}
checked = []  # every mixin config that was read


def say(level, text):
    counts[level] += 1
    print(f"{level:4} {text}")


# ---- class files -------------------------------------------------------------------------------------------

def parse_class(data):
    """Return (class name, [(member name, [(annotation type, {element: value})])]) incl. the class itself."""
    if data[:4] != b"\xca\xfe\xba\xbe":
        return None, []
    pos, cp = 10, [None]
    n = struct.unpack(">H", data[8:10])[0]
    i = 1
    while i < n:
        tag = data[pos]
        if tag == 1:
            ln = struct.unpack(">H", data[pos + 1:pos + 3])[0]
            cp.append(data[pos + 3:pos + 3 + ln].decode("utf-8", "replace"))
            pos += 3 + ln
        elif tag in (3, 4):
            cp.append(struct.unpack(">i", data[pos + 1:pos + 5])[0] if tag == 3 else None)
            pos += 5
        elif tag in (5, 6):
            cp.append(None)
            cp.append(None)
            pos += 9
            i += 1
        elif tag in (7, 8, 16, 19, 20):
            cp.append(("ref", struct.unpack(">H", data[pos + 1:pos + 3])[0]))
            pos += 3
        elif tag in (9, 10, 11, 12, 17, 18):
            cp.append(None)
            pos += 5
        elif tag == 15:
            cp.append(None)
            pos += 4
        else:
            return None, []
        i += 1

    def utf(idx):
        v = cp[idx] if 0 < idx < len(cp) else None
        if isinstance(v, tuple):
            v = cp[v[1]]
        return v if isinstance(v, str) else None

    this = utf(struct.unpack(">H", data[pos + 2:pos + 4])[0])
    pos += 6
    ifaces = struct.unpack(">H", data[pos:pos + 2])[0]
    pos += 2 + 2 * ifaces

    def element(p):
        t = chr(data[p])
        p += 1
        if t in "BCDFIJSZs":
            idx = struct.unpack(">H", data[p:p + 2])[0]
            v = cp[idx] if 0 < idx < len(cp) else None
            return v, p + 2
        if t == "e":
            return utf(struct.unpack(">H", data[p + 2:p + 4])[0]), p + 4
        if t == "c":
            return utf(struct.unpack(">H", data[p:p + 2])[0]), p + 2
        if t == "@":
            a, p = annotation(p)
            return a, p
        if t == "[":
            k = struct.unpack(">H", data[p:p + 2])[0]
            p += 2
            out = []
            for _ in range(k):
                v, p = element(p)
                out.append(v)
            return out, p
        raise ValueError(t)

    def annotation(p):
        typ = utf(struct.unpack(">H", data[p:p + 2])[0])
        k = struct.unpack(">H", data[p + 2:p + 4])[0]
        p += 4
        vals = {}
        for _ in range(k):
            name = utf(struct.unpack(">H", data[p:p + 2])[0])
            v, p = element(p + 2)
            vals[name] = v
        return (typ, vals), p

    def attributes(p):
        k = struct.unpack(">H", data[p:p + 2])[0]
        p += 2
        anns = []
        for _ in range(k):
            name = utf(struct.unpack(">H", data[p:p + 2])[0])
            ln = struct.unpack(">I", data[p + 2:p + 6])[0]
            body = p + 6
            if name in ("RuntimeVisibleAnnotations", "RuntimeInvisibleAnnotations"):
                m = struct.unpack(">H", data[body:body + 2])[0]
                q = body + 2
                for _ in range(m):
                    a, q = annotation(q)
                    anns.append(a)
            p = body + ln
        return anns, p

    members = []
    for _ in range(2):  # fields, then methods
        k = struct.unpack(">H", data[pos:pos + 2])[0]
        pos += 2
        for _ in range(k):
            name = utf(struct.unpack(">H", data[pos + 2:pos + 4])[0])
            anns, pos = attributes(pos + 6)
            members.append((name, anns))
    anns, _ = attributes(pos)
    members.insert(0, ("<class>", anns))
    return this, members


def ann_name(typ):
    if typ in ANN:
        return ANN[typ]
    if typ and typ.startswith(EXTRAS):
        return "MixinExtras:" + typ.rsplit("/", 1)[-1].rstrip(";")
    return None


# ---- one mod -----------------------------------------------------------------------------------------------

class Mod:
    def __init__(self, label):
        self.label = label
        self.shown = {}
        self.stats = {}

    def note(self, level, kind, text):
        self.stats[kind] = self.stats.get(kind, 0) + 1
        n = self.shown.get(kind, 0)
        self.shown[kind] = n + 1
        if n < LIMIT:
            say(level, f"{self.label}: {text}")
        elif n == LIMIT:
            print(f"     {self.label}: more '{kind}' lines hidden (--all shows them)")


def config_names(read, names):
    out = set()
    if "fabric.mod.json" in names:
        try:
            fmj = json.loads(read("fabric.mod.json"), strict=False)
            for m in fmj.get("mixins", []) or []:
                out.add(m if isinstance(m, str) else m.get("config"))
            env = fmj.get("environment", "*")
        except (ValueError, AttributeError):
            env = "*"
    else:
        env = "*"
    for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
        if toml in names:
            text = read(toml).decode("utf-8", "replace")
            out.update(re.findall(r'(?ms)^\s*\[\[mixins\]\][^\[]*?config\s*=\s*"([^"]+)"', text))
            if re.search(r"(?m)^\s*dist\s*=\s*\"?CLIENT", text):
                env = "client"
    if "META-INF/MANIFEST.MF" in names:  # Forge: MixinConfigs in the manifest
        m = re.search(r"(?m)^MixinConfigs: *(.+(?:\r?\n .+)*)", read("META-INF/MANIFEST.MF").decode("utf-8", "replace"))
        if m:
            out.update(c.strip() for c in re.sub(r"\r?\n ", "", m.group(1)).split(","))
    return {c for c in out if c}, env


def lenient(raw):
    """Mixin reads configs with a lenient Gson: comments and trailing commas pass. Strip them, keep strings."""
    text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    text = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", text, flags=re.S)
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", text), strict=False)


def check_config(mod, name, raw, has_class, env):
    checked.append(name)
    try:
        cfg = json.loads(raw, strict=False)
    except ValueError as e:
        try:
            cfg = lenient(raw)
            mod.note("WARN", "lenient", f"{name}: comments or trailing commas; Mixin accepts them, most tools don't")
        except ValueError:
            mod.note("ERR", "config", f"{name}: not valid JSON ({e})")
            return {}
    if not isinstance(cfg, dict):
        mod.note("ERR", "config", f"{name}: must be one JSON object")
        return {}
    if not cfg.get("required"):
        mod.note("INFO", "required", f"{name}: \"required\" isn't true, so a failed config is skipped with only a log line")
    if "compatibilityLevel" not in cfg:
        mod.note("WARN", "compat", f"{name}: no compatibilityLevel (set it to the Java the mod is compiled for)")
    if (cfg.get("injectors") or {}).get("defaultRequire") is None:
        mod.note("INFO", "defaultRequire", f"{name}: no injectors.defaultRequire; set it to 1 so an injector that "
                                           "finds no target fails loudly")
    pkg = (cfg.get("package") or "").replace(".", "/")
    lists = {}
    for side in ("mixins", "client", "server"):
        for cls in cfg.get(side, []) or []:
            path = f"{pkg}/{cls.replace('.', '/')}"
            lists[path] = side
            if has_class is not None and not has_class(path):
                mod.note("ERR" if cfg.get("required") else "WARN", "missing",
                         f"{name}: lists {cls}, but {path}.class isn't there")
    return {"lists": lists, "env": env, "name": name}


def check_annotations(mod, cls, members, side, env):
    pseudo = False
    targets = []
    for typ, vals in members[0][1]:
        n = ann_name(typ)
        if n == "Pseudo":
            pseudo = True
        if n == "Mixin":
            for v in (vals.get("value") or []) + (vals.get("targets") or []):
                if isinstance(v, str):
                    targets.append(v.strip("L;").replace(".", "/"))
    short = cls.rsplit("/", 1)[-1]
    if side == "mixins" and env != "client":
        client = [t for t in targets if t.startswith("net/minecraft/client/")]
        if client:
            mod.note("WARN", "side", f"{short} targets {client[0]} but sits in the common \"mixins\" list: on a "
                                     "dedicated server that target doesn't exist; move it to \"client\"")
    for member, anns in members[1:]:
        for typ, vals in anns:
            n = ann_name(typ)
            if n == "Overwrite":
                mod.note("WARN", "Overwrite", f"{short}.{member}: @Overwrite replaces the whole method; every other "
                                              "mod's mixin into it breaks. Inject or wrap instead")
            elif n == "Redirect":
                mod.note("WARN", "Redirect", f"{short}.{member}: @Redirect; only one mod can redirect a call. "
                                             "@WrapOperation (MixinExtras) chains with others")
            elif n == "ModifyArgs":
                mod.note("INFO", "ModifyArgs", f"{short}.{member}: @ModifyArgs is slow and fragile; @ModifyArg or "
                                               "@WrapOperation")
            if n and n not in ("Mixin", "Pseudo", "Accessor", "Invoker") and vals.get("require") == 0 and not pseudo:
                mod.note("INFO", "require0", f"{short}.{member}: require = 0 on a non-@Pseudo mixin: if Minecraft "
                                             "changes, this silently stops working")
            if n:
                mod.stats["@" + n] = mod.stats.get("@" + n, 0) + 1


def nested_with(z, names, config):
    """A jar-in-jar (META-INF/jarjar, META-INF/jars) that holds this config, opened, or None."""
    for n in names:
        if n.endswith(".jar") and (n.startswith("META-INF/jarjar/") or n.startswith("META-INF/jars/")):
            try:
                inner = zipfile.ZipFile(io.BytesIO(z.read(n)))
            except zipfile.BadZipFile:
                continue
            if config in inner.namelist():
                return inner
    return None


def check_jar(path):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        say("ERR", f"{path.name}: not a zip")
        return
    with z:
        check_zip(Mod(path.name), z)


def check_zip(mod, z, configs=None, env=None):
    names = set(z.namelist())
    if configs is None:
        configs, env = config_names(z.read, names)
    if not configs:
        return
    lists = {}
    for c in sorted(configs):
        if c not in names:
            inner = nested_with(z, names, c)
            if inner:
                check_zip(mod, inner, {c}, env)
            else:
                mod.note("ERR", "config", f"{c}: named in the mod's metadata but not in the jar")
            continue
        info = check_config(mod, c, z.read(c), lambda p: p + ".class" in names, env)
        lists.update(info.get("lists", {}))
    for path_, side in lists.items():
        if path_ + ".class" in names:
            cls, members = parse_class(z.read(path_ + ".class"))
            if cls:
                check_annotations(mod, cls, members, side, env)
    if isinstance(z.filename, str) and z.filename.endswith(".jar"):
        summary(mod)


SRC_ANN = re.compile(r"@(Overwrite|Redirect|ModifyArgs|WrapOperation|WrapWithCondition|ModifyExpressionValue|"
                     r"ModifyReturnValue|WrapMethod|Inject|ModifyVariable|ModifyArg|Accessor|Invoker)\b")
SRC_TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/|[()]', re.S)


def strip_comments(text):
    return SRC_TOKEN.sub(lambda m: " " if m.group().startswith("/") else m.group(), text)


def arguments(text, pos):
    """The annotation's "(...)" that starts at pos, with nested annotations and strings; "" if there is none."""
    start = re.compile(r"\s*\(").match(text, pos)
    if not start:
        return ""
    depth = 0
    for m in SRC_TOKEN.finditer(text, start.end() - 1):
        depth += (m.group() == "(") - (m.group() == ")")
        if not depth:
            return text[start.end():m.start()]
    return ""


def client_target(text):
    """The first net.minecraft.client class a source file's @Mixin names, directly or through an import, or None."""
    imports = {name.rsplit(".", 1)[-1]: name for name in re.findall(r"(?m)^\s*import\s+([\w.]+)\s*;", text)}
    for m in re.finditer(r"@Mixin\b", text):
        args = arguments(text, m.end())
        names = re.findall(r"([\w.]+)\.class\b", args)
        names += [s.replace("/", ".").removeprefix("L") for s in re.findall(r'"([^"]+)"', args)]
        for name in names:
            first = name.split(".")[0]
            full = imports.get(first, first) + name[len(first):]
            if full.startswith("net.minecraft.client."):
                return full
    return None


def own_files(folder, pattern):
    """Matching files, without build output. Folders above the project may have any name."""
    return [p for p in folder.rglob(pattern) if not {"build", "bin"} & set(p.relative_to(folder).parts)]


def check_source(folder):
    mod = Mod(folder.name)
    files = own_files(folder, "*.mixins.json")
    if not files:
        return
    lists = {}
    env = "*"
    fmj = own_files(folder, "fabric.mod.json")
    if fmj and json.loads(fmj[0].read_text(encoding="utf-8"), strict=False).get("environment") == "client":
        env = "client"
    by_tail = {}
    for p in own_files(folder, "*.java"):
        by_tail.setdefault(("/" + p.relative_to(folder).as_posix()).split("/java/", 1)[-1][:-5].lstrip("/"), p)
    for f in files:
        info = check_config(mod, f.name, f.read_bytes(), lambda p: p in by_tail, env)
        lists.update(info.get("lists", {}))
    for path_, side in lists.items():
        p = by_tail.get(path_)
        if not p:
            continue
        text = strip_comments(p.read_text(encoding="utf-8", errors="replace"))
        short = path_.rsplit("/", 1)[-1]
        pseudo = "@Pseudo" in text
        client = client_target(text) if side == "mixins" and env != "client" else None
        if client:
            mod.note("WARN", "side", f"{short} targets a client class ({client}) but sits in the common \"mixins\" list")
        for m in SRC_ANN.finditer(text):
            n, args = m.group(1), arguments(text, m.end())
            mod.stats["@" + n] = mod.stats.get("@" + n, 0) + 1
            if n == "Overwrite":
                mod.note("WARN", "Overwrite", f"{short}: @Overwrite replaces the whole method; inject or wrap instead")
            elif n == "Redirect":
                mod.note("WARN", "Redirect", f"{short}: @Redirect; @WrapOperation chains with other mods")
            elif n == "ModifyArgs":
                mod.note("INFO", "ModifyArgs", f"{short}: @ModifyArgs; @ModifyArg or @WrapOperation")
            if re.search(r"require\s*=\s*0\b", args) and not pseudo:
                mod.note("INFO", "require0", f"{short}: require = 0 on a non-@Pseudo mixin")
    summary(mod)


def summary(mod):
    used = {k: v for k, v in mod.stats.items() if k.startswith("@")}
    if used:
        print(f"     {mod.label}: " + ", ".join(f"{k} {v}" for k, v in sorted(used.items(), key=lambda x: -x[1])))


def main(argv):
    global LIMIT
    if "--all" in argv:
        LIMIT = 10 ** 9
        argv = [a for a in argv if a != "--all"]
    if not argv:
        print(__doc__)
        return 2
    for a in argv:
        p = pathlib.Path(a)
        if p.is_file() and p.suffix == ".jar":
            check_jar(p)
        elif p.is_dir() and any(p.glob("*.jar")):
            for j in sorted(p.glob("*.jar")):
                check_jar(j)
        elif p.is_dir():
            check_source(p)
        else:
            say("ERR", f"{a}: not a jar or folder")
    if not checked and not counts["ERR"]:
        say("INFO", "no mixin config found, so nothing was checked")
    print(f"{counts['ERR']} error(s), {counts['WARN']} warning(s)")
    return 1 if counts["ERR"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
