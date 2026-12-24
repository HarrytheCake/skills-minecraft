"""Check a resource pack, a datapack, or a mod jar's assets/ and data/ before testing it in game.

    python scripts/pack_check.py <pack folder | .zip | mod .jar> [--jar <vanilla client.jar>] [--lang en_us]

--jar points at the vanilla client jar of the target version (Prism: libraries/com/mojang/minecraft/<v>/minecraft-<v>-client.jar,
official Java launcher: versions/<v>/<v>.jar under the launcher root; use the base version, not a loader ID,
Loom: ~/.gradle/caches/fabric-loom/<v>/minecraft-client.jar). With it the check knows the target's pack
formats (version.json) and can resolve references into the minecraft namespace.

Checks (ERR = fails to load or shows missing textures, WARN = likely wrong, INFO = facts):
  pack.mcmeta      present (packs), valid, description, pack_format / supported_formats / min_format +
                   max_format; overlay folders exist; the declared formats cover the target's (with --jar)
  JSON             every .json and .mcmeta parses; duplicate keys (the later one wins silently)
  names            namespaces and paths use only a-z 0-9 _ - . / (no capitals or spaces)
  assets           model parents and textures, blockstate models, items/ definitions (1.21.4+),
                   sounds.json files, animation strips and nine-slice borders, lang keys missing vs --lang
  data             legacy plural folders vs singular (renamed in 1.21), function syntax and calls,
                   tag references, recipe results ("item" before 1.20.5, "id" after)
References into another namespace that is neither in the pack nor minecraft (with --jar) are listed as
WARN: another mod or pack has to provide them. Exit code 1 on any ERR. Standard library only.
"""
import json
import pathlib
import re
import struct
import sys
import zipfile

NAME = re.compile(r"^[a-z0-9_.-]+$")
PATH = re.compile(r"^[a-z0-9_./-]+$")
PLURAL = {"recipes": "recipe", "loot_tables": "loot_table", "advancements": "advancement", "structures": "structure",
          "functions": "function", "predicates": "predicate", "item_modifiers": "item_modifier",
          "tags/blocks": "tags/block", "tags/items": "tags/item", "tags/entity_types": "tags/entity_type",
          "tags/fluids": "tags/fluid", "tags/functions": "tags/function", "tags/game_events": "tags/game_event"}
SINGULAR_SINCE, PLURAL_UNTIL = 48, 26  # data formats seen: 1.20.4 = 26 (plural), 1.21.1 = 48 (singular)
out = {"ERR": [], "WARN": [], "INFO": []}


def say(level, msg):
    out[level].append(msg)


class Source:
    """A folder or a zip/jar, as {posix path: file}."""

    def __init__(self, path):
        self.path = pathlib.Path(path)
        if self.path.is_dir():
            self.zip = None
            self.names = sorted(p.relative_to(self.path).as_posix() for p in self.path.rglob("*") if p.is_file())
        else:
            self.zip = zipfile.ZipFile(self.path)
            self.names = sorted(n for n in self.zip.namelist() if not n.endswith("/"))
        self.set = set(self.names)

    def read(self, name):
        return self.zip.read(name) if self.zip else (self.path / name).read_bytes()


