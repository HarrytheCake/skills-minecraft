"""Draw pixel sprites from a palette and character rows (JSON), write PNGs and previews, report symmetry and strays.

    python scripts/draw_grid.py sprites.json --out OUT_DIR [--preview PREVIEW_DIR] [--scale 8]

JSON (format and examples: DRAW-GRID.md next to SKILL.md):
    {"palette": {"K": "#2a1d14", "W": "#f2e7c9"},      shared by every sprite (optional)
     "ramps": ["KDB"],                                  codes of one colour ramp, dark to light (optional)
     "sprites": {"key": {"palette": {...}, "ramps": [...],          per sprite: added to / replace the shared ones
                         "mirror": "rising",                       fill clear pixels from the other half (optional)
                         "grid": ["....KK....", ...]}}}             one character per pixel, "." = transparent
Colours are #rrggbb or #rrggbbaa. Grids are square, N rows of N characters. Names are lowercase resource names.

Writes OUT_DIR/<name>.png (the textures only, so check_texture.py can read the folder) and, in PREVIEW_DIR
(default OUT_DIR-preview), <name>.x<scale>.png (zoomed, nearest neighbour), slots.png (every sprite at 64 px
inventory size on slot grey: the first view) and silhouettes.png (the same sheet in one flat colour: the shape
alone). Prints per sprite:
  - symmetry: the vertical axis that maps most occupied pixels (alpha >= 128) onto occupied pixels, as
    x = b/2, with that share of the silhouette and the share that also keeps the exact RGB. Information only:
    diagonal tools and side views are asymmetric on purpose. When a diagonal axis maps more of the silhouette
    than the vertical one, a second line gives both (rising: lower left to upper right; falling: the other way).
  - slot: outermost pixels whose colour is close to the slot grey #8b8b8b, where the shape fades into the slot.
    94% of vanilla 1.21.1 items have none. Information only.
  - strays: lone pixels (differ from every 4-neighbour) whose colour shares no ramp with any of the 8 pixels
    around them, and pixels touching nothing even at a corner (detached). With "ramps" the ramp test is exact;
    without, it is estimated from hue as in check_texture.py.
Exit code 1 if the JSON is invalid (every problem is listed; nothing is written), else 0; strays don't fail.
Then run check_texture.py on OUT_DIR. Standard library only.
"""
import argparse
import json
import pathlib
import re
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_texture import describe_strays, find_strays, same_ramp_by_hue, scale_up, write_png  # noqa: E402

COLOUR = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
NAME = re.compile(r"[a-z0-9_.-]+")
MIRRORS = {"vertical": lambda x, y, n: (n - 1 - x, y),        # left half <-> right half
           "rising": lambda x, y, n: (n - 1 - y, n - 1 - x),  # across the lower-left to upper-right diagonal
           "falling": lambda x, y, n: (y, x)}                 # across the upper-left to lower-right diagonal
SLOT_NEAR = 24  # RGB distance to slot grey; vanilla 1.21.1: 94% of items have no rim pixel this close
SHAPE = (24, 24, 24, 255)
SLOT, SLOT_BG, PANEL_BG = 64, (139, 139, 139, 255), (198, 198, 198, 255)  # vanilla slot and inventory greys


class GridError(Exception):
    pass


def parse_colour(text):
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in range(0, len(text), 2)) + ((255,) if len(text) == 6 else ())


def load(data):
    """Validate the JSON object; return [(name, rows of RGBA, ramp strings or None, grid rows, code -> RGBA)]."""
    errors = []
    if not isinstance(data, dict) or not isinstance(data.get("sprites"), dict) or not data["sprites"]:
        raise GridError(['the file must be an object with "sprites": {"name": {"grid": [...]}, ...}'])
    shared_pal = data.get("palette", {})
    shared_ramps = data.get("ramps")
    sprites = []
    for name, spec in data["sprites"].items():
        err = [f"[{name}] {e}" for e in check_sprite(name, spec, shared_pal, shared_ramps)]
        errors += err
        if not err:
            sprites.append(build(name, spec, shared_pal, shared_ramps))
    if errors:
        raise GridError(errors)
    return sprites


def merged(spec, shared_pal, shared_ramps):
    pal = dict(shared_pal) if isinstance(shared_pal, dict) else {}
    pal.update(spec.get("palette", {}) if isinstance(spec.get("palette", {}), dict) else {})
    return pal, spec.get("ramps", shared_ramps)


