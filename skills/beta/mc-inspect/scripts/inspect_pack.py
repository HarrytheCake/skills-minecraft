"""Inspect a Minecraft modpack instance: mods, item and fluid IDs with names, tags, recipes, existing FTB Quests.
Read-only: nothing in the pack is changed, nothing is sent anywhere. Standard library only (Python 3.9+).

    python scripts/inspect_pack.py <instance or game folder> [--out mc-inspect-out] [--lang en_us,zh_cn]
    python scripts/inspect_pack.py query <out folder> item <id> [--depth 2]   # what makes it, what uses it
    python scripts/inspect_pack.py query <out folder> search <text>           # items whose id or name has <text>
    python scripts/inspect_pack.py query <out folder> tag <#tag>              # the items in a tag (nested tags resolved)
    python scripts/inspect_pack.py check <out folder> <instance or game folder>  # FRESH, or STALE (inputs changed)

Writes <out>/pack-report.json (everything) and <out>/pack-report.md (summary, warnings). The folder argument is a
Prism/MultiMC instance (instance.cfg + minecraft/ or .minecraft/) or a game folder (with mods/).
Official Java: pass the selected game folder plus --official-version <root>/versions/<id>/<id>.json
for inspection and check. Never supply launcher profiles.

Sources, in order (later ones add to earlier ones; an item keeps every source that named it):
  vanilla   the client jar from the launcher's libraries/ or versions/ folder, when found
  jar       every enabled mod jar, and jars nested inside them: data/<ns>/recipe(s), data/<ns>/tags/item(s) and
            fluid(s), assets/<ns>/lang/<lang>.json, assets/<ns>/models/item and assets/<ns>/items (item IDs)
  folder    kubejs/data, kubejs/assets, datapacks/, global_packs/*, config/openloader/* (folders or zips)
  export    local/kubejs/export/ written in game by `/kubejs export`: registries, recipes and tags after every
            script and runtime generator ran. Only this source has runtime-made items and recipes (GregTech
            materials, KubeJS-added recipes, removed recipes). Its layout is read loosely (unchecked).
Recipe inputs and outputs are found by walking each recipe's JSON (keys result*/output* are outputs); recipe
types with their own shapes can be missed. Recipes with load conditions are kept and marked `conditional`.
"""
import hashlib
import io
import json
import pathlib
import re
import stat
import sys
import time
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from launcher import game_dir, selection, vanilla_jar, versions  # noqa: E402
import snbt  # noqa: E402  (same folder)

ID = re.compile(r"^#?[a-z0-9_.\-]+:[a-z0-9_./\-]+$")
LANG_KEY = re.compile(r"^(item|block|fluid)\.([a-z0-9_.\-]+)\.([a-z0-9_.\-/]+)$")
OUT_KEY = re.compile(r"^(result|results|output|outputs)(_.*)?$|_(result|output|outputs)$", re.I)
FORMAT_CODE = re.compile(r"[\u00a7&][0-9a-fk-or]", re.I)  # §7 / &6 colour and style codes in names
REPORT_VERSION = 2


# ---------- reading the pack ----------

def mod_meta(z):
    names = set(z.namelist())
    if "fabric.mod.json" in names or "quilt.mod.json" in names:
        try:
            d = json.loads(z.read("fabric.mod.json" if "fabric.mod.json" in names else "quilt.mod.json"), strict=False)
            if "quilt_loader" in d:
                d = d["quilt_loader"] | d["quilt_loader"].get("metadata", {})
            return [{"id": d.get("id"), "name": d.get("name"), "version": d.get("version")}]
        except (ValueError, TypeError):
            return []
    for f in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
        if f in names:
            text = z.read(f).decode("utf-8", "replace")
            mods = []
            for block in re.split(r"^\s*\[\[\s*mods\s*\]\]\s*$", text, flags=re.M)[1:]:
                block = re.split(r"^\s*\[", block, maxsplit=1, flags=re.M)[0]
                get = lambda k: (re.search(rf'^\s*{k}\s*=\s*"([^"]*)"', block, re.M) or [None, None])[1]
                mods.append({"id": get("modId"), "name": get("displayName"), "version": get("version")})
            if any(m["version"] and "${" in m["version"] for m in mods) and "META-INF/MANIFEST.MF" in names:
                mf = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
                v = re.search(r"^Implementation-Version:\s*(\S+)", mf, re.M)
                for m in mods:
                    if m["version"] and "${" in m["version"]:
                        m["version"] = v.group(1) if v else m["version"]
            return mods
    return []


