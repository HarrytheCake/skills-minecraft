"""Measure the multiblock structures a modpack defines in files: size, fill, block roles (casing, glass, frame,
coil, ports/hatches, controller), where the controller, ports and glass sit, symmetry, hollowness. Numbers for
describing how a mod's multiblocks look and are laid out; layer drawings to read. Read-only, standard library only.

    python scripts/inspect_multiblock.py <instance or game folder> [--mod <ns>[,<ns>]] [--out mc-inspect-out]

Writes <out>/multiblocks/summary.md (per mod: counts, typical sizes, placement habits; one line per structure),
<out>/multiblocks/<mod>.md (each structure's legend and layers, bottom layer first) and <out>/multiblocks/
multiblocks.json (everything).

Sources (only definitions written as data can be read; multiblocks built in a mod's Java code, such as GregTech
CEu's own machines, Mekanism's frames or Patchouli pages that name a `multiblock_id`, are counted as not readable):
  template  structure templates (.nbt) under data/<ns>/structures/ whose path contains "multiblock"
            (Immersive Engineering and its add-ons), in mod jars and kubejs/data
  patchouli Patchouli book pages with an inline "multiblock": {"pattern", "mapping"} (layers top to bottom)
  kubejs    KubeJS startup scripts with GregTech-style patterns: FactoryBlockPattern `.aisle('row', …)` chains with
            `.where('X', …)` / `.whereDict({X: …})`, or arrays of 'row|row|…' aisle strings. Each aisle is one slice,
            the last one in front (where the controller faces, as in GregTech's own patterns), its rows bottom to
            top (unchecked for pack-made pattern helpers). Listed as mod `kubejs/<registry
            namespace>` (e.g. kubejs/gtceu): the pack's own machines, not the named mod's. Commented-out code is
            skipped; files under a folder named deprecated are kept but marked.
Roles come from words in the block IDs and predicates (casing, glass, frame, coil, hatch/bus/port/valve/ability,
controller; a Patchouli page's `0` block is `centre`), so a mod with its own names can show `other`: read its legend.
"""
import json
import pathlib
import re
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nbt  # noqa: E402  (same folder)
from inspect_pack import game_dir  # noqa: E402

ROLE_WORDS = [  # first match wins for the primary role; every match is kept
    ("controller", r"controller"),
    ("port", r"abilit|hatch|bus\b|_bus|port|valve|input|output|_io\b|access|interface|dynamo|muffler|maintenance|energy_?in"),
    ("glass", r"glass|window"),
    ("coil", r"coil|heating"),
    ("frame", r"frame"),
    ("casing", r"casing|plating|hull|wall|block|brick|scaffold|sheetmetal|plate"),
]
EMPTY = {"air", "any"}
BLOCK_ID = re.compile(r"\b([a-z0-9_.\-]+:[a-z0-9_./\-]+)")


def roles_of(text):
    t = text.lower()
    if re.fullmatch(r"\s*(p(redicates)?\.)?air\(\)\s*|\s*minecraft:(cave_)?air\s*|\s*minecraft:structure_void\s*", t):
        return ["air"]
    if re.fullmatch(r"\s*(p(redicates)?\.)?any\(\)\s*", t):
        return ["any"]
    t = re.sub(r"\b(predicates\.|p\.)?blocks?\(|block\.getblock\(|blockstate", "(", t)  # wrappers, not roles
    found = [r for r, w in ROLE_WORDS if re.search(w, t)]
    return found or ["other"]


# ---------- the shared structure model ----------

