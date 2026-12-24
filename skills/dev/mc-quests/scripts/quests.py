"""Edit an FTB Quests book through a JSON working copy, without overwriting edits made by hand or in game.

    python scripts/quests.py import <quests folder> <spec folder> [--force]  # files -> spec (+ snapshot in .base);
                                                                       # --force throws away unwritten spec edits
    python scripts/quests.py write  <spec folder> <quests folder>      # plan only: what would change, any conflicts
    python scripts/quests.py write  <spec folder> <quests folder> --apply [--allow-delete] [--layout layout.json]
    python scripts/quests.py check  <spec folder> [--report <mc-inspect out folder>]
    python scripts/quests.py layout-study <quests folder> ... [--out layout.json]

<quests folder> = config/ftbquests/quests. Standard library only (Python 3.9+); needs snbt.py next to it.

Spec folder (JSON mirrors of the SNBT files; edit these):
  book.json                {"data": data.snbt, "chapter_groups": chapter_groups.snbt}
  chapters/<name>.json     one chapter file, quests inside it as in the SNBT; "_file" = its path in the book
  lang/<locale>.json       FTB 2101 lang keys -> text ("quest.<ID>.title", "quest.<ID>.quest_desc", ...)
  .base/                   the same files as imported: the common ancestor of the three-way merge. Never edit.
Numbers are plain JSON numbers; the writer keeps each value's SNBT type (1.0d, 4L, 0.5f) and layout from the file.

Write = three-way merge per field. base = .base, ours = the spec, theirs = the files now. A field (one key of the
book data, a chapter, a quest, a task, a reward, or one lang key) is written only when ours changed it and theirs
still equals base. Changed on both sides to different values = CONFLICT: nothing is written. Fields only theirs
changed (hand or in-game edits) are left as they are. Objects are matched by ID; new quests, tasks, rewards and
chapters may use a readable local ID ("oak_log"), which becomes a new 16-hex ID everywhere it is used (dependencies,
quest links, lang keys). Removing an object needs --allow-delete. Reordering lists is ignored. Files with no change
are not touched; touched files are backed up to <spec>/.backups/<time>/ first, then re-read and checked; after a
successful --apply the spec and .base are re-imported from the files.
"""
import copy
import json
import math
import pathlib
import re
import secrets
import shutil
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import snbt  # noqa: E402

HEX_ID = re.compile(r"^[0-9A-F]{16}$")
LANG_KEY = re.compile(r"^([a-z_]+)\.([^.]+)\.([a-z_]+)$")
META = "_file"
# SNBT types for values that are new (no old value to copy the type from): FTB's own choices
NEW_DOUBLE = {"x", "y", "size", "icon_scale", "grid_scale"}
NEW_FLOAT = {"entity_vis_size", "entity_vis_offset_x", "entity_vis_offset_y", "entity_vis_rotation"}
NEW_LONG = {"value"}  # task count is long too (handled by context)


# ---------- SNBT <-> JSON ----------

def to_json(v):
    if isinstance(v, snbt.Num):
        return v.value
    if isinstance(v, dict):
        return {k: to_json(x) for k, x in v.items()}
    if isinstance(v, list):
        return [to_json(x) for x in v]
    return v


