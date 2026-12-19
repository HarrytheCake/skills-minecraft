"""Score the art comparison and build its sheets. Dev tooling for this repo, not part of any skill.

    python evals/art/score.py targets <mc-inspect out folder>   # writes evals/art/targets.json (numbers only)
    python evals/art/score.py score <work>                       # <work>/scores.json + a table on screen
    python evals/art/score.py blind <work>                       # <work>/blind/<task>.png, columns shuffled; key kept apart
    python evals/art/score.py reveal <work> <ranks.json>         # your blind ranks -> conditions
    python evals/art/score.py figure <work> <out.png>            # one comparison image (needs Pillow)

Style distance (textures): each texture is measured like mc-inspect does (saturation, value, colours, grey share,
frame or outline, light, noise) and compared with the target style's medians, in units of that style's
interquartile range (capped at 3 per measure), then averaged: 0 = typical of the style, higher = further away.
Checker: minecraft-style-art's check_texture.py, ERR and WARN counts. GUI: size, slots found (16x16 one-colour
squares), share of the panel drawn in vanilla's container palette.
"""
import json
import math
import pathlib
import random
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "skills/beta/mc-inspect/scripts"))
import inspect_textures  # noqa: E402
import png  # noqa: E402

CHECKER = REPO / "skills/art/minecraft-style-art/scripts/check_texture.py"
CONDS = ("A", "B", "C")
METRICS = {"s_mean": 8, "v_mean": 6, "colours": 3, "grey": 0.1, "frame": 4, "light": 2, "lone": 0.08}  # IQR floors
TARGETS = {  # target -> (measurement file, folder prefix, path filter)
    "vanilla_item": ("minecraft", "item/", None),
    "vanilla_block": ("minecraft", "block/", r"_ore$"),
    "gtceu_item": ("gtceu", "item/", r"^item/[^/]+$"),
    "gtceu_casing": ("gtceu", "block/casings/", None),
    "ae2_item": ("ae2", "item/", r"^item/[^/]+$"),
    "mekanism_front": ("mekanism", "block/", r"front(_active)?$"),
    "create_palette": ("create", "block/palettes/", None),
}
VANILLA_GUI = {(0xC6, 0xC6, 0xC6), (0xFF, 0xFF, 0xFF), (0x55, 0x55, 0x55), (0x00, 0x00, 0x00), (0x8B, 0x8B, 0x8B),
               (0x37, 0x37, 0x37)}


def flat(m):
    """The measures used for distance, from inspect_textures.measure() output."""
    if "colours" not in m:
        return None
    frame = m.get("ring") if m.get("clear", 0) < 0.1 else m.get("edge")
    return {"s_mean": m["s_mean"], "v_mean": m["v_mean"], "colours": math.log2(max(1, m["colours"])) * 4,
            "grey": m.get("hues", {}).get("grey", 0.0), "frame": frame, "light": m.get("light"), "lone": m.get("lone")}


def quartiles(xs):
    xs = sorted(xs)
    q = lambda f: xs[min(len(xs) - 1, int(f * (len(xs) - 1) + 0.5))]
    return q(0.25), q(0.5), q(0.75)