class Structure:
    def __init__(self, mod, name, kind, source):
        self.mod, self.name, self.kind, self.source = mod, name, kind, source
        self.cells = {}   # (x, y, z) -> symbol; y up, z front (0) to back
        self.legend = {}  # symbol -> {"text": str, "roles": [..]}
        self.notes = []

    def measure(self):
        if not self.cells:
            return None
        xs, ys, zs = zip(*self.cells)
        X, Y, Z = max(xs) + 1, max(ys) + 1, max(zs) + 1
        role = lambda s: self.legend.get(s, {"roles": ["other"]})["roles"]
        solid = {p: s for p, s in self.cells.items() if role(s)[0] not in EMPTY}
        if not solid:
            return None
        counts = {}
        for s in solid.values():
            r = role(s)
            key = "casing+port" if "casing" in r and "port" in r and r[0] != "controller" else r[0]
            counts[key] = counts.get(key, 0) + 1
        face = lambda p: [f for f, ok in (("bottom", p[1] == 0), ("top", p[1] == Y - 1), ("front", p[2] == 0),
                                         ("back", p[2] == Z - 1), ("left", p[0] == 0), ("right", p[0] == X - 1)) if ok]
        outer = lambda p: bool(face(p))
        ctrl = [p for p, s in solid.items() if role(s)[0] in ("controller", "centre")]
        c = None
        if ctrl:
            p = ctrl[0]
            c = {"role": role(self.cells[p])[0], "faces": face(p) or ["inside"], "layer": f"{p[1] + 1}/{Y}",
                 "centred": (X % 2 == 1 and p[0] == X // 2) or (Z % 2 == 1 and p[2] == Z // 2 and p[0] in (0, X - 1))}
        part = lambda r: [p for p, s in solid.items() if r in role(s)]
        on_outer = lambda ps: round(sum(1 for p in ps if outer(p)) / len(ps), 2) if ps else None
        glass_faces = {}
        for p in part("glass"):
            for f in face(p) or ["inside"]:
                glass_faces[f] = glass_faces.get(f, 0) + 1
        inner = [(x, y, z) for x in range(1, X - 1) for y in range(1, Y - 1) for z in range(1, Z - 1)]
        anchor = lambda s: role(s)[0] in ("controller", "centre")
        sym = lambda m: all(self.cells.get(m(p), " ") == s or anchor(s) or anchor(self.cells.get(m(p), " "))
                            for p, s in self.cells.items())
        layers = [sum(1 for p in solid if p[1] == y) for y in range(Y)]
        blocks = {}
        for s in solid.values():
            for b in BLOCK_ID.findall(self.legend.get(s, {}).get("text", "")) or [self.legend.get(s, {}).get("text", s)]:
                blocks[b] = blocks.get(b, 0) + 1
        return {
            "size": [X, Y, Z], "volume": X * Y * Z, "blocks": len(solid), "fill": round(len(solid) / (X * Y * Z), 2),
            "roles": counts, "distinct_parts": len(set(solid.values())),
            "controller": c, "ports_on_outside": on_outer(part("port")), "glass_faces": glass_faces,
            "hollow": round(sum(1 for p in inner if p not in solid) / len(inner), 2) if inner else None,
            "mirror_left_right": sym(lambda p: (X - 1 - p[0], p[1], p[2])),
            "mirror_front_back": sym(lambda p: (p[0], p[1], Z - 1 - p[2])),
            "layer_blocks": layers,
            "top_blocks": dict(sorted(blocks.items(), key=lambda kv: -kv[1])[:6]),
        }

    def drawing(self):
        if not self.cells:
            return []
        xs, ys, zs = zip(*self.cells)
        X, Y, Z = max(xs) + 1, max(ys) + 1, max(zs) + 1
        if max(X, Y, Z) > 32:
            return [f"(not drawn: {X}x{Y}x{Z})"]
        out = []
        for y in range(Y):
            out.append(f"layer {y + 1} (rows front to back):")
            out += ["  " + "".join(self.cells.get((x, y, z), " ") for x in range(X)).replace(" ", ".") for z in range(Z)]
        return out


# ---------- readers ----------

def read_templates(entries, label, out):
    for path, read in entries:
        m = re.match(r"^data/([a-z0-9_.\-]+)/structures?/(.*multiblock.*)\.nbt$", path)
        if not m:
            continue
        st = Structure(m.group(1), m.group(2).rsplit("/", 1)[-1], "template", f"{label}:{path}")
        try:
            size, blocks = nbt.structure(nbt.read_nbt(read()))
        except (nbt.NbtError, OSError, EOFError, ValueError, IndexError) as e:
            st.notes.append(f"unreadable: {e}")
            out.append(st)
            continue
        freq = {}
        for _, name, _ in blocks:
            freq[name] = freq.get(name, 0) + 1
        letters = iter("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789" * 4)
        sym = {}
        for name, _ in sorted(freq.items(), key=lambda kv: -kv[1]):
            r = roles_of(name)
            sym[name] = " " if r[0] in EMPTY else next(letters)
            if sym[name] != " ":
                st.legend[sym[name]] = {"text": name, "roles": r}
        st.legend[" "] = {"text": "air", "roles": ["air"]}
        for (x, y, z), name, _ in blocks:
            st.cells[(x, y, z)] = sym[name]
        for x in range(size[0]):
            for y in range(size[1]):
                for z in range(size[2]):
                    st.cells.setdefault((x, y, z), " ")
        out.append(st)


def read_patchouli(entries, label, out, unreadable):
    for path, read in entries:
        if "/patchouli_books/" not in path or not path.endswith(".json"):
            continue
        if "/en_us/" not in path:  # one language is enough; the structure is the same in every one
            continue
        raw = read()
        if b"multiblock" not in raw:
            continue
        try:
            d = json.loads(raw, strict=False)
        except ValueError:
            continue
        for i, page in enumerate(d.get("pages", []) if isinstance(d, dict) else []):
            if not isinstance(page, dict):
                continue
            mb = page.get("multiblock")
            if isinstance(mb, dict) and isinstance(mb.get("pattern"), list):
                name = page.get("name") or d.get("name") or path.rsplit("/", 1)[-1][:-5]
                st = Structure(path.split("/")[1], f"{path.rsplit('/', 1)[-1][:-5]}#{i}", "patchouli", f"{label}:{path}")
                st.notes.append(f"title {name}")
                mapping = {k: str(v) for k, v in (mb.get("mapping") or {}).items()}
                mapping.setdefault(" ", "minecraft:air")
                mapping.setdefault("_", "any()")
                layers = list(reversed(mb["pattern"]))  # Patchouli lists layers top to bottom
                for y, layer in enumerate(layers):
                    for z, row in enumerate(layer):
                        for x, ch in enumerate(row):
                            st.cells[(x, y, z)] = ch
                for k, v in mapping.items():
                    st.legend[k] = {"text": v, "roles": roles_of(v)}
                if "0" in st.legend and st.legend["0"]["roles"][0] not in ("controller", "air", "any"):
                    st.legend["0"]["roles"] = ["centre"] + st.legend["0"]["roles"]  # the page's anchor block
                out.append(st)
            elif page.get("multiblock_id"):
                unreadable.append(f"{label}: Patchouli page names multiblock_id {page['multiblock_id']} (defined in code)")


def strip_js_comments(text):
    out, i, n, q = [], 0, len(text), None
    while i < n:
        ch = text[i]
        if q:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 1
            elif ch == q:
                q = None
        elif ch in "'\"`":
            q = ch
            out.append(ch)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def balanced(text, start):
    """text[start] is an opening bracket; return the index after its match (strings skipped)."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack, i, q = [], start, None
    while i < len(text):
        ch = text[i]
        if q:
            if ch == "\\":
                i += 1
            elif ch == q:
                q = None
        elif ch in "'\"`":
            q = ch
        elif ch in pairs:
            stack.append(pairs[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
            if not stack:
                return i + 1
        i += 1
    return len(text)


STRING = re.compile(r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"|`((?:[^`\\]|\\.)*)`""")


def split_top(text, sep=","):
    parts, depth, cur, q = [], 0, [], None
    for i, ch in enumerate(text):
        if q:
            cur.append(ch)
            if ch == q and text[i - 1] != "\\":
                q = None
            continue
        if ch in "'\"`":
            q = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def gt_where_text(expr):
    t = re.sub(r"\bP\.gtBlock\(\s*['\"]([a-z0-9_]+)['\"]", r"gtceu:\1(", expr)
    return re.sub(r"\s+", " ", t).strip()


def read_kubejs(gd, out):
    root = gd / "kubejs" / "startup_scripts"
    for f in sorted(root.rglob("*.js")) if root.is_dir() else []:
        text = strip_js_comments(f.read_text(encoding="utf-8", errors="replace"))
        rel = f.relative_to(gd).as_posix()
        creates = [(m.start(), m.group(1)) for m in re.finditer(r"""\.create\(\s*['"]([a-z0-9_:./\-]+)['"]""", text)]
        registries = [(m.start(), m.group(1).split(":")[0]) for m in re.finditer(r"""\.registry\(\s*['"]([a-z0-9_:]+)['"]""", text)]
        for pm in re.finditer(r"\.pattern\(", text):
            body = text[pm.end() - 1:balanced(text, pm.end() - 1)]
            name = next((n for pos, n in reversed(creates) if pos < pm.start()), f.stem)
            aisles = []
            for am in re.finditer(r"\.aisle\(", body):
                args = body[am.end() - 1:balanced(body, am.end() - 1)]
                aisles.append([next(g for g in s.groups() if g is not None) for s in STRING.finditer(args)])
            if not aisles:
                arr = re.search(r"\[\s*['\"`]", body)
                if arr:
                    seg = body[arr.start():balanced(body, arr.start())]
                    aisles = [next(g for g in s.groups() if g is not None).split("|") for s in STRING.finditer(seg)]
            if not aisles:
                continue
            reg = next((r for pos, r in reversed(registries) if pos < pm.start()), "")
            st = Structure(f"kubejs/{reg}" if reg and reg != "minecraft" else "kubejs", name.split(":")[-1], "kubejs", rel)
            if "deprecated" in rel.lower().split("/"):
                st.notes.append("in a deprecated folder")
            for z, aisle in enumerate(reversed(aisles)):  # GregTech lists the front (controller) aisle last
                for y, row in enumerate(aisle):
                    for x, ch in enumerate(row):
                        st.cells[(x, y, z)] = ch
            for wm in re.finditer(r"\.where\(\s*(['\"])(.)\1\s*,", body):
                end = balanced(body, wm.start() + wm.group(0).index("(")) - 1
                st.legend[wm.group(2)] = {"text": gt_where_text(body[wm.end():end])}
            dm = re.search(r"\.whereDict\(\s*\{", body)
            if dm:
                obj = body[dm.end() - 1:balanced(body, dm.end() - 1)][1:-1]
                for item in split_top(obj):
                    km = re.match(r"\s*(?:(['\"])(.)\1|([A-Za-z0-9@#$%&*+]))\s*:(.*)$", item, re.S)
                    if km:
                        st.legend[km.group(2) or km.group(3)] = {"text": gt_where_text(km.group(4))}
            for k, v in st.legend.items():
                v["roles"] = ["controller"] if "controller(" in v["text"] else roles_of(v["text"])
            for s in set(st.cells.values()) - set(st.legend):
                st.legend[s] = {"text": "(no where)", "roles": ["air"] if s == " " else ["other"]}
            out.append(st)


def zip_entries(z):
    for n in z.namelist():
        if n.startswith(("data/", "assets/")) and (n.endswith(".nbt") or (n.endswith(".json") and "/patchouli_books/" in n)):
            yield n, (lambda n=n: z.read(n))


def read_jars(gd, out, unreadable):
    import io

    def jar(data, label, depth=0):
        try:
            z = zipfile.ZipFile(data if isinstance(data, pathlib.Path) else io.BytesIO(data))
        except (zipfile.BadZipFile, OSError):
            return
        with z:
            entries = list(zip_entries(z))
            read_templates(entries, label, out)
            read_patchouli(entries, label, out, unreadable)
            if depth < 2:
                for n in z.namelist():
                    if n.endswith(".jar") and n.startswith(("META-INF/jarjar/", "META-INF/jars/")):
                        jar(z.read(n), f"{label}!{n.rsplit('/', 1)[-1]}", depth + 1)
    for j in sorted((gd / "mods").glob("*.jar")):
        jar(j, f"mods/{j.name}")
    for sub in ("data", "assets"):
        root = gd / "kubejs" / sub
        if root.is_dir():
            entries = [(f"{sub}/" + f.relative_to(root).as_posix(), (lambda f=f: f.read_bytes()))
                       for f in root.rglob("*") if f.suffix in (".nbt", ".json")]
            read_templates(entries, "kubejs", out)
            read_patchouli(entries, "kubejs", out, unreadable)


# ---------- report ----------

def mod_summary(ms):
    sizes = sorted(m["size"] for m in ms)
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
    faces, centred = {}, 0
    for m in ms:
        if m["controller"]:
            k = (f"{m['controller']['role']}: " + ", ".join(m["controller"]["faces"]) + f" layer {m['controller']['layer']}")
            faces[k] = faces.get(k, 0) + 1
            centred += m["controller"]["centred"]
    roles = {}
    for m in ms:
        for r, n in m["roles"].items():
            roles[r] = roles.get(r, 0) + n / m["blocks"] / len(ms)
    with_ctrl = sum(1 for m in ms if m["controller"])
    return {
        "structures": len(ms), "size_median_xyz": [med([s[i] for s in sizes]) for i in range(3)],
        "size_range": [min(m["volume"] for m in ms), max(m["volume"] for m in ms)],
        "blocks_median": med([m["blocks"] for m in ms]), "fill_median": med([m["fill"] for m in ms]),
        "roles_mean_share": {k: round(v, 2) for k, v in sorted(roles.items(), key=lambda kv: -kv[1])},
        "controller_places": dict(sorted(faces.items(), key=lambda kv: -kv[1])[:6]),
        "controller_centred_share": round(centred / with_ctrl, 2) if with_ctrl else None,
        "with_glass": sum(1 for m in ms if m["glass_faces"]), "mirror_left_right": sum(1 for m in ms if m["mirror_left_right"]),
        "hollow_median": med([m["hollow"] for m in ms if m["hollow"] is not None]),
        "ports_on_outside_median": med([m["ports_on_outside"] for m in ms if m["ports_on_outside"] is not None]),
    }


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    gd, _ = game_dir(argv[0])
    mods = set(argv[argv.index("--mod") + 1].split(",")) if "--mod" in argv else None
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else pathlib.Path("mc-inspect-out")
    structs, unreadable = [], []
    read_jars(gd, structs, unreadable)
    read_kubejs(gd, structs)
    if mods:
        structs = [s for s in structs if s.mod in mods]
        unreadable = [u for u in unreadable if any(f" {m}:" in u for m in mods)]
    by_mod, rows = {}, []
    for s in structs:
        m = s.measure()
        rows.append({"mod": s.mod, "name": s.name, "kind": s.kind, "source": s.source, "notes": s.notes,
                     "legend": s.legend, "m": m})
        if m:
            by_mod.setdefault(s.mod, []).append(m)
    d = out / "multiblocks"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.md"):  # a mod may have gone since the last run
        old.unlink()
    summaries = {k: mod_summary(v) for k, v in by_mod.items()}
    (d / "multiblocks.json").write_text(json.dumps({"summary": summaries, "structures": rows, "unreadable": unreadable},
                                                   indent=1), encoding="utf-8")
    L = ["# Multiblocks", "",
         f"{len(rows)} structures read from files ({', '.join(sorted({r['kind'] for r in rows})) or 'none'}); "
         f"{len(unreadable)} defined in code (not readable here). Sizes are x (left-right) × y (up) × z (front-back); "
         "`fill` = blocks / bounding box; `hollow` = empty share of the inside; roles are mean shares of blocks.", ""]
    for mod, s in sorted(summaries.items(), key=lambda kv: -kv[1]["structures"]):
        L += [f"## {mod} ({s['structures']} structures)", "",
              f"- Size median {'×'.join(str(v) for v in s['size_median_xyz'])}, volume {s['size_range'][0]}–{s['size_range'][1]}, "
              f"blocks {s['blocks_median']}, fill {s['fill_median']}, hollow {s['hollow_median']}",
              f"- Roles: {', '.join(f'{k} {v:.0%}' for k, v in s['roles_mean_share'].items())}",
              f"- Controller: {'; '.join(f'{k} ×{v}' for k, v in s['controller_places'].items()) or 'none marked'}"
              f" (centred {s['controller_centred_share']})",
              f"- Glass in {s['with_glass']}; mirror left-right {s['mirror_left_right']}; ports on the outside "
              f"(median share) {s['ports_on_outside_median']}", ""]
        for r in rows:
            m = r["m"]
            if r["mod"] == mod and m:
                note = f" ({'; '.join(r['notes'])})" if r["notes"] else ""
                L.append(f"  - `{r['name']}` [{r['kind']}] {'×'.join(map(str, m['size']))}, {m['blocks']} blocks, "
                         f"{', '.join(f'{k} {v}' for k, v in m['roles'].items())}{note}")
        L.append("")
        detail = [f"# Multiblocks of {mod}", "", "Layers bottom first; each row is a line of blocks from front to back, "
                  "left to right; `.` = air or anything.", ""]
        for r in rows:
            if r["mod"] == mod and r["m"]:
                detail += [f"## {r['name']} [{r['kind']}]", "", f"Source: `{r['source']}`" +
                           (f"; {'; '.join(r['notes'])}" if r["notes"] else ""), "",
                           "Legend: " + "; ".join(f"`{k}` {v['roles'][0]}: {v['text'][:90]}" for k, v in r["legend"].items()
                                                  if k != " "), "", "```"]
                st = next(x for x in structs if x.source == r["source"] and x.name == r["name"])
                detail += st.drawing() + ["```", ""]
        (d / f"{re.sub(r'[^a-z0-9_.-]', '_', mod.replace('/', '-'))}.md").write_text("\n".join(detail), encoding="utf-8")
    if unreadable:
        L += ["## Defined in code (not readable here)", ""] + [f"- {u}" for u in unreadable[:60]]
        if len(unreadable) > 60:
            L.append(f"- … {len(unreadable) - 60} more")
    (d / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{len(rows)} structures in {len(by_mod)} mods, {len(unreadable)} defined in code -> {d / 'summary.md'}")


if __name__ == "__main__":
    main(sys.argv[1:])