def to_snbt(j, old=None, key="", ctx=""):
    """JSON value -> SNBT value, copying type and layout from `old` (the value it replaces) where shapes match."""
    if isinstance(j, bool):
        return j
    if isinstance(j, (int, float)):
        if isinstance(old, snbt.Num):
            if old.value == j and type(old.value) is type(j):
                return old
            v = float(j) if old.suffix.lower() in ("f", "d") or isinstance(old.value, float) else int(j)
            return snbt.Num(v, old.suffix)
        if key in NEW_DOUBLE:
            return snbt.Num.d(j)
        if key in NEW_FLOAT:
            return snbt.Num.f(j)
        if key in NEW_LONG or (key == "count" and ctx == "task"):
            return snbt.Num.L(j)
        return snbt.Num(j, "d" if isinstance(j, float) else "")
    if isinstance(j, str):
        return snbt.Bare(j) if isinstance(old, snbt.Bare) else j
    if isinstance(j, dict):
        c = snbt.Compound()
        tmpl = old if isinstance(old, dict) else {}
        if isinstance(old, snbt.Compound):
            c.inline = old.inline
        elif key == "item" and ctx in ("task", "reward"):
            c.inline = True  # FTB writes { count: 1, id: "..." } on one line
        sub = "item" if key in ("item", "icon") else ctx  # an item's own count is a plain int
        for k in _merged_order(list(tmpl), list(j)):
            if k in j:
                c[k] = to_snbt(j[k], tmpl.get(k), k, sub)
        return c
    if isinstance(j, list):
        lst = snbt.List()
        if isinstance(old, snbt.List):
            lst.layout, lst.array, lst.pad = old.layout, old.array, old.pad
            if lst.layout == "wrap" and len(j) != 1:
                lst.layout = None
        sub = {"tasks": "task", "rewards": "reward"}.get(key, ctx)
        olds = list(old) if isinstance(old, list) else []
        for i, x in enumerate(j):
            lst.append(to_snbt(x, olds[i] if i < len(olds) else (olds[0] if olds else None), key, sub))
        return lst
    if j is None:
        return None
    raise TypeError(f"can't store {type(j).__name__}")


def _merged_order(old_keys, new_keys):
    """Old keys keep their places; new keys go where sorted order puts them (FTB sorts keys)."""
    out = list(old_keys)
    for k in new_keys:
        if k not in out:
            i = next((n for n, o in enumerate(out) if o > k), len(out))
            out.insert(i, k)
    return out


# ---------- reading a book ----------

def chapter_files(q):
    d = q / "chapters"
    return sorted(p for p in d.glob("*.snbt")) if d.is_dir() else []


def lang_layout(q):
    d = q / "lang"
    if not d.is_dir():
        return None
    return "folder" if any(p.is_dir() for p in d.iterdir()) else "file"


def read_book(q):
    """The book as JSON plus the parsed SNBT trees (for writing back) and where each lang key lives."""
    q = pathlib.Path(q)
    if not (q / "data.snbt").exists():
        sys.exit(f"{q} has no data.snbt: give the config/ftbquests/quests folder")
    trees, comments = {}, []

    def load(rel):
        t = snbt.load(q / rel)
        trees[rel] = t
        if getattr(t, "comments", 0):
            comments.append(rel)
        return t

    book = {"data": to_json(load("data.snbt"))}
    if (q / "chapter_groups.snbt").exists():
        book["chapter_groups"] = to_json(load("chapter_groups.snbt"))
    chapters = {}
    for f in chapter_files(q):
        rel = f.relative_to(q).as_posix()
        j = to_json(load(rel))
        j[META] = rel
        chapters[rel] = j
    lang, lang_files = {}, {}
    layout = lang_layout(q)
    if layout:
        for loc_entry in sorted((q / "lang").iterdir()):
            files = [loc_entry] if loc_entry.suffix == ".snbt" else sorted(loc_entry.rglob("*.snbt")) if loc_entry.is_dir() else []
            loc = loc_entry.stem if loc_entry.suffix == ".snbt" else loc_entry.name
            for f in files:
                rel = f.relative_to(q).as_posix()
                for k, v in to_json(load(rel)).items():
                    lang.setdefault(loc, {})[k] = v
                    lang_files.setdefault(loc, {})[k] = rel
    return {"line": "2101" if layout else "2001", "lang_layout": layout, "book": book, "chapters": chapters,
            "lang": lang, "lang_files": lang_files, "trees": trees, "comments": comments}


# ---------- spec folder ----------

def chapter_json_name(rel):
    return pathlib.Path(rel).stem + ".json"


def save_spec(folder, b, base=True):
    folder = pathlib.Path(folder)
    targets = [folder] + ([folder / ".base"] if base else [])
    for t in targets:
        for sub in ("chapters", "lang"):
            if (t / sub).is_dir():
                shutil.rmtree(t / sub)
        (t / "chapters").mkdir(parents=True, exist_ok=True)
        (t / "lang").mkdir(parents=True, exist_ok=True)
        _dump(t / "book.json", b["book"])
        for rel, ch in b["chapters"].items():
            _dump(t / "chapters" / chapter_json_name(rel), ch)
        for loc, keys in b["lang"].items():
            _dump(t / "lang" / f"{loc}.json", dict(sorted(keys.items())))
    meta = {"line": b["line"], "lang_layout": b["lang_layout"], "lang_files": b["lang_files"],
            "imported": time.strftime("%Y-%m-%d %H:%M:%S")}
    if base:
        _dump(folder / ".base" / "meta.json", meta)


