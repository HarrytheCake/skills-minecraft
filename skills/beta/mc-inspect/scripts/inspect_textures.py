"""Measure the textures of one or more mods in a modpack: palette, hues, value range, outlines, frames, overlays,
sizes, per folder (block/casings, block/machines, item, …). Numbers for describing a mod's art style; contact
sheets to look at. Read-only, standard library only (Python 3.9+).

    python scripts/inspect_textures.py <instance or game folder> --mod gtceu[,ae2] [--out mc-inspect-out]
                                       [--kinds block,item] [--sheet 64] [--jars-only]
    python scripts/inspect_textures.py list <instance or game folder> [--jars-only]  # namespaces with texture counts

Writes <out>/textures/<ns>.json (every texture's numbers + per-folder summary), <out>/textures/<ns>.md (the
summary to read) and <out>/textures/sheets/<ns>/<folder>.png (up to --sheet textures per folder, scaled up on a
grey checkerboard; the .md lists which cell is which file). Sources: the vanilla client jar (Prism or official --official-version <root>/versions/<id>/<id>.json, so
`--mod minecraft` gives the vanilla baseline to compare with), enabled mod jars (and jars nested in them),
then kubejs/assets/ (the pack's own textures, which replace a jar's at the same path and add new ones; leave them
out with --jars-only to describe the mod's own look rather than the pack's; with it, `minecraft` is the vanilla
jar alone, without mods' replacements).

Per folder also the words most file names share (overlay, front, active, emissive, …). Measured per texture
(first animation frame): size, frames, share of clear and semi-clear pixels, colour count,
HSV value (0-100) mean/min/max, mean saturation, hue mix, `edge`: mean value of silhouette-edge pixels minus the
inside (textures with clear pixels: items, overlays; below -10 = dark outline), `ring`: the 1-pixel border minus the
inside (solid textures: below -8 = framed panel, the casing look), `light`: top+left edge minus bottom+right edge
(above 0 = lit from the top-left), `lone`: share of inner pixels unlike all four neighbours (noise), `ramp`: the
longest run of value steps within one hue (shading levels).
"""
import io
import json
import pathlib
import re
import struct
import sys
import zipfile
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import png  # noqa: E402  (same folder)
from inspect_pack import game_dir, selection, vanilla_jar, versions  # noqa: E402

TEX = re.compile(r"^assets/([a-z0-9_.\-]+)/textures/(.+)\.png$")
HUES = ["red", "orange", "yellow", "lime", "green", "teal", "cyan", "azure", "blue", "violet", "magenta", "pink"]


# ---------- finding textures ----------

def jar_textures(data_or_path, source, want, out, depth=0):
    try:
        z = zipfile.ZipFile(data_or_path if isinstance(data_or_path, pathlib.Path) else io.BytesIO(data_or_path))
    except (zipfile.BadZipFile, OSError):
        return
    with z:
        names = set(z.namelist())
        for n in names:
            m = TEX.match(n)
            if m and want(m.group(1), m.group(2)):
                meta = z.read(n + ".mcmeta") if n + ".mcmeta" in names else None
                out[(m.group(1), m.group(2))] = (source, z.read(n), meta)
        if depth < 2:
            for n in names:
                if n.endswith(".jar") and n.startswith(("META-INF/jarjar/", "META-INF/jars/")):
                    jar_textures(z.read(n), f"{source}!{n.rsplit('/', 1)[-1]}", want, out, depth + 1)


def find_textures(gd, want, jars_only=False, instance=None):
    out = {}  # (ns, path) -> (source, png bytes, mcmeta bytes)
    vj = vanilla_jar(instance, versions(instance)["minecraft"]) if instance else None
    if vj:
        jar_textures(vj, f"vanilla {vj.name}", want, out)
    mod_want = (lambda ns, p: ns != "minecraft" and want(ns, p)) if jars_only else want
    for j in sorted((gd / "mods").glob("*.jar")):
        jar_textures(j, f"mods/{j.name}", mod_want, out)
    root = gd / "kubejs" / "assets"
    for f in sorted(root.rglob("*.png")) if root.is_dir() and not jars_only else []:
        m = TEX.match("assets/" + f.relative_to(root).as_posix())
        if m and want(m.group(1), m.group(2)):
            meta = f.with_name(f.name + ".mcmeta")
            out[(m.group(1), m.group(2))] = ("kubejs/assets", f.read_bytes(), meta.read_bytes() if meta.exists() else None)
    return out


# ---------- measuring ----------