def lenient(text):
    """Drop // and /* */ comments and trailing commas outside strings (Minecraft's Gson accepts them)."""
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\":
                out.append(text[i + 1:i + 2])
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif text.startswith("//", i) or text.startswith("#", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        elif c == ",":
            j = i + 1
            while j < n and text[j] in " \t\r\n":
                j += 1
            if j < n and text[j] in "}]":
                i += 1
                continue
            out.append(c)
        else:
            out.append(c)
        i += 1
    return "".join(out)


def load_json(src, name):
    dupes = []

    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                dupes.append(k)
            seen[k] = v
        return seen
    try:
        text = src.read(name).decode("utf-8-sig")
    except UnicodeDecodeError as e:
        say("ERR", f"{name}: not UTF-8 ({e})")
        return None
    try:
        data = json.loads(text, object_pairs_hook=hook)
    except ValueError as e:
        try:
            data = json.loads(lenient(text), object_pairs_hook=hook)
        except ValueError:
            say("ERR", f"{name}: not valid JSON ({e})")
            return None
        say("WARN", f"{name}: comments or trailing commas: the game's lenient parser accepts them, strict "
                    "JSON tools (and some mod loaders' data readers) don't")
    if dupes:
        say("WARN", f"{name}: duplicate keys, the later value wins: {', '.join(sorted(set(dupes))[:5])}")
    return data


def fmt_num(v):
    if isinstance(v, list):
        return v[0] if v else None
    return v


def declared_range(pack):
    """(low, high) major formats a pack.mcmeta declares, or None."""
    lows, highs = [], []
    if "pack_format" in pack:
        lows.append(fmt_num(pack["pack_format"]))
        highs.append(fmt_num(pack["pack_format"]))
    sf = pack.get("supported_formats")
    if isinstance(sf, int):
        lows.append(sf), highs.append(sf)
    elif isinstance(sf, list) and len(sf) == 2:
        lows.append(sf[0]), highs.append(sf[1])
    elif isinstance(sf, dict):
        lows.append(sf.get("min_inclusive")), highs.append(sf.get("max_inclusive"))
    if "min_format" in pack:
        lows.append(fmt_num(pack["min_format"]))
    if "max_format" in pack:
        highs.append(fmt_num(pack["max_format"]))
    lows, highs = [x for x in lows if isinstance(x, int)], [x for x in highs if isinstance(x, int)]
    return (min(lows), max(highs)) if lows and highs else None


def vanilla_formats(jar):
    pv = json.loads(jar.read("version.json")).get("pack_version", {})
    if "resource_major" in pv:
        return pv["resource_major"], pv["data_major"], pv
    return pv.get("resource"), pv.get("data"), pv


def split_id(ref, default_ns="minecraft"):
    ns, _, path = ref.partition(":") if ":" in ref else (default_ns, ":", ref)
    return ns, path


def png_size(src, name):
    head = src.read(name)[:24]
    return struct.unpack(">II", head[16:24]) if head[:4] == b"\x89PNG" else None


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(2)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    target, jar_path, ref_lang = args[0], None, "en_us"
    it = iter(args[1:])
    for a in it:
        if a == "--jar":
            jar_path = next(it)
        elif a == "--lang":
            ref_lang = next(it)
    src = Source(target)
    jar = Source(jar_path) if jar_path else None
    is_mod = target.lower().endswith(".jar")
    has_assets = any(n.startswith("assets/") for n in src.names)
    has_data = any(n.startswith("data/") for n in src.names)
    say("INFO", f"{target}: {'mod jar' if is_mod else 'pack'} with {'assets/ ' if has_assets else ''}"
                f"{'data/' if has_data else ''}".rstrip())
    res_fmt = data_fmt = None
    if jar:
        res_fmt, data_fmt, raw = vanilla_formats(jar)
        say("INFO", f"target (from {pathlib.Path(jar_path).name} version.json): resource format {res_fmt}, "
                    f"data format {data_fmt}  {raw}")

    # pack.mcmeta
    pack_rng = None
    if "pack.mcmeta" in src.set:
        meta = load_json(src, "pack.mcmeta") or {}
        pack = meta.get("pack")
        if not isinstance(pack, dict):
            say("ERR", "pack.mcmeta: no \"pack\" object")
        else:
            if "description" not in pack:
                say("WARN", "pack.mcmeta: no description")
            pack_rng = declared_range(pack)
            if not pack_rng:
                say("ERR", "pack.mcmeta: no pack_format, supported_formats or min_format/max_format")
            else:
                say("INFO", f"pack.mcmeta declares formats {pack_rng[0]}..{pack_rng[1]}")
                for kind, f in (() if is_mod else (("resource", res_fmt if has_assets else None),
                                                    ("data", data_fmt if has_data else None))):
                    if f is not None and not pack_rng[0] <= f <= pack_rng[1]:
                        say("WARN", f"pack.mcmeta: {kind} format {f} of the target is outside {pack_rng[0]}..{pack_rng[1]}: "
                                    "the game marks the pack incompatible")
        for entry in (meta.get("overlays") or {}).get("entries", []):
            d = entry.get("directory", "")
            if not any(n.startswith(d + "/") for n in src.names):
                say("WARN", f"pack.mcmeta: overlay directory {d!r} has no files")
    elif not is_mod:
        say("ERR", "no pack.mcmeta at the top level (zip the pack's contents, not the folder around them)")

    # JSON + names
    docs = {}
    for n in src.names:
        if n.endswith((".json", ".mcmeta")) and n != "pack.mcmeta":
            docs[n] = load_json(src, n)
        parts = n.split("/")
        if parts[0] in ("assets", "data") and len(parts) >= 3:
            if not NAME.match(parts[1]):
                say("ERR", f"{n}: namespace {parts[1]!r} must be lowercase a-z 0-9 _ - .")
            elif not PATH.match("/".join(parts[2:])):
                say("ERR", f"{n}: path must be lowercase a-z 0-9 _ - . / (the game skips this file)")
    namespaces = {n.split("/")[1] for n in src.names if n.startswith(("assets/", "data/")) and n.count("/") >= 2}

    # textures the game makes at load time: atlas "paletted_permutations" (armour trims) and missingno
    generated = {"minecraft:missingno"}
    for s in (src, jar):
        for n in (s.names if s else []):
            if "/atlases/" in n and n.endswith(".json") and n.startswith("assets/"):
                atlas = docs.get(n) if s is src else load_json(s, n)
                for source in (atlas or {}).get("sources", []):
                    if source.get("type", "").split(":")[-1] == "paletted_permutations":
                        sep = source.get("separator", "_")
                        for tex in source.get("textures", []):
                            tns, tpath = split_id(tex)
                            for suffix in source.get("permutations", {}):
                                generated.add(f"{tns}:{tpath}{sep}{suffix}")

    def exists(kind_root, ns, path, ext):
        """True / False / None (can't tell: another namespace)."""
        name = f"{kind_root}/{ns}/{path}{ext}"
        if name in src.set or (ext == ".png" and f"{ns}:{path.removeprefix('textures/')}" in generated):
            return True
        if ns == "minecraft":
            return (name in jar.set) if jar else None
        return False if ns in namespaces else None

    unresolved = set()

    def ref(owner, kind_root, ref_id, folder, ext, what):
        ns, path = split_id(ref_id)
        found = exists(kind_root, ns, f"{folder}/{path}", ext)
        if found is False:
            say("ERR", f"{owner}: {what} {ref_id} not found ({kind_root}/{ns}/{folder}/{path}{ext})")
        elif found is None and ns != "minecraft":
            unresolved.add(f"{what} {ns}:{path}")

    # assets
    for n, d in docs.items():
        if d is None or not n.startswith("assets/"):
            continue
        parts = n.split("/")
        sub = parts[2] if len(parts) > 3 else ""
        if sub == "models" and isinstance(d, dict):
            parent = d.get("parent")
            if isinstance(parent, str) and not parent.startswith("builtin/"):
                ref(n, "assets", parent, "models", ".json", "parent model")
            for key, tex in (d.get("textures") or {}).items():
                if isinstance(tex, str) and not tex.startswith("#"):
                    ref(n, "assets", tex, "textures", ".png", "texture")
        elif sub == "blockstates" and isinstance(d, dict):
            models = []
            for v in (d.get("variants") or {}).values():
                models += v if isinstance(v, list) else [v]
            for part in d.get("multipart") or []:
                a = part.get("apply", [])
                models += a if isinstance(a, list) else [a]
            for m in models:
                if isinstance(m, dict) and isinstance(m.get("model"), str):
                    ref(n, "assets", m["model"], "models", ".json", "model")
        elif sub == "items" and isinstance(d, dict):
            stack = [d]
            while stack:
                x = stack.pop()
                if isinstance(x, dict):
                    if x.get("type") in ("minecraft:model", "model") and isinstance(x.get("model"), str):
                        ref(n, "assets", x["model"], "models", ".json", "model")
                    stack += x.values()
                elif isinstance(x, list):
                    stack += x
        elif n.endswith("/sounds.json") and isinstance(d, dict):
            ns = parts[1]
            for event, body in d.items():
                for s in (body or {}).get("sounds", []):
                    name, kind = (s, "file") if isinstance(s, str) else (s.get("name"), s.get("type", "file"))
                    if kind == "file" and isinstance(name, str):
                        ref(f"{n} [{event}]", "assets", name if ":" in name else f"{ns}:{name}", "sounds", ".ogg", "sound")
        elif n.endswith(".png.mcmeta") and isinstance(d, dict):
            png = n[:-len(".mcmeta")]
            if png not in src.set:
                say("WARN", f"{n}: no {png.split('/')[-1]} next to it (ignored by the game)")
                continue
            size = png_size(src, png)
            if size and "animation" in d and not (size[1] % size[0] == 0 and size[1] > size[0]) \
                    and not ("width" in d["animation"] or "height" in d["animation"]):
                say("ERR", f"{n}: animation, but {size[0]}x{size[1]} isn't a vertical strip of square frames")
            sc = (d.get("gui") or {}).get("scaling") or {}
            if sc.get("type") == "nine_slice":
                b = sc.get("border", 0)
                bs = [b] * 4 if isinstance(b, int) else [b.get(k, 0) for k in ("left", "right", "top", "bottom")]
                if bs[0] + bs[1] >= sc.get("width", 0) or bs[2] + bs[3] >= sc.get("height", 0):
                    say("ERR", f"{n}: nine_slice borders {bs} leave no middle in {sc.get('width')}x{sc.get('height')}")
    for ns in sorted(namespaces):
        base = docs.get(f"assets/{ns}/lang/{ref_lang}.json")
        if not isinstance(base, dict):
            continue
        for n in src.names:
            if n.startswith(f"assets/{ns}/lang/") and n.endswith(".json") and not n.endswith(f"/{ref_lang}.json"):
                other = docs.get(n) or {}
                missing = len(set(base) - set(other))
                if missing:
                    say("INFO", f"{n}: {missing} of {len(base)} {ref_lang} keys not translated (the game shows {ref_lang})")

    # data
    if has_data:
        target_fmt = data_fmt if data_fmt is not None else (pack_rng[1] if pack_rng else None)
        for ns in sorted(namespaces):
            for old, new in PLURAL.items():
                has_old = any(n.startswith(f"data/{ns}/{old}/") for n in src.names)
                has_new = any(n.startswith(f"data/{ns}/{new}/") for n in src.names)
                if has_old and target_fmt is not None and target_fmt >= SINGULAR_SINCE:
                    say("ERR", f"data/{ns}/{old}/: ignored on 1.21+ (data format {target_fmt}); rename to {new}/")
                elif has_new and target_fmt is not None and target_fmt <= PLURAL_UNTIL:
                    say("ERR", f"data/{ns}/{new}/: ignored before 1.21 (data format {target_fmt}); rename to {old}/")
                elif (has_old or has_new) and target_fmt is not None and PLURAL_UNTIL < target_fmt < SINGULAR_SINCE:
                    say("WARN", f"data/{ns}/{old if has_old else new}/: data format {target_fmt} is between 1.20.4 and "
                                "1.21.1, where the folder rename happened: check which name it needs")
                elif has_old and has_new:
                    say("WARN", f"data/{ns}/: both {old}/ and {new}/: only one of them loads on a given version")
        fn_files = {n for n in src.names if n.endswith(".mcfunction")}
        fn_ids = set()
        for n in fn_files:
            p = n.split("/")
            fn_ids.add(f"{p[1]}:{'/'.join(p[3:])[:-len('.mcfunction')]}")
        tag_ids = set()
        for n in src.names:
            p = n.split("/")
            if len(p) > 4 and p[2] == "tags" and p[3] in ("function", "functions") and n.endswith(".json"):
                tag_ids.add(f"{p[1]}:{'/'.join(p[4:])[:-5]}")
        for n in sorted(fn_files):
            for i, line in enumerate(src.read(n).decode("utf-8", "replace").splitlines(), 1):
                s = line.strip()
                if s.startswith("/"):
                    say("ERR", f"{n}:{i}: commands in functions start without '/'")
                if s.startswith("#"):
                    continue  # a comment
                # an ID that goes on with a macro's $(...) is only known in game
                for m in re.finditer(r"\bfunction (#?)([a-z0-9_.-]+:[a-z0-9_./-]+)(?![a-z0-9_./-]|\$\()", s):
                    ns = m.group(2).split(":")[0]
                    pool = tag_ids if m.group(1) else fn_ids
                    if ns in namespaces and m.group(2) not in pool:
                        say("ERR", f"{n}:{i}: calls {m.group(1)}{m.group(2)}, which this pack doesn't have")
        for n, d in docs.items():
            if d is None or not n.startswith("data/"):
                continue
            p = n.split("/")
            if len(p) > 3 and p[2] == "tags":
                vals = d.get("values") if isinstance(d, dict) else None
                if not isinstance(vals, list):
                    say("ERR", f"{n}: a tag needs a \"values\" list")
                    continue
                for v in vals:
                    vid = v if isinstance(v, str) else (v or {}).get("id", "")
                    if p[3] in ("function", "functions") and not vid.startswith("#"):
                        if vid.split(":")[0] in namespaces and vid not in fn_ids:
                            say("ERR", f"{n}: lists function {vid}, which this pack doesn't have")
            if len(p) > 3 and p[2] in ("recipe", "recipes") and isinstance(d, dict):
                result = d.get("result")
                if isinstance(result, dict) and target_fmt is not None:
                    if "item" in result and target_fmt >= SINGULAR_SINCE:
                        say("ERR", f"{n}: result uses \"item\"; 1.20.5+ recipes use \"id\"")
                    elif "id" in result and target_fmt <= PLURAL_UNTIL:
                        say("ERR", f"{n}: result uses \"id\"; before 1.20.5 recipes use \"item\"")
        if not jar and not pack_rng:
            say("INFO", "no target format known (give --jar): folder names and recipe formats weren't checked")
    for u in sorted(unresolved)[:30]:
        say("WARN", f"not in this pack, another mod/pack must provide it: {u}")
    if len(unresolved) > 30:
        say("WARN", f"... and {len(unresolved) - 30} more references to other namespaces")
    if not jar and (has_assets or has_data):
        say("INFO", "references into minecraft: weren't checked (give --jar)")

    for level in ("ERR", "WARN", "INFO"):
        for msg in out[level]:
            print(f"{level:4} {msg}")
    print(f"\n{len(out['ERR'])} error(s), {len(out['WARN'])} warning(s), {len(src.names)} files")
    sys.exit(1 if out["ERR"] else 0)


if __name__ == "__main__":
    main()