def check_sprite(name, spec, shared_pal, shared_ramps):
    errs = []
    if not NAME.fullmatch(name):
        errs.append("name must be a lowercase resource name (a-z, 0-9, _ . -): it becomes the PNG file name")
    if not isinstance(spec, dict) or not isinstance(spec.get("grid"), list) or not spec["grid"]:
        return errs + ['needs "grid": a list of rows, one character per pixel']
    if "palette" in spec and not isinstance(spec["palette"], dict):
        errs.append('"palette" must be an object of code: "#rrggbb"')
    if not isinstance(shared_pal, dict):
        errs.append('the shared "palette" must be an object of code: "#rrggbb"')
    if "mirror" in spec and (not isinstance(spec["mirror"], str) or spec["mirror"] not in MIRRORS):
        errs.append(f'"mirror" must be one of {", ".join(MIRRORS)}')
    pal, ramps = merged(spec, shared_pal, shared_ramps)
    for code, colour in pal.items():
        if len(code) != 1 or code == "." or code.isspace():
            errs.append(f"palette code {code!r} must be one character other than '.' and space")
        if not isinstance(colour, str) or not COLOUR.fullmatch(colour):
            errs.append(f"palette colour {colour!r} for {code!r} must be #rrggbb or #rrggbbaa")
    grid = spec["grid"]
    if not all(isinstance(r, str) for r in grid):
        return errs + ["every grid row must be a string"]
    n = len(grid[0])
    for y, row in enumerate(grid):
        if len(row) != n:
            errs.append(f"row {y} has {len(row)} characters, expected {n} like row 0: {row!r}")
    if len(grid) != n:
        errs.append(f"grid is {n} wide and {len(grid)} tall: textures are square (N rows of N characters)")
    unknown = {}
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != "." and ch not in pal:
                unknown.setdefault(ch, []).append((x, y))
    for ch, where in unknown.items():
        at = ", ".join(f"({x},{y})" for x, y in where[:6]) + (" ..." if len(where) > 6 else "")
        errs.append(f"code {ch!r} at (x,y) {at} is not in the palette (codes: {' '.join(sorted(pal))})")
    if ramps is not None:
        if not isinstance(ramps, list) or not all(isinstance(r, str) and r for r in ramps):
            errs.append('"ramps" must be a list of strings, each the codes of one ramp from dark to light')
        else:
            for r in ramps:
                missing = [c for c in r if c not in pal]
                if missing:
                    errs.append(f"ramp {r!r}: {' '.join(missing)} not in the palette")
                if len(set(r)) != len(r):
                    errs.append(f"ramp {r!r} repeats a code")
    return errs


def build(name, spec, shared_pal, shared_ramps):
    pal, ramps = merged(spec, shared_pal, shared_ramps)
    colours = {c: parse_colour(v) for c, v in pal.items()}
    grid = mirrored(spec["grid"], spec["mirror"]) if "mirror" in spec else spec["grid"]
    rows = [[colours[ch] if ch != "." else (0, 0, 0, 0) for ch in row] for row in grid]
    return name, rows, ramps, grid, colours


def mirrored(grid, how):
    """Fill each clear pixel with its mirror pixel. A pixel drawn on both halves keeps its own colour."""
    n, at = len(grid), MIRRORS[how]
    def code(x, y):
        mx, my = at(x, y, n)
        return grid[y][x] if grid[y][x] != "." else grid[my][mx]
    return ["".join(code(x, y) for x in range(n)) for y in range(n)]


def symmetry(rows):
    """Best vertical mirror axis: (b, silhouette share, exact-RGB share, occupied count); the axis is x = b/2."""
    n = len(rows[0])
    occ = {(x, y) for y, row in enumerate(rows) for x, p in enumerate(row) if p[3] >= 128}
    if not occ:
        return None
    best = None
    for b in range(2 * n - 1):
        hit = sum(1 for x, y in occ if (b - x, y) in occ)
        if best is None or hit >= best[1]:
            best = (b, hit)
    b, hit = best
    same = sum(1 for x, y in occ if (b - x, y) in occ and rows[y][b - x][:3] == rows[y][x][:3])
    return b, hit / len(occ), same / len(occ), len(occ)


def diagonal_symmetry(rows):
    """Silhouette share of the best rising and the best falling axis, including axes off the canvas diagonal."""
    n = len(rows)
    occ = {(x, y) for y, row in enumerate(rows) for x, p in enumerate(row) if p[3] >= 128}
    if not occ:
        return None
    best = {"rising": 0, "falling": 0}
    for name, sign in (("rising", -1), ("falling", 1)):
        for b in range(2 * n - 1) if sign < 0 else range(1 - n, n):
            hit = sum(1 for x, y in occ if (sign * y + b, sign * (x - b)) in occ)
            best[name] = max(best[name], hit)
    return {name: hit / len(occ) for name, hit in best.items()}