def _dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def load_spec(folder):
    folder = pathlib.Path(folder)
    if not (folder / "book.json").exists():
        sys.exit(f"{folder} is not a spec folder (no book.json): run import first")
    chapters = {}
    for f in sorted((folder / "chapters").glob("*.json")):
        j = json.loads(f.read_text(encoding="utf-8"))
        j.setdefault(META, f"chapters/{j.get('filename', f.stem)}.snbt")
        chapters[j[META]] = j
    lang = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((folder / "lang").glob("*.json"))} \
        if (folder / "lang").is_dir() else {}
    return {"book": json.loads((folder / "book.json").read_text(encoding="utf-8")), "chapters": chapters, "lang": lang}


# ---------- objects and fields ----------

def objects(b):
    """Every object with an identity: (kind, id) -> (fields dict, parent key, chapter file).
    Fields exclude child object lists (quests, tasks, rewards), which are objects of their own."""
    out = {}
    for k in ("data", "chapter_groups"):
        if k in b["book"]:
            out[("book", k)] = (b["book"][k], None, None)
    for rel, ch in b["chapters"].items():
        cid = ch.get("id") or rel
        out[("chapter", cid)] = ({k: v for k, v in ch.items() if k not in ("quests", META)}, None, rel)
        for qu in ch.get("quests", []):
            qid = qu.get("id")
            out[("quest", qid)] = ({k: v for k, v in qu.items() if k not in ("tasks", "rewards")}, ("chapter", cid), rel)
            for kind, lst in (("task", qu.get("tasks", [])), ("reward", qu.get("rewards", []))):
                for o in lst:
                    out[(kind, o.get("id"))] = (o, ("quest", qid), rel)
    for loc, keys in b["lang"].items():
        out[("lang", loc)] = (keys, None, None)
    return out


def new_id(taken):
    while True:
        i = secrets.token_hex(8).upper()
        if i not in taken:
            taken.add(i)
            return i


def resolve_local_ids(ours, taken, existing):
    """Local IDs ("oak_log") of new objects -> fresh 16-hex IDs, in the object and in every reference to it.
    An ID the book already has is kept as written, hex or not (hand-written books use names too)."""
    names = {}
    for ch in ours["chapters"].values():
        for obj in [ch] + ch.get("quests", []) + [o for qu in ch.get("quests", []) for o in qu.get("tasks", []) + qu.get("rewards", [])]:
            if obj.get("id") in existing:
                continue
            if "id" not in obj or not HEX_ID.match(str(obj["id"])):
                local = obj.get("id")
                obj["id"] = new_id(taken)
                if local:
                    names[local] = obj["id"]
    if not names:
        return names
    for ch in ours["chapters"].values():
        for qu in ch.get("quests", []):
            if "dependencies" in qu:
                qu["dependencies"] = [names.get(d, d) for d in qu["dependencies"]]
        for link in ch.get("quest_links", []):
            if link.get("linked_quest") in names:
                link["linked_quest"] = names[link["linked_quest"]]
    for loc, keys in ours["lang"].items():
        for k in list(keys):
            m = LANG_KEY.match(k)
            if m and m.group(2) in names:
                keys[f"{m.group(1)}.{names[m.group(2)]}.{m.group(3)}"] = keys.pop(k)
    return names


# ---------- the merge ----------

class Plan:
    def __init__(self):
        self.changes = []    # (obj key, field, value or DELETE)
        self.added = []      # (kind, id, json, parent key, chapter file)
        self.deleted = []    # (kind, id)
        self.conflicts = []
        self.notes = []


DELETE = object()


