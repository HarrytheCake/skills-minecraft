"""Check how a mod uses other mods: declared or not, and whether optional ones are kept out of always-loaded classes.

    python scripts/compat_check.py <mod.jar> [...] --mods <mods folder>
    --mods      the folder whose jars tell which package belongs to which mod (a test instance with the
                integrations installed); every jar in it is also checked when no <mod.jar> is given
    --all       every line (default: at most 5 per kind per mod)

What it reports per jar:
  WARN  classes of another mod referenced while the mod doesn't declare that mod at all (Fabric depends,
        recommends, suggests; NeoForge/Forge [[dependencies]]): a missing mod gives NoClassDefFoundError, and
        launchers can't tell the user what to install
  WARN  an optional mod's classes referenced from an always-loaded class (a main/client entrypoint, the @Mod
        class, a non-@Pseudo mixin): the JVM may resolve them when that class loads, which crashes without the
        other mod. Move those calls into a class that is only touched after an is-loaded check
  INFO  integration entrypoints (modmenu, emi, rei_*, jei_mod_plugin, ...) and the optional mods each class uses
Fabric API, the loaders, Minecraft and common libraries aren't counted. Standard library only.
"""
import io
import json
import pathlib
import re
import struct
import sys
import zipfile

SKIP = ("net/minecraft/", "com/mojang/", "java/", "javax/", "jdk/", "sun/", "kotlin/", "kotlinx/", "org/slf4j/",
        "org/apache/", "com/google/", "it/unimi/", "io/netty/", "org/joml/", "org/lwjgl/", "org/jetbrains/",
        "org/intellij/", "net/fabricmc/", "org/quiltmc/", "net/neoforged/", "net/minecraftforge/", "cpw/mods/",
        "org/spongepowered/", "com/llamalad7/", "org/objectweb/", "com/electronwill/", "org/yaml/", "com/sun/")
INTEGRATION = {"modmenu", "emi", "rei_client", "rei_server", "rei_common", "jei_mod_plugin", "jade",
               "wthit", "waila", "rei", "rei_plugins", "rei_containers", "cardinal-components", "sodium:config_api_user"}
LIMIT = 5
counts = {"WARN": 0, "INFO": 0}


def class_refs(data):
    """Class names (internal form) named in a class file's constant pool, incl. descriptors."""
    if data[:4] != b"\xca\xfe\xba\xbe":
        return set()
    n = struct.unpack(">H", data[8:10])[0]
    pos, i, utf, classes = 10, 1, {}, []
    while i < n:
        tag = data[pos]
        if tag == 1:
            ln = struct.unpack(">H", data[pos + 1:pos + 3])[0]
            utf[i] = data[pos + 3:pos + 3 + ln].decode("utf-8", "replace")
            pos += 3 + ln
        elif tag == 7:
            classes.append(struct.unpack(">H", data[pos + 1:pos + 3])[0])
            pos += 3
        elif tag in (8, 16, 19, 20):
            pos += 3
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            pos += 5
        elif tag in (5, 6):
            pos += 9
            i += 1
        elif tag == 15:
            pos += 4
        else:
            return set()
        i += 1
    out = {utf.get(c, "") for c in classes}
    for s in utf.values():  # descriptors and signatures: Lpkg/Name;
        out.update(re.findall(r"L([a-zA-Z_$][\w$]*(?:/[\w$]+)+);", s))
    return {c.lstrip("[").removeprefix("L").removesuffix(";") for c in out if c}


def meta(z):
    """(mod ids, {dep id: kind}, {entrypoint name: [classes]}, @Mod classes) for a jar."""
    names = set(z.namelist())
    ids, deps, entry = set(), {}, {}
    if "fabric.mod.json" in names:
        try:
            fmj = json.loads(z.read("fabric.mod.json").decode("utf-8", "replace"), strict=False)
        except ValueError:
            fmj = {}
        ids.add(fmj.get("id"))
        for p in fmj.get("provides", []) or []:
            ids.add(p if isinstance(p, str) else p.get("id"))
        for kind in ("depends", "recommends", "suggests", "breaks", "conflicts"):
            for d in (fmj.get(kind) or {}):
                deps[d] = "required" if kind == "depends" else kind
        for k, v in (fmj.get("entrypoints") or {}).items():
            entry[k] = [(e if isinstance(e, str) else e.get("value", "")).split("::")[0].replace(".", "/") for e in v]
    for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
        if toml in names:
            text = z.read(toml).decode("utf-8", "replace")
            # Dependencies have their own modId fields but are not provided by this jar.
            for block in re.split(r'(?m)^[ \t]*\[\[\s*mods\s*\]\]', text)[1:]:
                mod = re.search(r'''(?m)^[ \t]*modId\s*=\s*["']([\w-]+)["']''',
                                re.split(r'(?m)^[ \t]*\[', block, 1)[0])
                if mod:
                    ids.add(mod[1])
            for block in re.split(r'(?m)^[ \t]*\[\[\s*dependencies\.', text)[1:]:
                block = re.split(r'(?m)^[ \t]*\[', block, 1)[0]
                m = re.search(r'''(?m)^[ \t]*modId\s*=\s*["']([\w-]+)["']''', block)
                if not m:
                    continue
                t = re.search(r'type\s*=\s*"(\w+)"', block)
                mand = re.search(r"mandatory\s*=\s*(true|false)", block)
                kind = t.group(1).lower() if t else ("required" if mand and mand.group(1) == "true" else "optional")
                deps[m.group(1)] = kind
    for n in names:  # jar-in-jar: the bundled mods are provided by this one
        if n.endswith(".jar") and n.startswith(("META-INF/jars/", "META-INF/jarjar/")):
            try:
                with zipfile.ZipFile(io.BytesIO(z.read(n))) as inner:
                    ids.update(meta(inner)[0])
            except zipfile.BadZipFile:
                pass
    return {i for i in ids if i}, deps, entry