def near_slot_grey(rows):
    """[(x, y)] of outermost pixels (a clear or missing 4-neighbour) close to the slot background."""
    n, out = len(rows), []
    for y in range(n):
        for x in range(n):
            if rows[y][x][3] < 128 or sum((a - b) ** 2 for a, b in zip(rows[y][x][:3], SLOT_BG[:3])) >= SLOT_NEAR ** 2:
                continue
            if any(not (0 <= x + dx < n and 0 <= y + dy < n) or rows[y + dy][x + dx][3] < 128
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.append((x, y))
    return out


def ramp_test(ramps, colours):
    """same_ramp(a, b) for find_strays: exact from named ramps; codes in no ramp form a ramp of their own."""
    member = {}
    for i, r in enumerate(ramps):
        for c in r:
            member.setdefault(colours[c][:3], set()).add(i)
    for c, rgba in colours.items():
        member.setdefault(rgba[:3], set()).add(("alone", c))
    return lambda a, b: bool(member.get(a[:3], set()) & member.get(b[:3], set()))


def ramp_notes(ramps, colours):
    notes = []
    for r in ramps or []:
        luma = [round(0.299 * colours[c][0] + 0.587 * colours[c][1] + 0.114 * colours[c][2]) for c in r]
        if any(b < a for a, b in zip(luma, luma[1:])):
            notes.append(f"ramp {r!r} isn't dark to light (brightness {' '.join(map(str, luma))})")
    return notes


def slot_sheet(sprites):
    cells = []
    for _, rows, *_ in sprites:
        n = len(rows)
        k = max(1, SLOT // n)
        size = max(SLOT, n * k)
        cell = [[SLOT_BG] * size for _ in range(size)]
        off = (size - n * k) // 2
        for y, row in enumerate(scale_up(rows, k)):
            for x, p in enumerate(row):
                if p[3]:
                    a = p[3] / 255
                    cell[off + y][off + x] = tuple(round(c * a + s * (1 - a)) for c, s in zip(p[:3], SLOT_BG[:3])) + (255,)
        cells.append(cell)
    gap, size = 8, max(len(c) for c in cells)
    width = gap + len(cells) * (size + gap)
    sheet = [[PANEL_BG] * width for _ in range(size + 2 * gap)]
    for i, cell in enumerate(cells):
        x0 = gap + i * (size + gap)
        for y, row in enumerate(cell):
            sheet[gap + y][x0:x0 + len(row)] = row
    return sheet


def report(rows, ramps, grid, colours):
    lines = []
    used = sorted({ch for row in grid for ch in row} - {"."})
    unused = sorted(set(colours) - set(used))
    lines.append(f"colours   {len(used)} used" + (f"; unused codes: {' '.join(unused)}" if unused else ""))
    sym = symmetry(rows)
    if sym:
        b, sil, rgb, count = sym
        axis = f"{b // 2}" if b % 2 == 0 else f"{b / 2:.1f}"
        lines.append(f"symmetry  vertical axis x = {axis}: silhouette {sil:.1%}, exact colour {rgb:.1%} "
                     f"(of {count} occupied pixels)")
        diagonal = diagonal_symmetry(rows)
        if max(diagonal.values()) > sil:
            lines.append("symmetry  diagonal axes: " + ", ".join(f"{k} {v:.1%}" for k, v in diagonal.items()))
    else:
        lines.append("symmetry  (empty sprite)")
    faint = near_slot_grey(rows)
    if faint:
        lines.append(f"slot      {len(faint)} rim pixel(s) close to slot grey #8b8b8b: "
                     + ", ".join(f"({x},{y})" for x, y in faint[:12]) + (" ..." if len(faint) > 12 else ""))
    if ramps:
        strays = find_strays(rows, ramp_test(ramps, colours))
        how = "exact, from ramps"
        lines += [f"note      {n}" for n in ramp_notes(ramps, colours)]
    else:
        strays = find_strays(rows, same_ramp_by_hue)
        how = "estimated from hue; name ramps for an exact test"
    if strays:
        text = describe_strays(strays, rows, label=lambda x, y: repr(grid[y][x]))
        lines.append(f"strays    {len(strays)} ({how}): {text}")
    else:
        lines.append(f"strays    none ({how})")
    return lines


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file")
    ap.add_argument("--out", required=True, help="folder for the texture PNGs")
    ap.add_argument("--preview", help="folder for previews (default: <out>-preview next to it)")
    ap.add_argument("--scale", type=int, default=8)
    a = ap.parse_args(argv)
    src, out = pathlib.Path(a.json_file), pathlib.Path(a.out)
    prev = pathlib.Path(a.preview) if a.preview else out.with_name(out.name + "-preview")
    try:
        sprites = load(json.loads(src.read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        print(f"ERR  {src}: {e}")
        return 1
    except GridError as e:
        print(f"ERR  {src}: {len(e.args[0])} problem(s), nothing written")
        for line in e.args[0]:
            print(f"     {line}")
        return 1
    out.mkdir(parents=True, exist_ok=True)
    prev.mkdir(parents=True, exist_ok=True)
    for name, rows, ramps, grid, colours in sprites:
        png = out / f"{name}.png"
        write_png(png, rows)
        write_png(prev / f"{name}.x{a.scale}.png", scale_up(rows, a.scale))
        print(f"sprite {name} {len(rows)}x{len(rows)} -> {png}")
        for line in report(rows, ramps, grid, colours):
            print(f"     {line}")
    write_png(prev / "slots.png", slot_sheet(sprites))
    write_png(prev / "silhouettes.png", slot_sheet(
        [(name, [[SHAPE if p[3] >= 128 else (0, 0, 0, 0) for p in row] for row in rows]) for name, rows, *_ in sprites]))
    print(f"\n{len(sprites)} sprite(s); first view at inventory size: {prev / 'slots.png'}; shape alone: "
          f"{prev / 'silhouettes.png'}; zoomed: {prev}\n"
          f"next: python scripts/check_texture.py {out} --kind item   (or block)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