def merge(base, ours, theirs, allow_delete):
    p = Plan()
    B, O, T = objects(base), objects(ours), objects(theirs)
    for key, (ofields, oparent, orel) in O.items():
        kind, oid = key
        if key not in B:
            if key in T:
                p.conflicts.append(f"{kind} {oid}: new in the spec, but the files already have this ID")
            elif kind == "lang":
                p.added.append((kind, oid, ofields, None, None))
            else:
                p.added.append((kind, oid, ofields, oparent, orel))
            continue
        bfields = B[key][0]
        if key not in T:
            if ofields != bfields:
                p.conflicts.append(f"{kind} {oid}: changed in the spec, but deleted in the files since the import")
            continue
        tfields = T[key][0]
        if kind == "quest" and oparent != B[key][1]:
            p.conflicts.append(f"quest {oid}: moved to another chapter in the spec; move quests in game instead")
        for f in sorted(set(bfields) | set(ofields)):
            b, o, t = bfields.get(f, DELETE), ofields.get(f, DELETE), tfields.get(f, DELETE)
            if o == b or o == t:
                continue
            if t != b:
                p.conflicts.append(f"{kind} {oid} field {f!r}: changed in the spec and in the files since the import "
                                   f"(base {_short(b)}, spec {_short(o)}, files {_short(t)})")
                continue
            p.changes.append((key, f, o))
    for key in B:
        if key not in O and key[0] not in ("book", "lang"):
            if key not in T:
                continue
            if not allow_delete:
                p.conflicts.append(f"{key[0]} {key[1]}: removed from the spec (pass --allow-delete to delete it)")
            elif T[key][0] != B[key][0]:
                p.conflicts.append(f"{key[0]} {key[1]}: removed from the spec but edited in the files since the import")
            else:
                p.deleted.append(key)
    for rel, och in ours["chapters"].items():
        bch = base["chapters"].get(rel)
        if bch and [q.get("id") for q in och.get("quests", []) if any(q.get("id") == x.get("id") for x in bch.get("quests", []))] \
                != [q.get("id") for q in bch.get("quests", []) if any(q.get("id") == x.get("id") for x in och.get("quests", []))]:
            p.notes.append(f"{rel}: quest order changed in the spec; order is not written (FTB shows quests by x/y)")
    return p


def _short(v):
    if v is DELETE:
        return "<absent>"
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= 60 else s[:57] + "..."


# ---------- layout for new quests ----------