def make_targets(inspect_out):
    out = {}
    for name, (ns, prefix, pat) in TARGETS.items():
        data = json.loads((pathlib.Path(inspect_out) / "textures" / f"{ns}.json").read_text(encoding="utf-8"))
        rows = [flat(t["m"]) for t in data["textures"] if t["path"].startswith(prefix)
                and (not pat or re.search(pat, t["path"])) and t["m"].get("w", 99) <= 32]
        rows = [r for r in rows if r]
        tgt = {"n": len(rows)}
        for k, floor in METRICS.items():
            vals = [r[k] for r in rows if r.get(k) is not None]
            if vals:
                lo, mid, hi = quartiles(vals)
                tgt[k] = {"median": round(mid, 2), "scale": round(max(hi - lo, floor), 2)}
        out[name] = tgt
    (HERE / "targets.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(f"{k}: {v['n']} textures" for k, v in out.items()))


def distance(m, tgt):
    f = flat(m)
    if not f:
        return None, {}
    parts = {}
    for k in METRICS:
        if k in tgt and f.get(k) is not None:
            parts[k] = round(min(3.0, abs(f[k] - tgt[k]["median"]) / tgt[k]["scale"]), 2)
    return round(sum(parts.values()) / len(parts), 2) if parts else None, parts


def checker(path, kind):
    p = subprocess.run([sys.executable, str(CHECKER), str(path), "--kind", kind], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    detail = [l.strip() for l in p.stdout.splitlines() if l.startswith("     ")]  # indented lines = findings
    return {"err": sum(1 for l in detail if l.startswith("ERR ")), "warn": sum(1 for l in detail if l.startswith("WARN")),
            "notes": [l for l in detail if l.startswith(("ERR ", "WARN"))][:6]}


def gui_metrics(path):
    w, h, rows = png.read_png(path)
    solid = [(x, y) for y in range(h) for x in range(w) if rows[y][x][3] > 0]
    if not solid:
        return {"size": f"{w}x{h}", "panel": "empty"}
    xs, ys = [p[0] for p in solid], [p[1] for p in solid]
    bw, bh = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    seen, slots = set(), 0
    for y in range(h - 15):
        for x in range(w - 15):
            if (x, y) in seen or rows[y][x][3] == 0:
                continue
            c = rows[y][x]
            if all(rows[y + j][x + i] == c for j in range(16) for i in range(16)):
                edge_differs = (x == 0 or rows[y][x - 1] != c) and (y == 0 or rows[y - 1][x] != c) and \
                               (x + 16 >= w or rows[y][x + 16] != c) and (y + 16 >= h or rows[y + 16][x] != c)
                if edge_differs:
                    slots += 1
                    seen |= {(x + i, y + j) for j in range(16) for i in range(16)}
    in_pal = sum(1 for x, y in solid if rows[y][x][:3] in VANILLA_GUI) / len(solid)
    return {"canvas": f"{w}x{h}", "panel": f"{bw}x{bh}", "panel_ok": (bw, bh) == (176, 166), "slots": slots,
            "vanilla_palette_share": round(in_pal, 2)}


def score(work):
    spec = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    targets = json.loads((HERE / "targets.json").read_text(encoding="utf-8"))
    res = []
    for t in spec["tasks"]:
        for d in sorted((work / "runs" / t["id"]).glob("*-*")):
            cond, n = d.name.split("-")
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
            r = {"task": t["id"], "cond": cond, "run": int(n), "ok": (d / "out.png").exists(),
                 "skills_used": meta.get("skills_used"), "style_files_read": [f for f in meta.get("files_read", [])
                                                                               if f in ("gregtech.md", "mekanism.md", "ae2.md", "create.md", "tech.md", "magic.md")],
                 "seconds": meta.get("seconds"), "cost_usd": meta.get("cost_usd")}
            if r["ok"]:
                try:
                    if t["kind"] == "gui":
                        r["gui"] = gui_metrics(d / "out.png")
                    else:
                        m = inspect_textures.measure((d / "out.png").read_bytes(), None)
                        r["size"] = f"{m['w']}x{m['h']}"
                        if t["target"]:
                            r["distance"], r["parts"] = distance(m, targets[t["target"]])
                    r["check"] = checker(d / "out.png", t["kind"])
                except (png.PngError, ValueError, IndexError) as e:
                    r["ok"], r["error"] = False, str(e)
            res.append(r)
    (work / "scores.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{'task':20} {'cond':4} {'runs':4} {'distance (median)':18} {'warn':5} {'skill used':10} {'style file read'}")
    for t in spec["tasks"]:
        for c in CONDS:
            rs = [r for r in res if r["task"] == t["id"] and r["cond"] == c]
            ok = [r for r in rs if r["ok"]]
            ds = sorted(r["distance"] for r in ok if r.get("distance") is not None)
            med = ds[len(ds) // 2] if ds else "-"
            if t["kind"] == "gui":
                med = " ".join(f"{r['gui'].get('panel')}/{r['gui'].get('slots')}sl/{r['gui'].get('vanilla_palette_share')}" for r in ok)
            warn = sum(r.get("check", {}).get("warn", 0) for r in ok)
            used = sum(1 for r in rs if r.get("skills_used"))
            read = sum(1 for r in rs if r.get("style_files_read"))
            print(f"{t['id']:20} {c:4} {len(ok)}/{len(rs):<2} {str(med):18} {warn:<5} {used}/{len(rs):<8} {read}/{len(rs)}")


def load_img(path, kind):
    w, h, rows = png.read_png(path)
    if kind == "block":  # 2x2 tiles: seams and repeats show
        rows = [r + r for r in rows] * 2
    return rows


def blind(work):
    spec = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    out = work / "blind"
    out.mkdir(exist_ok=True)
    key, rng = {}, random.Random()
    lines = ["# Blind sheets", "", "Each sheet: three columns (X, Y, Z from left), each column = one way of working, its runs "
             "top to bottom. Rank X/Y/Z per task, best first, e.g. `\"item_wrench\": \"YXZ\"`.", ""]
    for t in spec["tasks"]:
        order = list(CONDS)
        rng.shuffle(order)
        key[t["id"]] = dict(zip("XYZ", order))
        cols = []
        for c in order:
            imgs = [load_img(p, t["kind"]) for p in sorted((work / "runs" / t["id"]).glob(f"{c}-*/out.png"))]
            cols.append(imgs)
        scale = 1 if t["kind"] == "gui" else (5 if t["kind"] == "block" else 10)
        cell = max((len(i[0]) for col in cols for i in col), default=16) * scale
        rows_n = max(len(c) for c in cols) if cols else 0
        gap = 8
        W, H = 3 * (cell + gap) + gap, rows_n * (cell + gap) + gap
        canvas = [[(40, 40, 40, 255)] * W for _ in range(H)]
        for ci, col in enumerate(cols):
            for ri, img in enumerate(col):
                ox, oy = gap + ci * (cell + gap), gap + ri * (cell + gap)
                for y in range(min(cell, len(img) * scale)):
                    for x in range(min(cell, len(img[0]) * scale)):
                        p = img[y // scale][x // scale]
                        bg = 150 if ((x // 8) + (y // 8)) % 2 else 110
                        a = p[3] / 255
                        canvas[oy + y][ox + x] = tuple(round(p[k] * a + bg * (1 - a)) for k in range(3)) + (255,)
        png.write_png(out / f"{t['id']}.png", canvas)
        lines.append(f"- `{t['id']}`: {t['prompt']}")
    (work / "blind-key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"blind sheets in {out} (key in {work / 'blind-key.json'}; don't open it before ranking)")


def ranked(key, ranks):
    """Blind ranks -> (conditions per task, points). Rank every task, naming each of its columns once."""
    if not isinstance(ranks, dict):
        raise ValueError("ranks file: expected an object of task ID -> columns, best first")
    out = {}
    for task, order in ranks.items():
        if task not in key:
            raise ValueError(f"{task}: not a task in blind-key.json")
        columns = key[task]
        if not isinstance(order, str) or sorted(order.upper()) != sorted(columns):
            raise ValueError(f"{task}: rank each of {', '.join(sorted(columns))} exactly once, best first (got {order!r})")
        out[task] = "".join(columns[x] for x in order.upper())
    missing = [task for task in key if task not in out]
    if missing:  # a partial ranking would make the points totals incomparable
        raise ValueError(f"{', '.join(missing)}: not ranked; rank every task in blind-key.json")
    points = {c: 0 for c in CONDS}
    for conds in out.values():
        for i, c in enumerate(conds):
            points[c] += len(conds) - 1 - i
    return out, points


def reveal(work, ranks_file):
    key = json.loads((work / "blind-key.json").read_text(encoding="utf-8"))
    ranks = json.loads(pathlib.Path(ranks_file).read_text(encoding="utf-8"))
    try:
        out, points = ranked(key, ranks)
    except ValueError as e:
        sys.exit(f"reveal: {e}; nothing written")
    (work / "ranks-revealed.json").write_text(json.dumps({"per_task": out, "points": points}, indent=1), encoding="utf-8")
    for t, o in out.items():
        print(f"{t:20} {' > '.join(o)}")
    print("points (2 for first, 1 for second):", points)


def figure(work, out_path):
    from PIL import Image, ImageDraw, ImageFont
    spec = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    scores = json.loads((work / "scores.json").read_text(encoding="utf-8"))
    names = {"A": "A: no skills", "B": "B: art skills", "C": "C: art skills + style file"}
    font = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=13)
    label_w, cond_w, gap, head = 230, 600, 14, 40
    heights = [166 if t["kind"] == "gui" else 160 for t in spec["tasks"]]
    W = label_w + 3 * (cond_w + gap)
    H = head + sum(h + 30 + gap for h in heights)
    img = Image.new("RGB", (W, H), (30, 30, 30))
    d = ImageDraw.Draw(img)
    for i, c in enumerate(CONDS):
        d.text((label_w + i * (cond_w + gap) + 6, 10), names[c], fill=(235, 235, 235), font=font)
    y = head
    for t, hgt in zip(spec["tasks"], heights):
        d.text((8, y + 4), t["id"].replace("_", " "), fill=(235, 235, 235), font=font)
        d.text((8, y + 26), re.sub(r"\s+", " ", t["prompt"])[:60] + "…", fill=(150, 150, 150), font=small)
        for i, c in enumerate(CONDS):
            x = label_w + i * (cond_w + gap)
            runs = sorted((work / "runs" / t["id"]).glob(f"{c}-*/out.png"))
            for k, p in enumerate(runs[:3]):
                src = Image.open(p).convert("RGBA")
                if t["kind"] == "gui":
                    tile = src.crop((0, 0, 176, 166))
                else:
                    if t["kind"] == "block":
                        two = Image.new("RGBA", (src.width * 2, src.height * 2))
                        for dx in (0, 1):
                            for dy in (0, 1):
                                two.paste(src, (dx * src.width, dy * src.height))
                        src = two
                    tile = src.resize((160, 160), Image.NEAREST)
                bg = Image.new("RGBA", tile.size, (120, 120, 120, 255))
                bg.alpha_composite(tile)
                img.paste(bg.convert("RGB"), (x + k * (tile.width + 10), y))
            rs = [r for r in scores if r["task"] == t["id"] and r["cond"] == c and r["ok"]]
            if t["kind"] == "gui":
                note = "slots " + "/".join(str(r["gui"].get("slots")) for r in rs)
                if t["target"]:
                    note += ", vanilla palette " + "/".join(f"{r['gui'].get('vanilla_palette_share', 0):.0%}" for r in rs)
            else:
                ds = [r["distance"] for r in rs if r.get("distance") is not None]
                note = (f"style distance {sorted(ds)[len(ds) // 2]:.2f} (lower = closer)" if ds else "") + \
                       f"  checker warnings {sum(r.get('check', {}).get('warn', 0) for r in rs)}"
            d.text((x, y + hgt + 6), note, fill=(180, 180, 180), font=small)
        y += hgt + 30 + gap
    img.save(out_path)
    print(f"figure: {out_path} ({W}x{H})")


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd, arg = argv[0], pathlib.Path(argv[1])
    if cmd == "targets":
        make_targets(arg)
    elif cmd == "score":
        score(arg)
    elif cmd == "blind":
        blind(arg)
    elif cmd == "reveal" and len(argv) > 2:
        reveal(arg, argv[2])
    elif cmd == "figure" and len(argv) > 2:
        figure(arg, argv[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