class Pack:
    def __init__(self, langs):
        self.langs = langs
        self.items = {}    # id -> {"names": {lang: name}, "sources": [..]}
        self.fluids = {}
        self.tags = {"item": {}, "fluid": {}}  # tag -> set of entries (ids or #tags)
        self.recipes = {}  # recipe id -> record (later sources replace earlier ones with the same id)
        self.block_names = {}  # id -> {lang: name}: names for items that exist; a block alone is not an item
        self.notes = []

    def add_id(self, table, rid, source, name=None, lang=None):
        e = table.setdefault(rid, {"names": {}, "sources": []})
        if source not in e["sources"]:
            e["sources"].append(source)
        if name and lang and lang not in e["names"]:
            e["names"][lang] = FORMAT_CODE.sub("", name).strip()

    # one data/asset tree (jar, folder or zip), as (relative path, bytes-reader) pairs
    def read_tree(self, entries, source):
        for path, read in entries:
            parts = path.split("/")
            if len(parts) < 4 or not path.endswith(".json"):
                continue
            top, ns, kind = parts[0], parts[1], parts[2]
            try:
                if top == "assets" and kind == "lang" and len(parts) == 4 and parts[3][:-5] in self.langs:
                    self.read_lang(json.loads(read(), strict=False), parts[3][:-5], source)
                elif top == "assets" and kind in ("models", "items") and (kind == "items" or parts[3] == "item"):
                    leaf = parts[3:] if kind == "items" else parts[4:]
                    if len(leaf) == 1:  # only top-level files are item IDs (subfolders hold part models)
                        self.add_id(self.items, f"{ns}:{leaf[0][:-5]}", source)
                elif top == "data" and kind in ("recipe", "recipes"):
                    self.read_recipe(f"{ns}:{'/'.join(parts[3:])[:-5]}", json.loads(read(), strict=False), source)
                elif top == "data" and kind == "tags" and len(parts) >= 5 and parts[3] in ("item", "items", "fluid", "fluids"):
                    reg = "item" if parts[3].startswith("item") else "fluid"
                    self.read_tag(reg, f"{ns}:{'/'.join(parts[4:])[:-5]}", json.loads(read(), strict=False))
            except (ValueError, UnicodeDecodeError):
                continue  # broken or non-JSON file: the game skips it too

    def read_lang(self, d, lang, source):
        if not isinstance(d, dict):
            return
        for k, v in d.items():
            m = LANG_KEY.match(k)
            if not m or not isinstance(v, str):
                continue
            kind, ns, path = m.groups()
            if path.count("."):  # item.ns.path.desc, tooltips: not IDs
                continue
            if kind == "fluid":
                self.add_id(self.fluids, f"{ns}:{path}", source, v, lang)
            elif kind == "item":
                self.add_id(self.items, f"{ns}:{path}", source, v, lang)
            else:
                self.block_names.setdefault(f"{ns}:{path}", {}).setdefault(lang, FORMAT_CODE.sub("", v).strip())

    def finish(self):
        for rid, names in self.block_names.items():
            if rid in self.items:
                for lang, v in names.items():
                    self.items[rid]["names"].setdefault(lang, v)

    def read_tag(self, reg, tag, d):
        if not isinstance(d, dict):
            return
        cur = self.tags[reg].setdefault(tag, set())
        if d.get("replace"):
            cur.clear()
        for v in d.get("values", []):
            v = v.get("id") if isinstance(v, dict) else v
            if isinstance(v, str):
                cur.add(v)

    def read_recipe(self, rid, d, source):
        if not isinstance(d, dict) or "type" not in d:
            return
        ins, outs = [], []
        walk(d, False, ins, outs)
        rec = {"type": d.get("type"), "in": dedupe(ins), "out": dedupe(outs), "source": source}
        if any(k.endswith("conditions") or k == "fabric:load_conditions" for k in d):
            rec["conditional"] = True
        self.recipes[rid] = rec
        for o in rec["out"]:
            if not o["id"].startswith("#"):
                self.add_id(self.fluids if o.get("fluid") else self.items, o["id"], "recipe-output")