def chapter_style(quests):
    """Spacing and growth direction of a chapter's existing quests (None when it has too few to tell)."""
    qs = [q for q in quests if "x" in q and "y" in q]
    if len(qs) < 5:
        return None, None
    pos = {q["id"]: (q["x"], q["y"]) for q in qs}
    nn = sorted(min(math.hypot(q["x"] - x, q["y"] - y) for i, (x, y) in pos.items() if i != q["id"]) for q in qs)
    dirs = {"right": 0, "down": 0}
    for q in qs:
        for d in q.get("dependencies", []):
            if d in pos:
                dx, dy = q["x"] - pos[d][0], q["y"] - pos[d][1]
                if abs(dx) >= abs(dy):
                    dirs["right"] += 1
                else:
                    dirs["down"] += 1
    spacing = max(0.5, round(nn[len(nn) // 2] * 2) / 2)
    return spacing, (max(dirs, key=dirs.get) if any(dirs.values()) else None)


def place_new(ours, base, layout):
    """New quests without x/y: next to their parents, in the chapter's own spacing and direction (else the
    layout-study file's, else 1.5 to the right), on the half-block grid, never on top of another quest."""
    base_q = {q.get("id") for ch in base["chapters"].values() for q in ch.get("quests", [])}
    placed = 0
    for ch in ours["chapters"].values():
        quests = ch.get("quests", [])
        own_spacing, own_dir = chapter_style(quests)
        spacing = own_spacing or (layout or {}).get("spacing", 1.5)
        direction = own_dir or (layout or {}).get("direction", "right")
        direction = direction if direction in ("right", "down") else "right"
        pos = {q["id"]: (q["x"], q["y"]) for q in quests if "x" in q and "y" in q}
        todo = [q for q in quests if q.get("id") not in base_q and ("x" not in q or "y" not in q)]
        for _ in range(len(todo) + 1):  # parents first: repeat until every quest whose parents are placed is placed
            for q in todo:
                if q["id"] in pos:
                    continue
                parents = [pos[d] for d in q.get("dependencies", []) if d in pos]
                if q.get("dependencies") and len(parents) < len([d for d in q["dependencies"] if any(x.get("id") == d for x in quests)]):
                    continue
                if parents:
                    px = max(x for x, _ in parents) if direction == "right" else sum(x for x, _ in parents) / len(parents)
                    py = sum(y for _, y in parents) / len(parents) if direction == "right" else max(y for _, y in parents)
                    x, y = (px + spacing, py) if direction == "right" else (px, py + spacing)
                else:
                    x = (min((x for x, _ in pos.values()), default=0) if direction == "down" else max((x for x, _ in pos.values()), default=-spacing) + spacing)
                    y = (max((y for _, y in pos.values()), default=-spacing) + spacing) if direction == "down" else 0.0
                x, y = round(x * 2) / 2, round(y * 2) / 2
                while any(math.hypot(x - a, y - b) < spacing * 0.9 for a, b in pos.values()):
                    if direction == "right":
                        y += spacing
                    else:
                        x += spacing
                q["x"], q["y"] = float(x), float(y)
                pos[q["id"]] = (x, y)
                placed += 1
    return placed


def layout_study(folders):
    nn, edges, sizes, shapes, grid = [], {"right": 0, "left": 0, "down": 0, "up": 0}, [], {}, [0, 0]
    lengths = []
    for folder in folders:
        b = read_book(folder)
        for ch in b["chapters"].values():
            qs = [q for q in ch.get("quests", []) if "x" in q and "y" in q]
            pos = {q["id"]: (q["x"], q["y"]) for q in qs}
            for q in qs:
                others = [math.hypot(q["x"] - x, q["y"] - y) for i, (x, y) in pos.items() if i != q["id"]]
                if others:
                    nn.append(min(others))
                sizes.append(q.get("size", 1.0))
                shapes[q.get("shape", "(chapter default)")] = shapes.get(q.get("shape", "(chapter default)"), 0) + 1
                for c in (q["x"], q["y"]):
                    grid[0 if abs(c * 2 - round(c * 2)) < 1e-6 else 1] += 1
                for d in q.get("dependencies", []):
                    if d in pos:
                        dx, dy = q["x"] - pos[d][0], q["y"] - pos[d][1]
                        lengths.append(math.hypot(dx, dy))
                        edges["right" if dx > abs(dy) else "left" if -dx > abs(dy) else "down" if dy > 0 else "up"] += 1
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    spacing = med(nn)
    return {"books": len(folders), "quests": len(sizes),
            "spacing": round(spacing * 2) / 2 if spacing else 1.5,
            "nearest_neighbour_median": spacing, "dependency_length_median": med(lengths),
            "direction": max(edges, key=edges.get) if any(edges.values()) else "right", "dependency_directions": edges,
            "on_half_grid": round(grid[0] / max(1, sum(grid)), 3), "size_median": med(sizes),
            "shapes": dict(sorted(shapes.items(), key=lambda kv: -kv[1]))}


# ---------- applying ----------

def find_obj(tree, kind, oid):
    """The SNBT compound for an object inside a chapter tree."""
    if kind == "chapter":
        return tree
    for qu in tree.get("quests", []):
        if kind == "quest" and qu.get("id") == oid:
            return qu
        for lst in ("tasks", "rewards"):
            for o in qu.get(lst, []):
                if kind == lst[:-1] and o.get("id") == oid:
                    return o
    return None


def apply(plan, theirs, ours, q, spec, layout_note):
    q = pathlib.Path(q)
    trees, touched = theirs["trees"], set()
    T = objects(theirs)
    ctx_of = {"task": "task", "reward": "reward"}

    def lang_file(loc, key):
        if theirs["lang_files"].get(loc, {}).get(key):
            return theirs["lang_files"][loc][key]
        if theirs["lang_layout"] == "folder":
            m = LANG_KEY.match(key)
            owner = m and next((r for (k, i), (_, _, r) in O.items() if i == m.group(2) and r), None)
            return f"lang/{loc}/chapters/{pathlib.Path(owner).name}" if owner else f"lang/{loc}/file.snbt"
        return f"lang/{loc}.snbt"

    O = objects(ours)
    for (kind, oid), field, val in plan.changes:
        if kind == "book":
            rel = "data.snbt" if oid == "data" else "chapter_groups.snbt"
            tree = trees[rel]
        elif kind == "lang":
            rel = lang_file(oid, field)
            tree = trees.setdefault(rel, snbt.Compound())
        else:
            rel = T[(kind, oid)][2]
            tree = find_obj(trees[rel], kind, oid)
        if val is DELETE:
            tree.pop(field, None)
        else:
            new = to_snbt(val, tree.get(field), field, ctx_of.get(kind, ""))
            if field not in tree:
                order = _merged_order(list(tree), [field])
                items = [(k, new if k == field else tree[k]) for k in order]
                tree.clear()
                tree.update(items)
            else:
                tree[field] = new
        touched.add(rel)
    for kind, oid, j, parent, rel in plan.added:
        if kind == "lang":
            for key, v in j.items():
                lrel = lang_file(oid, key)
                tree = trees.setdefault(lrel, snbt.Compound())
                tree[key] = to_snbt(v)
                touched.add(lrel)
            continue
        if kind == "chapter":
            ch = ours["chapters"][rel]
            trees[rel] = to_snbt({k: v for k, v in ch.items() if k != META and k != "quests"} | {"quests": []})
            touched.add(rel)
            continue
        if kind == "quest":
            ptree = find_obj(trees[rel], "chapter", None)
            qj = next(x for x in ours["chapters"][rel]["quests"] if x.get("id") == oid)
            ptree.setdefault("quests", snbt.List()).append(to_snbt({k: v for k, v in qj.items() if k not in ("tasks", "rewards")} | {
                k: [] for k in ("tasks", "rewards") if k in qj}, None, "", ""))
            touched.add(rel)
            continue
        if kind in ("task", "reward"):
            qtree = find_obj(trees[rel], "quest", parent[1])
            if qtree is None:  # parent quest is new and was added above
                qtree = next(x for x in trees[rel]["quests"] if x.get("id") == parent[1])
            lst = qtree.setdefault(kind + "s", snbt.List())
            lst.append(to_snbt(j, lst[0] if lst else None, kind + "s", kind))
            touched.add(rel)
    order = {"task": 0, "reward": 0, "quest": 1, "chapter": 2}  # children first: a deleted quest takes its tasks along
    for kind, oid in sorted(plan.deleted, key=lambda k: order.get(k[0], 3)):
        rel = T[(kind, oid)][2]
        if kind == "chapter":
            touched.add(("DELETE", rel))
            continue
        if kind == "quest":
            lst = trees[rel]["quests"]
        else:
            parent = find_obj(trees[rel], "quest", T[(kind, oid)][1][1])
            if parent is None:
                continue
            lst = parent.get(kind + "s", [])
        lst[:] = [x for x in lst if x.get("id") != oid]
        touched.add(rel)
    # sort new lang keys the way FTB saves them
    for rel in [r for r in touched if isinstance(r, str) and r.startswith("lang/")]:
        t = trees[rel]
        items = sorted(t.items())
        t.clear()
        t.update(items)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = pathlib.Path(spec) / ".backups" / stamp
    for rel in touched:
        path = q / (rel[1] if isinstance(rel, tuple) else rel)
        if path.exists():
            (backup / path.relative_to(q)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup / path.relative_to(q))
    for rel in touched:
        if isinstance(rel, tuple):
            (q / rel[1]).unlink()
            continue
        (q / rel).parent.mkdir(parents=True, exist_ok=True)
        snbt.dump(trees[rel], q / rel)
    return touched, backup


def verify(plan, q, ours):
    after = read_book(q)
    A = objects(after)
    bad = []
    for (kind, oid), field, val in plan.changes:
        got = A.get((kind, oid), ({},))[0].get(field, DELETE)
        if got != val:
            bad.append(f"{kind} {oid} {field}: wanted {_short(val)}, file has {_short(got)}")
    for kind, oid, j, _, _ in plan.added:
        if (kind, oid) not in A:
            bad.append(f"{kind} {oid}: not found after writing")
    return after, bad


# ---------- check ----------

def check(spec, report):
    s = load_spec(spec)
    errs, warns = [], []
    ids, deps, items = {}, [], set()
    for rel, ch in s["chapters"].items():
        seen_pos = []
        for qu in ch.get("quests", []):
            qid = qu.get("id")
            if qid in ids:
                errs.append(f"duplicate quest ID {qid} ({ids[qid]} and {rel})")
            ids[qid] = rel
            deps += [(qid, d) for d in qu.get("dependencies", [])]
            for o in qu.get("tasks", []) + qu.get("rewards", []):
                it = o.get("item")
                items.add(it if isinstance(it, str) else (it or {}).get("id"))
            ic = qu.get("icon")
            items.add(ic if isinstance(ic, str) else (ic or {}).get("id"))
            if "x" in qu and "y" in qu:
                for (ox, oy, osz, oid) in seen_pos:
                    if math.hypot(qu["x"] - ox, qu["y"] - oy) < (qu.get("size", 1) + osz) / 2 * 0.8:
                        warns.append(f"{rel}: quests {oid} and {qid} overlap")
                seen_pos.append((qu["x"], qu["y"], qu.get("size", 1), qid))
    for qid, d in deps:
        if d not in ids:
            errs.append(f"quest {qid} depends on {d}, which doesn't exist")
    graph = {}
    for qid, d in deps:
        graph.setdefault(qid, []).append(d)
    state = {}

    def dfs(n, path):
        state[n] = 1
        for m in graph.get(n, []):
            if state.get(m) == 1:
                errs.append("dependency cycle: " + " -> ".join(path[path.index(m):] + [m]) if m in path else f"cycle at {m}")
            elif not state.get(m):
                dfs(m, path + [m])
        state[n] = 2
    for n in list(graph):
        if not state.get(n):
            dfs(n, [n])
    if report:
        r = json.loads((pathlib.Path(report) / "pack-report.json").read_text(encoding="utf-8"))
        known = set(r["items"])
        for it in sorted(i for i in items if i and i not in known and not i.startswith("minecraft:air")):
            warns.append(f"item not in the pack report: {it}")
    fallback = s["book"]["data"].get("fallback_locale", "en_us")
    if s["lang"]:
        fb = s["lang"].get(fallback, {})
        for qid in ids:
            if f"quest.{qid}.title" not in fb and not any(q.get("title") for ch in s["chapters"].values()
                                                          for q in ch.get("quests", []) if q.get("id") == qid):
                pass  # untitled quests show their first task: allowed
        for loc, keys in s["lang"].items():
            if loc != fallback:
                for k in keys:
                    if k not in fb:
                        warns.append(f"lang {loc} has {k} but {fallback} doesn't")
    for label, items in (("ERROR", errs), ("WARN ", warns)):
        groups = {}
        for m in items:
            groups.setdefault(re.sub(r"[0-9A-F]{16}|: .*$", "", m)[:50], []).append(m)
        for g in groups.values():
            for m in g[:10]:
                print(label, m)
            if len(g) > 10:
                print(f"{label} ... and {len(g) - 10} more like the above")
    print(f"{len(ids)} quests checked: {len(errs)} errors, {len(warns)} warnings")
    sys.exit(1 if errs else 0)


# ---------- commands ----------

def guard_spec_folder(spec, q):
    spec, q = pathlib.Path(spec).resolve(), pathlib.Path(q).resolve()
    if spec == q or q in spec.parents or spec in q.parents or (spec / "data.snbt").exists():
        sys.exit(f"The spec folder must be outside the quests folder ({q}); FTB would load files inside it.")
    if spec.exists() and any(spec.iterdir()) and not (spec / ".base").is_dir():
        sys.exit(f"{spec} has files but isn't a spec folder: give an empty or new folder.")


def pending_edits(spec):
    spec = pathlib.Path(spec)
    if not (spec / ".base").is_dir():
        return False
    a, b = load_spec(spec), load_spec(spec / ".base")
    return objects(a) != objects(b)


def cmd_import(q, spec, force):
    guard_spec_folder(spec, q)
    b = read_book(q)
    spec = pathlib.Path(spec)
    if pending_edits(spec) and not force:
        sys.exit(f"{spec} has edits that were never written: write them first, or pass --force to throw them away.")
    save_spec(spec, b)
    n = sum(len(c.get("quests", [])) for c in b["chapters"].values())
    print(f"Imported FTB Quests {b['line']} book: {len(b['chapters'])} chapters, {n} quests, "
          f"{len(b['lang'])} lang locales ({b['lang_layout'] or 'text in quest files'}).")
    for c in b["comments"]:
        print(f"WARN {c} has // comments: if a write touches this file, the comments are lost")


def cmd_write(spec, q, apply_it, allow_delete, layout_file):
    guard_spec_folder(spec, q)
    spec = pathlib.Path(spec)
    base = load_spec(spec / ".base")
    ours = load_spec(spec)
    theirs = read_book(q)
    taken = {i for (_, i) in objects(theirs) if isinstance(i, str)} | {i for (_, i) in objects(ours) if isinstance(i, str)}
    existing = {i for (_, i) in objects(theirs)} | {i for (_, i) in objects(base)}
    names = resolve_local_ids(ours, taken, existing)
    layout = json.loads(pathlib.Path(layout_file).read_text(encoding="utf-8")) if layout_file else None
    placed = place_new(ours, base, layout)
    plan = merge(base, ours, theirs, allow_delete)
    print(f"Plan: {len(plan.changes)} field changes, {len(plan.added)} new objects, {len(plan.deleted)} deletions, "
          f"{len(plan.conflicts)} conflicts" + (f"; {len(names)} local IDs get new IDs" if names else "")
          + (f"; {placed} new quests placed automatically" if placed else ""))
    for (kind, oid), field, val in plan.changes:
        print(f"  change {kind} {oid} {field}: {_short(val)}")
    for kind, oid, _, _, rel in plan.added:
        print(f"  add    {kind} {oid}" + (f" in {rel}" if rel else ""))
    for kind, oid in plan.deleted:
        print(f"  delete {kind} {oid}")
    for n in plan.notes:
        print(f"  note   {n}")
    for c in plan.conflicts:
        print(f"CONFLICT {c}")
    hit = [c for c in theirs["comments"] if any(rel == c for _, _, _, _, rel in plan.added)
           or any(objects(theirs).get(k, (0, 0, None))[2] == c for k, _, _ in plan.changes)]
    for c in hit:
        print(f"WARN {c} has // comments, which this write would drop")
    if plan.conflicts:
        print("Nothing written: resolve each conflict in the spec (take the files' value, or re-import and redo the edit).")
        sys.exit(1)
    if not apply_it:
        print("Plan only. Close the game (or stop editing quests in it), then rerun with --apply to write.")
        return
    if not (plan.changes or plan.added or plan.deleted):
        print("Nothing to write.")
        return
    touched, backup = apply(plan, theirs, ours, q, spec, None)
    after, bad = verify(plan, q, ours)
    for b in bad:
        print("VERIFY FAILED", b)
    print(f"Wrote {len(touched)} files; backups in {backup.as_posix()}")
    if bad:
        print("The files differ from the plan: restore them from the backups and report the case.")
        sys.exit(1)
    save_spec(spec, after)
    print("Spec and .base re-imported from the files.")


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    opt = lambda name: argv[argv.index(name) + 1] if name in argv else None
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--out", "--report", "--layout"))]
    cmd = pos[0]
    if cmd == "import" and len(pos) == 3:
        return cmd_import(pos[1], pos[2], "--force" in argv)
    if cmd == "write" and len(pos) == 3:
        return cmd_write(pos[1], pos[2], "--apply" in argv, "--allow-delete" in argv, opt("--layout"))
    if cmd == "check" and len(pos) == 2:
        return check(pos[1], opt("--report"))
    if cmd == "layout-study" and len(pos) >= 2:
        res = layout_study(pos[1:])
        text = json.dumps(res, indent=1)
        if opt("--out"):
            pathlib.Path(opt("--out")).write_text(text + "\n", encoding="utf-8")
        print(text)
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