def primary(z):
    """The jar's own mod ID (not the ones it provides or bundles)."""
    names = set(z.namelist())
    if "fabric.mod.json" in names:
        try:
            return json.loads(z.read("fabric.mod.json").decode("utf-8", "replace"), strict=False).get("id")
        except ValueError:
            return None
    for toml in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
        if toml in names:
            m = re.search(r'(?m)^\s*modId\s*=\s*"([^"]+)"', z.read(toml).decode("utf-8", "replace"))
            return m.group(1) if m else None
    return None


def owner_map(folder):
    """{package path: (mod id, jar name)} from every jar in a mods folder."""
    owners = {}
    for j in sorted(pathlib.Path(folder).glob("*.jar")):
        try:
            with zipfile.ZipFile(j) as z:
                ids, _, _ = meta(z)
                if not ids:
                    continue
                for n in z.namelist():
                    if n.endswith(".class") and "/" in n and not n.startswith(("META-INF/",) + SKIP):
                        owners.setdefault(n.rsplit("/", 1)[0], (frozenset(ids), primary(z)))
        except zipfile.BadZipFile:
            pass
    return owners


def owner_of(cls, owners):
    pkg = cls.rsplit("/", 1)[0]
    while pkg:
        if pkg in owners:
            return owners[pkg]
        pkg = pkg.rsplit("/", 1)[0] if "/" in pkg else ""
    return None


def say(level, label, kind, text, shown):
    counts[level] += 1
    n = shown.get(kind, 0)
    shown[kind] = n + 1
    if n < LIMIT:
        print(f"{level:4} {label}: {text}")
    elif n == LIMIT:
        print(f"     {label}: more '{kind}' lines hidden (--all shows them)")


def check(jar, owners):
    shown = {}
    with zipfile.ZipFile(jar) as z:
        ids, deps, entry = meta(z)
        if not ids:
            return
        names = [n for n in z.namelist() if n.endswith(".class")]
        own = {n.rsplit("/", 1)[0] for n in names if "/" in n}
        always = set()
        for k, v in entry.items():
            if k in ("main", "client", "server", "init", "client_init", "server_init", "preLaunch"):
                always.update(v)
        uses = {}  # other mod id -> {our class}
        for n in names:
            data = z.read(n)
            cls = n[:-6]
            refs = class_refs(data)
            if b"Lnet/neoforged/fml/common/Mod;" in data or b"Lnet/minecraftforge/fml/common/Mod;" in data:
                always.add(cls)
            for r in refs:
                if r.startswith(SKIP) or r.rsplit("/", 1)[0] in own:
                    continue
                o = owner_of(r, owners)
                if o and not (o[0] & ids):
                    uses.setdefault((o[0], o[1]), set()).add(cls)
    label = jar.name
    via_entry = set()
    for k, v in entry.items():
        if k not in ("main", "client", "server", "init", "client_init", "server_init", "preLaunch"):
            via_entry.update(v)
    for k, v in sorted(entry.items()):
        if k in INTEGRATION or k.startswith(("rei", "emi", "jei", "jade", "modmenu")):
            say("INFO", label, "entry", f"integration entrypoint \"{k}\" -> {', '.join(c.rsplit('/', 1)[-1] for c in v)}",
                shown)
    for (mod_ids, main_id), classes in sorted(uses.items(), key=lambda x: str(x[0][1])):
        declared = [d for d in mod_ids if d in deps]
        mod = declared[0] if declared else (main_id or sorted(mod_ids)[0])
        kind = deps.get(mod)
        example = sorted(classes)[0].rsplit("/", 1)[-1]
        if kind is None:
            only_entry = all(c in via_entry or c.split("$")[0] in via_entry for c in classes)
            if only_entry:
                say("INFO", label, "undeclared-entry", f"uses {mod} only from its integration entrypoint "
                                                       f"({example}); fine, \"suggests\" would document it", shown)
            else:
                say("WARN", label, "undeclared", f"uses {mod} ({len(classes)} class(es), e.g. {example}) but doesn't "
                                                 "declare it; add it as optional or required", shown)
        if kind != "required":
            hot = sorted(c for c in classes if c in always)
            for c in hot:
                say("WARN", label, "hot", f"{c.rsplit('/', 1)[-1]} is always loaded and names {mod} classes; without "
                                          f"{mod} it can throw NoClassDefFoundError. Move the calls to a class used "
                                          "only after an is-loaded check", shown)
            if kind:
                say("INFO", label, "optional", f"{mod} ({kind}): used by {len(classes)} class(es), "
                                               f"{len(hot)} always loaded", shown)


def main(argv):
    global LIMIT
    mods, jars, it = None, [], iter(argv)
    for a in it:
        if a == "--mods":
            mods = next(it)
        elif a == "--all":
            LIMIT = 10 ** 9
        else:
            jars.append(pathlib.Path(a))
    if not mods:
        print(__doc__)
        return 2
    owners = owner_map(mods)
    if not jars:
        jars = sorted(pathlib.Path(mods).glob("*.jar"))
    for j in jars:
        try:
            check(j, owners)
        except zipfile.BadZipFile:
            print(f"WARN {j.name}: not a zip")
    print(f"{counts['WARN']} warning(s)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