def walk(node, is_out, ins, outs, key=""):
    """Collect item/fluid/tag references; anything under a result*/output* key is an output."""
    if isinstance(node, dict):
        count = node.get("count", node.get("amount", node.get("Count")))
        ref = None
        if isinstance(node.get("item"), str):
            ref = {"id": node["item"]}
        elif isinstance(node.get("tag"), str):
            ref = {"id": "#" + node["tag"]}
        elif isinstance(node.get("fluid"), str):
            ref = {"id": node["fluid"], "fluid": True}
        elif isinstance(node.get("fluidTag"), str) or isinstance(node.get("fluid_tag"), str):
            ref = {"id": "#" + (node.get("fluidTag") or node.get("fluid_tag")), "fluid": True}
        elif isinstance(node.get("id"), str) and ID.match(node["id"]) and (is_out or "count" in node):
            ref = {"id": node["id"]}
        if ref and ID.match(ref["id"]):
            if isinstance(count, (int, float)):
                ref["count"] = count
            (outs if is_out else ins).append(ref)
            return
        for k, v in node.items():
            if k in ("type", "group", "category", "conditions", "neoforge:conditions", "forge:conditions"):
                continue
            walk(v, is_out or bool(OUT_KEY.search(k)), ins, outs, k)
    elif isinstance(node, list):
        for v in node:
            walk(v, is_out, ins, outs, key)
    elif isinstance(node, str) and ID.match(node) and key not in ("type", "id", "group"):
        (outs if is_out else ins).append({"id": node})


def dedupe(refs):
    seen, out = set(), []
    for r in refs:
        k = (r["id"], r.get("fluid", False))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def zip_entries(z, prefix=""):
    for n in z.namelist():
        if (n.startswith("data/") or n.startswith("assets/")) and n.endswith(".json"):
            yield n, (lambda n=n: z.read(n))