def hsv(p):
    r, g, b = (c / 255 for c in p[:3])
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        h = 0.0
    elif mx == r:
        h = (60 * ((g - b) / d)) % 360
    elif mx == g:
        h = 60 * ((b - r) / d) + 120
    else:
        h = 60 * ((r - g) / d) + 240
    return h, (d / mx * 100 if mx else 0), mx * 100


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def measure(data, meta):
    w, h, rows = png.read_png(data)
    frames = 1
    animated = False
    if meta:
        try:
            animated = "animation" in json.loads(meta.decode("utf-8", "replace"))
        except ValueError:
            pass
    if h > w and h % w == 0:
        frames, h = h // w, w
        rows = rows[:h]
    px = [(x, y, rows[y][x]) for y in range(h) for x in range(w)]
    solid = [(x, y, p) for x, y, p in px if p[3] > 0]
    n = w * h
    res = {"w": w, "h": h, "frames": frames, "animated": animated,
           "clear": round(1 - len(solid) / n, 3), "semi": round(sum(1 for *_, p in solid if p[3] < 255) / n, 3)}
    if not solid:
        return res
    H = {(x, y): hsv(p) for x, y, p in solid}
    cols = {p[:3] for *_, p in solid}
    vals = [H[(x, y)][2] for x, y, _ in solid]
    res.update(colours=len(cols), v_mean=round(mean(vals), 1), v_min=round(min(vals), 1), v_max=round(max(vals), 1),
               s_mean=round(mean([H[(x, y)][1] for x, y, _ in solid]), 1))
    mix = {}
    for x, y, _ in solid:
        hh, s, v = H[(x, y)]
        k = "grey" if s < 15 or v < 12 else HUES[int(((hh + 15) % 360) // 30)]
        mix[k] = mix.get(k, 0) + 1
    res["hues"] = {k: round(c / len(solid), 3) for k, c in sorted(mix.items(), key=lambda kv: -kv[1]) if c / len(solid) >= 0.05}
    alpha = lambda x, y: 0 <= x < w and 0 <= y < h and rows[y][x][3] > 0
    if res["clear"] >= 0.1:  # silhouette: items, overlays, cut-out blocks
        edge = [(x, y) for x, y, _ in solid if not all(alpha(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        es = set(edge)
        inner = [(x, y) for x, y, _ in solid if (x, y) not in es]
        if edge and inner:
            res["edge"] = round(mean([H[e][2] for e in edge]) - mean([H[i][2] for i in inner]), 1)
        tl = [H[(x, y)][2] for x, y in edge if not alpha(x - 1, y) or not alpha(x, y - 1)]
        br = [H[(x, y)][2] for x, y in edge if not alpha(x + 1, y) or not alpha(x, y + 1)]
    else:  # solid panel: blocks, casings
        ring = [(x, y) for x, y, _ in solid if x in (0, w - 1) or y in (0, h - 1)]
        inside = [(x, y) for x, y, _ in solid if 0 < x < w - 1 and 0 < y < h - 1]
        if ring and inside:
            res["ring"] = round(mean([H[r][2] for r in ring]) - mean([H[i][2] for i in inside]), 1)
        tl = [H[(x, y)][2] for x, y in ring if x == 0 or y == 0]
        br = [H[(x, y)][2] for x, y in ring if x == w - 1 or y == h - 1]
    if tl and br:
        res["light"] = round(mean(tl) - mean(br), 1)
    lone = tot = 0
    for x, y, p in solid:
        nb = [rows[y + dy][x + dx][:3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if alpha(x + dx, y + dy)]
        if len(nb) >= 3:
            tot += 1
            lone += all(c != p[:3] for c in nb)
    res["lone"] = round(lone / tot, 2) if tot else None
    levels = {}
    for c in cols:
        hh, s, v = hsv(c)
        k = "grey" if s < 15 or v < 12 else HUES[int(((hh + 15) % 360) // 30)]
        levels.setdefault(k, set()).add(round(v / 5))
    res["ramp"] = max(len(v) for v in levels.values())
    return res


def quant(p):
    return "#%x%x%x" % (p[0] >> 4, p[1] >> 4, p[2] >> 4)


def group_of(path):
    parts = path.split("/")[:-1]
    return "/".join(parts[:2]) if parts else "(top)"


def summarise(entries, palettes):
    g = {}
    for e in entries:
        g.setdefault(e["group"], []).append(e)
    out = {}
    for name, es in sorted(g.items(), key=lambda kv: -len(kv[1])):
        m = [e["m"] for e in es if "colours" in e["m"]]
        sizes = {}
        for e in es:
            k = f"{e['m']['w']}x{e['m']['h']}"
            sizes[k] = sizes.get(k, 0) + 1
        hues = {}
        for x in m:
            for k, v in x.get("hues", {}).items():
                hues[k] = hues.get(k, 0) + v / len(m)
        pal = sorted(palettes.get(name, {}).items(), key=lambda kv: -kv[1])[:16]
        words = {}
        for e in es:
            for t in set(re.split(r"[_\-]", e["path"].rsplit("/", 1)[-1])):
                words[t] = words.get(t, 0) + 1
        share = lambda key, test: (round(sum(1 for x in m if key in x and test(x[key])) / max(1, sum(1 for x in m if key in x)), 2)
                                   if any(key in x for x in m) else None)
        out[name] = {
            "textures": len(es), "sizes": dict(sorted(sizes.items(), key=lambda kv: -kv[1])[:4]),
            "animated": sum(1 for e in es if e["m"].get("frames", 1) > 1),
            "with_clear_pixels": round(sum(1 for x in m if x["clear"] >= 0.1) / max(1, len(m)), 2),
            "semi_transparent": round(sum(1 for x in m if x["semi"] > 0) / max(1, len(m)), 2),
            "colours_median": median([x["colours"] for x in m]),
            "value_mean_median": median([x["v_mean"] for x in m]),
            "value_range_median": median([round(x["v_max"] - x["v_min"], 1) for x in m]),
            "saturation_median": median([x["s_mean"] for x in m]),
            "hues": {k: round(v, 2) for k, v in sorted(hues.items(), key=lambda kv: -kv[1]) if v >= 0.03},
            "edge_median": median([x.get("edge") for x in m]), "dark_outline_share": share("edge", lambda v: v <= -10),
            "edge_n": sum(1 for x in m if "edge" in x),
            "ring_median": median([x.get("ring") for x in m]), "framed_share": share("ring", lambda v: v <= -8),
            "ring_n": sum(1 for x in m if "ring" in x),
            "light_median": median([x.get("light") for x in m]), "lone_median": median([x.get("lone") for x in m]),
            "ramp_median": median([x.get("ramp") for x in m]),
            "name_words": {k: v for k, v in sorted(words.items(), key=lambda kv: -kv[1])[:12] if v > 1},
            "palette": [{"colour": c, "share": round(n / max(1, sum(palettes[name].values())), 3)} for c, n in pal],
        }
    return out


# ---------- sheets and report ----------

def sheet(items, path, cell=64, cols=8, gap=2):
    rows_n = (len(items) + cols - 1) // cols
    W, H = cols * (cell + gap) + gap, rows_n * (cell + gap) + gap
    canvas = [[(40, 40, 40, 255)] * W for _ in range(H)]
    for i, (w, h, rows) in enumerate(items):
        k = max(1, cell // max(w, h))
        ox, oy = gap + (i % cols) * (cell + gap), gap + (i // cols) * (cell + gap)
        for y in range(min(cell, h * k)):
            for x in range(min(cell, w * k)):
                p = rows[y // k][x // k]
                bg = 150 if ((x // 8) + (y // 8)) % 2 else 110
                a = p[3] / 255
                canvas[oy + y][ox + x] = tuple(round(p[c] * a + bg * (1 - a)) for c in range(3)) + (255,)
    path.parent.mkdir(parents=True, exist_ok=True)
    png.write_png(path, canvas)


def report_md(ns, summary, total, sheets, mods_hint):
    L = [f"# Textures of `{ns}`", "",
         f"{total} textures measured ({mods_hint}). Numbers per folder; HSV value and saturation 0-100. "
         "`edge` < -10: dark outline; `ring` < -8: framed panel; `light` > 0: lit from the top-left; "
         "`ramp`: shading levels in one hue. Medians unless marked share.", ""]
    for g, s in summary.items():
        L += [f"## {g} ({s['textures']} textures)", "",
              f"- Sizes: {', '.join(f'{k} ×{v}' for k, v in s['sizes'].items())}; animated {s['animated']}; "
              f"with clear pixels {s['with_clear_pixels']:.0%}; semi-transparent {s['semi_transparent']:.0%}",
              f"- Colours {s['colours_median']}, value {s['value_mean_median']} (range {s['value_range_median']}), "
              f"saturation {s['saturation_median']}, ramp {s['ramp_median']}, noise (lone) {s['lone_median']}",
              "- Words in file names: " + (", ".join(f"{k} {v}" for k, v in s["name_words"].items()) or "-"),
              f"- Hues: {', '.join(f'{k} {v:.0%}' for k, v in s['hues'].items()) or '-'}",
              f"- Outline: edge {s['edge_median']} (dark-outline share {s['dark_outline_share']} of {s['edge_n']} cut-out "
              f"textures); frame: ring {s['ring_median']} (framed share {s['framed_share']} of {s['ring_n']} solid "
              f"textures); light {s['light_median']}",
              "- Palette (4-bit, by pixels): " + " ".join(f"{p['colour']} {p['share']:.0%}" for p in s["palette"][:12])]
        if g in sheets:
            p, names = sheets[g]
            L += [f"- Sheet `{p}` (8 per row, left to right): " + ", ".join(f"{i + 1} `{n}`" for i, n in enumerate(names))]
        L.append("")
    return "\n".join(L)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    jars_only = "--jars-only" in argv
    if argv[0] == "list":
        gd, instance = game_dir(argv[1], selection(argv))
        counts = {}
        for (ns, path) in find_textures(gd, lambda ns, p: True, jars_only, instance):
            counts.setdefault(ns, {}).setdefault(path.split("/")[0], 0)
            counts[ns][path.split("/")[0]] += 1
        for ns, c in sorted(counts.items(), key=lambda kv: -sum(kv[1].values())):
            print(f"{ns:32} {sum(c.values()):6}  " + ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:5]))
        return
    if "--mod" not in argv:
        sys.exit("--mod <namespace>[,<namespace>] is required (see `list`).\n" + __doc__)
    gd, instance = game_dir(argv[0], selection(argv))
    mods = argv[argv.index("--mod") + 1].split(",")
    kinds = argv[argv.index("--kinds") + 1].split(",") if "--kinds" in argv else ["block", "item"]
    per_sheet = int(argv[argv.index("--sheet") + 1]) if "--sheet" in argv else 64
    out = pathlib.Path(argv[argv.index("--out") + 1]) if "--out" in argv else pathlib.Path("mc-inspect-out")
    found = find_textures(gd, lambda ns, p: ns in mods and p.split("/")[0] in kinds, jars_only, instance)
    for ns in mods:
        entries, palettes, decoded, bad = [], {}, {}, []
        for (n, path), (source, data, meta) in sorted(found.items()):
            if n != ns:
                continue
            try:
                m = measure(data, meta)
            except (png.PngError, ValueError, IndexError, KeyError, zlib.error, struct.error) as e:
                bad.append(f"{path}: {e}")
                continue
            g = group_of(path)
            entries.append({"path": path, "group": g, "source": source, "m": m})
            if m["w"] <= 64 and m["h"] <= 64:
                w, h, rows = png.read_png(data)
                rows = rows[:m["h"]]
                decoded.setdefault(g, []).append((path, (w, m["h"], rows)))
                pal = palettes.setdefault(g, {})
                for row in rows:
                    for p in row:
                        if p[3] > 0:
                            pal[quant(p)] = pal.get(quant(p), 0) + 1
        if not entries:
            if jars_only and ns == "minecraft":
                raise SystemExit("vanilla baseline unavailable: check the installed base client jar and texture kinds")
            print(f"{ns}: no {'/'.join(kinds)} textures found (check the namespace with `list`)")
            continue
        summary = summarise(entries, palettes)
        sheets = {}
        for g, items in decoded.items():
            step = max(1, len(items) / per_sheet)
            pick = [items[int(i * step)] for i in range(min(per_sheet, len(items)))]
            rel = f"textures/sheets/{ns}/{g.replace('/', '_')}.png"
            sheet([p[1] for p in pick], out / rel)
            sheets[g] = (rel, [p[0] for p in pick])
        sources = sorted({e["source"] for e in entries})
        hint = f"from {', '.join(sources[:3])}{' …' if len(sources) > 3 else ''}"
        (out / "textures").mkdir(parents=True, exist_ok=True)
        (out / "textures" / f"{ns}.json").write_text(json.dumps(
            {"namespace": ns, "kinds": kinds, "sources": sources, "summary": summary, "unreadable": bad,
             "textures": entries}, indent=1), encoding="utf-8")
        md = report_md(ns, summary, len(entries), sheets, hint)
        if bad:
            md += f"\nUnreadable: {len(bad)} ({'; '.join(bad[:5])})\n"
        (out / "textures" / f"{ns}.md").write_text(md, encoding="utf-8")
        print(f"{ns}: {len(entries)} textures in {len(summary)} folders -> {out / 'textures' / (ns + '.md')}")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Inspection failed ({type(exc).__name__}); check version chain, local files and arguments.") from None