def directory(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False  # optional input
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError("redirected inspection input")
    return stat.S_ISDIR(info.st_mode)


def children(root):
    # Unlike glob/rglob, iterdir propagates permission and other listing failures.
    return root.iterdir() if directory(root) else ()


def input_files(root, pattern="*", recursive=False):
    for path in children(root):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            if recursive and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                yield from input_files(path, pattern, True)
        elif path.match(pattern) and stat.S_ISREG(path.stat().st_mode):
            yield path


def dir_entries(root):
    for f in input_files(root, "*.json", recursive=True):
        rel = f.relative_to(root).as_posix()
        if rel.startswith(("data/", "assets/")):
            yield rel, (lambda f=f: f.read_bytes())


def read_jar(pack, path, source, mods, depth=0):
    try:
        z = zipfile.ZipFile(path if isinstance(path, (str, pathlib.Path)) else io.BytesIO(path))
    except zipfile.BadZipFile:
        pack.notes.append(f"not a readable jar: {source}")
        return
    with z:
        for m in mod_meta(z):
            if m.get("id"):
                mods.append(dict(m, file=source, nested=depth > 0))
        pack.read_tree(zip_entries(z), source)
        if depth < 2:
            for n in z.namelist():
                if n.endswith(".jar") and (n.startswith("META-INF/jarjar/") or n.startswith("META-INF/jars/")):
                    read_jar(pack, z.read(n), f"{source}!{n.rsplit('/', 1)[-1]}", mods, depth + 1)


def folder_packs(gd):
    roots = [("kubejs", gd / "kubejs")]
    for name in ("datapacks", "config/openloader/data", "config/openloader/resources"):
        roots += [(f"{name}/{p.name}", p) for p in sorted(children(gd / name))]
    for group in sorted(children(gd / "global_packs")):
        roots += [(f"global_packs/{group.name}/{p.name}", p) for p in sorted(children(group))]
    return roots


def read_folder_packs(pack, gd):
    for label, p in folder_packs(gd):
        if directory(p):
            pack.read_tree(dir_entries(p), label)
        elif p.suffix == ".zip":
            try:
                with zipfile.ZipFile(p) as z:
                    pack.read_tree(zip_entries(z), label)
            except zipfile.BadZipFile:
                pack.notes.append(f"not a readable zip: {label}")


REGISTRY_CALL = re.compile(r"""\b(\w*StartupEvents)\.registry\(\s*['"]([a-z0-9_:]+)['"]""")
CREATE = re.compile(r"""\.create\(\s*['"]([a-z0-9_./:\-]+)['"]""")


def read_scripts(pack, gd):
    """Items and blocks a KubeJS startup script registers: StartupEvents.registry('item' | 'block', e => e.create('x'))
    gives kubejs:x (or the namespace written in the ID). Other registries (GregTech materials, machines) make IDs
    the script doesn't spell out: those need the export."""
    folder = gd / "kubejs" / "startup_scripts"
    n = 0
    for f in sorted(input_files(folder, "*.js", recursive=True)):
        text = f.read_text(encoding="utf-8", errors="replace")
        calls = list(REGISTRY_CALL.finditer(text))
        for i, m in enumerate(calls):
            if m.group(1) != "StartupEvents" or m.group(2).split(":")[-1] not in ("item", "block"):
                continue
            seg = text[m.end(): calls[i + 1].start() if i + 1 < len(calls) else len(text)]
            for c in CREATE.finditer(seg):
                rid = c.group(1) if ":" in c.group(1) else "kubejs:" + c.group(1)
                pack.add_id(pack.items, rid, "kubejs-script")
                n += 1
    return n


def read_export(pack, gd):
    ex = gd / "local" / "kubejs" / "export"
    files = list(input_files(ex, "*.json", recursive=True))
    if not files:
        return None
    n_items = n_rec = n_tags = 0
    for f in files:
        rel = f.relative_to(ex).as_posix()
        try:
            d = json.loads(f.read_text(encoding="utf-8"), strict=False)
        except ValueError:
            continue
        if rel.startswith("registries/"):
            reg = f.stem.split(".")[-1].split("/")[-1]
            ids = d if isinstance(d, list) else list(d) if isinstance(d, dict) else []
            table = pack.items if reg in ("item", "items") else pack.fluids if reg in ("fluid", "fluids") else None
            for rid in ids:
                if table is not None and isinstance(rid, str) and ID.match(rid):
                    pack.add_id(table, rid, "export")
                    n_items += 1
        elif "recipe" in rel.split("/")[0]:
            parts = rel[:-5].split("/")
            rid = f"{parts[1]}:{'/'.join(parts[2:])}" if len(parts) > 2 else rel[:-5]
            pack.read_recipe(rid, d, "export")
            n_rec += 1
        elif rel.startswith("tags/"):
            parts = rel[:-5].split("/")
            if len(parts) >= 4 and parts[1] in ("item", "items", "fluid", "fluids", "minecraft:item", "minecraft:fluid"):
                pack.read_tag("fluid" if "fluid" in parts[1] else "item", f"{parts[2]}:{'/'.join(parts[3:])}", d)
                n_tags += 1
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(max(f.stat().st_mtime for f in files)))
    return {"files": len(files), "items": n_items, "recipes": n_rec, "tags": n_tags, "written": when}


# ---------- existing quests ----------

def quest_refs(node, out):
    """Item IDs a quest file mentions (tasks, rewards, icons): 2001 writes strings, 2101 writes {id: ...}."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("item", "icon") and isinstance(v, str) and ID.match(v):
                out.add(v)
            elif k in ("item", "icon") and isinstance(v, dict) and isinstance(v.get("id"), str):
                out.add(v["id"])
            else:
                quest_refs(v, out)
    elif isinstance(node, list):
        for v in node:
            quest_refs(v, out)


def read_quests(gd, items, namespaces):
    q = gd / "config" / "ftbquests" / "quests"
    if not directory(q):
        return None
    res = {"line": "2101 (lang files)" if directory(q / "lang") else "2001 or older (text in quest files)",
           "chapters": 0, "quests": 0, "tasks": {}, "rewards": {}, "unreadable": [], "comments": [],
           "dangling_dependencies": [], "unknown_items": []}
    ids, deps, refs = set(), [], set()
    for f in sorted(input_files(q / "chapters", "*.snbt")):
        try:
            ch = snbt.load(f)
        except (snbt.SNBTError, UnicodeDecodeError) as e:
            res["unreadable"].append(f"{f.name}: {e}")
            continue
        if getattr(ch, "comments", 0):
            res["comments"].append(f.name)
        res["chapters"] += 1
        for quest in ch.get("quests", []):
            res["quests"] += 1
            ids.add(quest.get("id"))
            deps += [(f.name, d) for d in quest.get("dependencies", [])]
            for t in quest.get("tasks", []):
                res["tasks"][t.get("type", "?")] = res["tasks"].get(t.get("type", "?"), 0) + 1
            for r in quest.get("rewards", []):
                res["rewards"][r.get("type", "?")] = res["rewards"].get(r.get("type", "?"), 0) + 1
        for link in ch.get("quest_links", []):
            ids.add(link.get("id"))
        quest_refs(ch, refs)
    res["dangling_dependencies"] = sorted({f"{fn}: {d}" for fn, d in deps if d not in ids})
    unknown = sorted(r for r in refs if r not in items and not r.startswith("minecraft:air"))
    res["unknown_items"] = [r for r in unknown if r.split(":")[0] in namespaces]
    res["items_of_missing_mods"] = [r for r in unknown if r.split(":")[0] not in namespaces]
    return res


# ---------- report ----------

def modlist_hash(gd):
    h = hashlib.sha256()
    for f in sorted(input_files(gd / "mods"), key=lambda p: p.name):
        h.update(f"{f.name}:{f.stat().st_size}\n".encode())
    return h.hexdigest()[:16]


def report_inputs(gd):
    for path in input_files(gd / "mods"):
        if path.name.endswith(".jar"):
            yield path
    for _, root in folder_packs(gd):
        if directory(root):
            for relative, _ in dir_entries(root):
                yield root / relative
        elif root.suffix == ".zip":
            yield root
    yield from input_files(gd / "kubejs/startup_scripts", "*.js", recursive=True)
    yield from input_files(gd / "local/kubejs/export", "*.json", recursive=True)
    yield from input_files(gd / "config/ftbquests/quests/chapters", "*.snbt")


def inputs_hash(gd, vanilla):
    h = hashlib.sha256()

    def add(label, path):
        content = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                content.update(chunk)
        h.update(label.encode("utf-8") + b"\0" + content.digest())

    # These directories change the report even when they contain no files.
    for name in ("kubejs", "config/ftbquests/quests", "config/ftbquests/quests/lang"):
        h.update(bytes([directory(gd / name)]))
    if vanilla:
        add("vanilla", vanilla)
    for path in sorted(report_inputs(gd)):
        add(path.relative_to(gd).as_posix(), path)
    return h.hexdigest()


def inspect(target, out, langs, selected=None):
    gd, instance = game_dir(target, selected)
    t0 = time.time()
    v = versions(instance)
    pack, mods, sources = Pack(langs), [], []
    vj = vanilla_jar(instance, v["minecraft"])
    fingerprint = inputs_hash(gd, vj)
    if vj:
        with zipfile.ZipFile(vj) as z:
            pack.read_tree(zip_entries(z), "vanilla")
        sources.append("vanilla client jar")
    else:
        pack.notes.append("vanilla client jar not found (check launcher metadata and installed base version): "
                          "minecraft: items, recipes and tags are missing unless the export has them")
    jars = sorted(input_files(gd / "mods"), key=lambda p: p.name.lower())
    disabled = []
    for j in jars:
        if j.name.endswith(".jar"):
            read_jar(pack, j, j.name, mods)
        elif j.name.endswith(".jar.disabled"):
            disabled.append(j.name)
    sources.append(f"{sum(1 for j in jars if j.name.endswith('.jar'))} mod jars")
    read_folder_packs(pack, gd)
    if read_scripts(pack, gd):
        sources.append("KubeJS startup scripts (item/block registries)")
    export = read_export(pack, gd)
    if export:
        sources.append(f"KubeJS export ({export['files']} files, written {export['written']})")
    elif directory(gd / "kubejs"):
        pack.notes.append("KubeJS is installed but local/kubejs/export/ is empty: run `/kubejs export` in a world "
                          "(operator rights), then inspect again to get runtime items and recipes after scripts")
    pack.finish()
    namespaces = {i.split(":")[0] for i in pack.items} | {m["id"] for m in mods if m.get("id")} | {"kubejs", "minecraft"}
    quests = read_quests(gd, pack.items, namespaces)
    if quests and quests["unknown_items"] and not export:
        pack.notes.append(f"{len(quests['unknown_items'])} item IDs in the quests are unknown to the static sources; "
                          "runtime-made items (e.g. GregTech materials) only show up with the KubeJS export")
    report = {
        "report_version": REPORT_VERSION,
        "pack": {"folder": "selected instance", "game_folder": "game", **v, "modlist_hash": modlist_hash(gd),
                 "inputs_sha256": fingerprint, "created": time.strftime("%Y-%m-%d %H:%M"),
                 "sources": sources, "langs": langs},
        "mods": mods, "disabled_jars": disabled,
        "items": dict(sorted(pack.items.items())), "fluids": dict(sorted(pack.fluids.items())),
        "tags": {reg: {t: sorted(vs) for t, vs in sorted(ts.items())} for reg, ts in pack.tags.items()},
        "recipes": dict(sorted(pack.recipes.items())), "quests": quests, "export": export, "notes": pack.notes,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "pack-report.json").write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "pack-report.md").write_text(summary(report, time.time() - t0), encoding="utf-8")
    print((out / "pack-report.md").read_text(encoding="utf-8"))


def summary(r, secs):
    p = r["pack"]
    by_mod = {}
    for rid, e in r["items"].items():
        by_mod.setdefault(rid.split(":")[0], [0, 0])[0] += 1
    for rid, e in r["recipes"].items():
        for o in e["out"][:1]:
            by_mod.setdefault(o["id"].lstrip("#").split(":")[0], [0, 0])[1] += 1
    types = {}
    for e in r["recipes"].values():
        types[e["type"]] = types.get(e["type"], 0) + 1
    L = [f"# Pack report: {p['folder']}", "",
         f"Minecraft {p['minecraft'] or '?'}, {p['loader'] or '?'} {p['loader_version'] or ''}; "
         f"mod list hash `{p['modlist_hash']}`; made {p['created']} in {secs:.0f} s.",
         f"Sources: {'; '.join(p['sources'])}.", "",
         f"- Mods: {len(r['mods'])} ({sum(1 for m in r['mods'] if m['nested'])} nested), "
         f"{len(r['disabled_jars'])} disabled jars",
         f"- Items: {len(r['items'])}, fluids: {len(r['fluids'])}, item tags: {len(r['tags']['item'])}, "
         f"recipes: {len(r['recipes'])} ({sum(1 for e in r['recipes'].values() if e.get('conditional'))} conditional)", ""]
    L += ["## Namespaces (items, recipes making them)", "", "| namespace | items | recipes |", "|---|---|---|"]
    for ns, (ni, nr) in sorted(by_mod.items(), key=lambda kv: -kv[1][0] - kv[1][1])[:40]:
        L.append(f"| {ns} | {ni} | {nr} |")
    L += ["", "## Recipe types (top 25)", ""]
    L += [f"- `{t}`: {n}" for t, n in sorted(types.items(), key=lambda kv: -kv[1])[:25]]
    q = r["quests"]
    if q:
        L += ["", "## FTB Quests", "",
              f"- Format: {q['line']}; {q['chapters']} chapters, {q['quests']} quests",
              f"- Tasks: {', '.join(f'{k} {v}' for k, v in sorted(q['tasks'].items(), key=lambda kv: -kv[1]))}",
              f"- Rewards: {', '.join(f'{k} {v}' for k, v in sorted(q['rewards'].items(), key=lambda kv: -kv[1]))}"]
        if q["unreadable"]:
            L.append(f"- Unreadable files: {'; '.join(q['unreadable'])}")
        if q["comments"]:
            L.append(f"- Files with // comments (a rewrite drops them): {', '.join(q['comments'])}")
        if q["dangling_dependencies"]:
            L.append(f"- Dependencies on quests that don't exist: {len(q['dangling_dependencies'])} "
                     f"(first: {', '.join(q['dangling_dependencies'][:5])})")
        if q["items_of_missing_mods"]:
            miss = sorted({i.split(":")[0] for i in q["items_of_missing_mods"]})
            L.append(f"- **Items of mods not in the pack:** {len(q['items_of_missing_mods'])} IDs from "
                     f"{', '.join(miss)}: those tasks/rewards/icons can't work")
        if q["unknown_items"]:
            ns = {}
            for i in q["unknown_items"]:
                ns[i.split(":")[0]] = ns.get(i.split(":")[0], 0) + 1
            L.append(f"- Item IDs of installed mods not found in this report: {len(q['unknown_items'])} "
                     f"({', '.join(f'{k} {v}' for k, v in sorted(ns.items(), key=lambda kv: -kv[1]))}): runtime-made "
                     f"items, or typos; the KubeJS export tells which")
    if r["notes"]:
        L += ["", "## Notes", ""] + [f"- {n}" for n in r["notes"]]
    L += ["", "Query: `python scripts/inspect_pack.py query <this folder> item <id>` / `search <text>` / `tag <#tag>`.", ""]
    return "\n".join(L)


# ---------- queries ----------

def tag_members(r, tag, reg="item", seen=None):
    seen = seen if seen is not None else set()
    out = set()
    for v in r["tags"][reg].get(tag.lstrip("#"), []):
        if v.startswith("#"):
            if v not in seen:
                seen.add(v)
                out |= tag_members(r, v, reg, seen)
        else:
            out.add(v)
    return out


def load_report(folder):
    report = json.loads((pathlib.Path(folder) / "pack-report.json").read_text(encoding="utf-8"))
    sections = {"pack": dict, "mods": list, "disabled_jars": list, "items": dict, "fluids": dict,
                "tags": dict, "recipes": dict, "quests": (dict, type(None)), "export": (dict, type(None)),
                "notes": list}
    if (not isinstance(report, dict)
            or any(k not in report or not isinstance(report[k], kind) for k, kind in sections.items())
            or not all(isinstance(report["tags"].get(k), dict) for k in ("item", "fluid"))):
        raise ValueError("incomplete report")
    return report


def query(folder, kind, arg, depth):
    try:
        r = load_report(folder)
    except (ValueError, RecursionError):
        sys.exit("Regenerate this incomplete report before querying.")
    name = lambda i: next(iter(r["items"].get(i, r["fluids"].get(i, {})).get("names", {}).values()), "")
    if kind == "search":
        a = arg.lower()
        hits = [(i, name(i)) for i in r["items"] if a in i.lower() or a in name(i).lower()]
        print("\n".join(f"{i}  {n}" for i, n in hits[:200]) or "no match")
        print(f"({len(hits)} matches)")
    elif kind == "tag":
        print("\n".join(sorted(tag_members(r, arg))) or "empty or unknown tag")
    elif kind == "item":
        tags_of = {t for t in r["tags"]["item"] if arg in tag_members(r, t)}
        e = r["items"].get(arg) or r["fluids"].get(arg)
        print(f"{arg}  {name(arg)}  sources: {', '.join(e['sources']) if e else 'NOT IN REPORT'}")
        print(f"tags: {', '.join('#' + t for t in sorted(tags_of)) or '-'}")

        def makers(i, d, seen):
            for rid, rec in r["recipes"].items():
                if any(o["id"] == i for o in rec["out"]):
                    ins = ", ".join(f"{x['id']}{' x' + str(x['count']) if 'count' in x else ''}" for x in rec["in"])
                    print(f"{'  ' * d}<- {rid} [{rec['type']}]{' (conditional)' if rec.get('conditional') else ''}: {ins}")
                    if d < depth:
                        for x in rec["in"]:
                            if not x["id"].startswith("#") and x["id"] not in seen:
                                seen.add(x["id"])
                                makers(x["id"], d + 1, seen)
        print("made by:")
        makers(arg, 1, {arg})
        uses = [rid for rid, rec in r["recipes"].items()
                if any(x["id"] == arg or (x["id"].startswith("#") and x["id"][1:] in tags_of) for x in rec["in"])]
        print(f"used in {len(uses)} recipes: {', '.join(uses[:40])}{' …' if len(uses) > 40 else ''}")
    else:
        sys.exit(__doc__)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    if argv[0] == "check":
        if len(argv) < 3:
            sys.exit(__doc__)
        gd, instance = game_dir(argv[2], selection(argv))
        current = versions(instance)
        try:
            r = load_report(argv[1])
        except (ValueError, RecursionError):
            r = None
        saved = r.get("pack") if isinstance(r, dict) else None
        if not isinstance(saved, dict) or not saved.get("created"):
            reason = "regenerate this incomplete report"
        elif r.get("report_version") != REPORT_VERSION or not saved.get("inputs_sha256"):
            reason = "regenerate this older report"
        elif any(k not in saved or saved[k] != v for k, v in current.items()):
            reason = "game or loader changed"
        elif saved.get("modlist_hash") != modlist_hash(gd):
            reason = "mod list changed"
        elif saved["inputs_sha256"] != inputs_hash(gd, vanilla_jar(instance, current["minecraft"])):
            reason = "inspection inputs changed"
        else:
            print(f"FRESH: report made {saved['created']}")
            return
        print(f"STALE: {reason}")
        sys.exit(1)
    if argv[0] == "query":
        if len(argv) < 4:
            sys.exit(__doc__)
        depth = int(argv[argv.index("--depth") + 1]) if "--depth" in argv else 1
        return query(argv[1], argv[2], argv[3], depth)
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else pathlib.Path("mc-inspect-out")
    langs = argv[argv.index("--lang") + 1].split(",") if "--lang" in argv else ["en_us"]
    inspect(argv[0], out, langs, selection(argv))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, zipfile.BadZipFile) as exc:
        if sys.argv[1:2] == ["check"]:
            print("STALE: cannot read report or inspection inputs")
            sys.exit(1)
        raise SystemExit(f"Inspection failed ({type(exc).__name__}); check version chain, local files and arguments.") from None
