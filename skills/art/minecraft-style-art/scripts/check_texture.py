"""Check Minecraft-style textures (PNG) against the rules in SKILL.md, and make previews to look at.

    python scripts/check_texture.py <file.png | folder> [...] [--kind item|block|entity|gui|auto]
                                    [--max-colours N] [--preview OUT_DIR] [--scale 8]

What it reports per texture (ERR = breaks in game, WARN = breaks the style rules, INFO = facts to look at):
  - ERR  not a PNG it can read, or an animation strip without its .png.mcmeta (or the reverse)
  - ERR  item/block size that isn't square 16 x 16 (or a multiple, for HD packs) unless it's an animation strip
  - WARN semi-transparent pixels (vanilla items and most blocks use only fully clear or fully solid pixels)
  - WARN more colours than --max-colours (default per 16 x 16: 32 items, 48 blocks; scaled with area);
         near-duplicate colours (items, entities)
  - WARN a share of isolated pixels above 95% of vanilla (noise); top-left edges darker than bottom-right (items)
  Thresholds are set so that about 95% of vanilla 1.21.1 textures of that kind pass: a WARN means "less
  vanilla than almost all of vanilla", worth a look, not a rule broken.
  - INFO the palette, darkest to lightest, with pixel counts: check the ramps by eye
With --preview: <name>.x8.png (scaled up, nearest neighbour) and, for blocks, <name>.3x3.png (a tiled
3 x 3 wall to spot repeats and seams). Open the previews: the numbers point at problems, your eyes decide.
Exit code 1 if any ERR. Standard library only.
"""
import json
import pathlib
import struct
import sys
import zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"


class PngError(Exception):
    pass


def read_png(path):
    """Return (width, height, rows of (r, g, b, a) tuples)."""
    data = pathlib.Path(path).read_bytes()
    if not data.startswith(PNG_SIG):
        raise PngError("not a PNG file")
    pos, idat, palette, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif kind == b"tRNS":
            trns = chunk
        elif kind == b"IDAT":
            idat.append(chunk)
        elif kind == b"IEND":
            break
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise PngError(f"unknown colour type {ctype}")
    raw = zlib.decompress(b"".join(idat))
    bits = depth * channels
    bpp = max(1, bits // 8)

    def unfilter(i, w, h):
        stride = (w * bits + 7) // 8
        rows, prev = [], bytearray(stride)
        for _ in range(h):
            f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
            i += 1 + stride
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                if f == 1:
                    line[x] = (line[x] + a) & 255
                elif f == 2:
                    line[x] = (line[x] + b) & 255
                elif f == 3:
                    line[x] = (line[x] + (a + b) // 2) & 255
                elif f == 4:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            rows.append(line)
            prev = line
        return rows, i

    def pixels(line, w):
        if depth == 16:
            samples = [line[k] for k in range(0, len(line), 2)]  # high byte
        elif depth == 8:
            samples = list(line)
        else:
            per, mask = 8 // depth, (1 << depth) - 1
            samples = [(byte >> (8 - depth * (k + 1))) & mask for byte in line for k in range(per)]
        samples = samples[:w * channels]
        px = []
        for x in range(w):
            s = samples[x * channels:(x + 1) * channels]
            if ctype == 3:
                r, g, b = palette[s[0]]
                a = trns[s[0]] if trns and s[0] < len(trns) else 255
            elif ctype == 0:
                v = s[0] * 255 // ((1 << depth) - 1) if depth < 8 else s[0]
                r = g = b = v
                a = 255
            elif ctype == 4:
                r = g = b = s[0]
                a = s[1]
            elif ctype == 2:
                r, g, b = s
                a = 255
            else:
                r, g, b, a = s
            px.append((r, g, b, a))
        return px

    if not interlace:
        rows, _ = unfilter(0, width, height)
        return width, height, [pixels(line, width) for line in rows]
    out = [[(0, 0, 0, 0)] * width for _ in range(height)]
    i = 0
    for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)):
        w, h = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if w <= 0 or h <= 0:
            continue
        rows, i = unfilter(i, w, h)  # Adam7: each pass is a small image of its own
        for k, line in enumerate(rows):
            for j, p in enumerate(pixels(line, w)):
                out[y0 + k * dy][x0 + j * dx] = p
    return width, height, out


def write_png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for p in row for v in p) for row in rows)
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    pathlib.Path(path).write_bytes(PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                                   + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def scale_up(rows, k):
    return [[p for p in row for _ in range(k)] for row in rows for _ in range(k)]


def value(p):
    return max(p[:3]) / 255 * 100  # HSV value, 0-100


def guess_kind(path):
    parts = {s.lower() for s in path.parts}
    for kind, names in (("item", {"item", "items"}), ("block", {"block", "blocks"}),
                        ("entity", {"entity", "entities"}), ("gui", {"gui", "sprites"})):
        if parts & names:
            return kind
    return "item"


def check(path, kind, max_colours, preview, scale):
    res = []  # (level, message)
    try:
        w, h, rows = read_png(path)
    except (PngError, zlib.error, struct.error, IndexError, ValueError) as e:
        return [("ERR", f"can't read: {e}")], None
    meta_path = path.with_name(path.name + ".mcmeta")
    meta = None
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except ValueError as e:
            res.append(("ERR", f"{meta_path.name} isn't valid JSON: {e}"))
    if kind == "auto":
        kind = guess_kind(path)
    animated = meta is not None and "animation" in meta
    frame_h = h
    if h > w and h % w == 0:
        if not animated:
            res.append(("ERR", f"{w}x{h} is an animation strip but there is no {meta_path.name} with \"animation\""))
        frame_h = w
        res.append(("INFO", f"animation strip: {h // w} frames of {w}x{w}"))
    elif animated:
        res.append(("ERR", f"{meta_path.name} has \"animation\" but {w}x{h} isn't a vertical strip of square frames"))
    if kind in ("item", "block") and not (w == frame_h and w % 16 == 0):
        res.append(("ERR", f"{kind} texture is {w}x{frame_h}: expected square 16x16 (or 32, 64 ... for HD)"))
    if kind == "gui" and meta and "gui" in meta:
        sc = meta["gui"].get("scaling", {})
        if sc.get("type") == "nine_slice":
            b = sc.get("border", 0)
            bs = [b] * 4 if isinstance(b, int) else [b.get(k, 0) for k in ("left", "right", "top", "bottom")]
            if bs[0] + bs[1] >= sc.get("width", w) or bs[2] + bs[3] >= sc.get("height", h):
                res.append(("ERR", f"nine_slice borders {bs} leave no middle in {sc.get('width')}x{sc.get('height')}"))

    frame = rows[:frame_h]
    opaque = [p for row in frame for p in row if p[3] > 0]
    partial = [p for p in opaque if p[3] < 255]
    if partial and kind in ("item", "block", "entity"):
        res.append(("WARN", f"{len(partial)} semi-transparent pixels: vanilla uses only clear or solid pixels "
                            "(except glass/ice/water-like blocks)"))
    counts = {}
    for p in opaque:
        counts[p[:3]] = counts.get(p[:3], 0) + 1
    per_256 = 48 if kind == "block" else 32  # vanilla 1.21.1: 95% of items <= 17 colours, of blocks <= 42
    limit = max_colours or max(8, round(per_256 * (w * frame_h) / 256))
    if kind in ("item", "block", "entity") and len(counts) > limit:
        res.append(("WARN", f"{len(counts)} colours (limit {limit}): a small, deliberate palette reads better"))
    cols = sorted(counts)
    close = [(a, b) for i, a in enumerate(cols) for b in cols[i + 1:]
             if sum((x - y) ** 2 for x, y in zip(a, b)) < 9]  # distance < 3: under 5% of vanilla items
    if close and kind in ("item", "entity"):  # vanilla blocks often do it (greyscale tinted textures)
        ex = ", ".join(f"#{a[0]:02x}{a[1]:02x}{a[2]:02x}~#{b[0]:02x}{b[1]:02x}{b[2]:02x}" for a, b in close[:4])
        res.append(("WARN", f"{len(close)} near-duplicate colour pairs (merge them): {ex}"))
    # noise: opaque pixels that differ from all 4 neighbours
    lone = total = 0
    for y in range(frame_h):
        for x in range(w):
            p = frame[y][x]
            if p[3] == 0:
                continue
            nb = [frame[y + dy][x + dx][:3] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if 0 <= x + dx < w and 0 <= y + dy < frame_h and frame[y + dy][x + dx][3] > 0]
            if len(nb) >= 3:
                total += 1
                lone += all(n != p[:3] for n in nb)
    if total and lone / total > 0.75 and kind in ("item", "block"):  # vanilla 1.21.1 95th percentile
        res.append(("WARN", f"{lone / total:.0%} of inner pixels differ from every neighbour (more than 95% of vanilla "
                            "textures): may be noise; group pixels into shapes that say what the material is"))
    # light direction for items: edges facing top-left vs bottom-right
    if kind == "item" and opaque:
        tl, br = [], []
        for y in range(frame_h):
            for x in range(w):
                p = frame[y][x]
                if p[3] == 0:
                    continue
                def clear(dx, dy):
                    xx, yy = x + dx, y + dy
                    return not (0 <= xx < w and 0 <= yy < frame_h) or frame[yy][xx][3] == 0
                if clear(-1, 0) or clear(0, -1):
                    tl.append(value(p))
                if clear(1, 0) or clear(0, 1):
                    br.append(value(p))
        if tl and br:
            a, b = sum(tl) / len(tl), sum(br) / len(br)
            if a + 5 < b:
                res.append(("WARN", f"top-left edges (value {a:.0f}) are darker than bottom-right edges ({b:.0f}): "
                                    "vanilla items are lit from the top-left"))
    pal = sorted(counts.items(), key=lambda kv: value(kv[0]))
    res.append(("INFO", "palette dark->light: " + " ".join(f"#{c[0]:02x}{c[1]:02x}{c[2]:02x}x{n}" for c, n in pal[:24])
                + (" ..." if len(pal) > 24 else "")))
    made = None
    if preview:
        out = pathlib.Path(preview)
        out.mkdir(parents=True, exist_ok=True)
        made = [out / f"{path.stem}.x{scale}.png"]
        write_png(made[0], scale_up(frame, scale))
        if kind == "block":
            tiled = [row * 3 for row in frame] * 3
            made.append(out / f"{path.stem}.3x3.png")
            write_png(made[1], scale_up(tiled, max(1, scale // 2)))
    return res, made


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # odd file names on a Windows console
    args, paths = sys.argv[1:], []
    kind, max_colours, preview, scale = "auto", None, None, 8
    it = iter(args)
    for a in it:
        if a == "--kind":
            kind = next(it)
        elif a == "--max-colours":
            max_colours = int(next(it))
        elif a == "--preview":
            preview = next(it)
        elif a == "--scale":
            scale = int(next(it))
        elif a in ("-h", "--help"):
            print(__doc__)
            return
        else:
            p = pathlib.Path(a)
            paths += sorted(p.rglob("*.png")) if p.is_dir() else [p]
    if not paths:
        print(__doc__)
        sys.exit(2)
    errors = 0
    for p in paths:
        res, made = check(p, kind, max_colours, preview, scale)
        bad = [r for r in res if r[0] != "INFO"]
        print(f"{'OK  ' if not bad else 'ERR ' if any(r[0] == 'ERR' for r in res) else 'WARN'} {p}")
        for level, msg in res:
            print(f"     {level:4} {msg}")
        if made:
            print("     preview: " + ", ".join(str(m) for m in made))
        errors += any(r[0] == "ERR" for r in res)
    print(f"\n{len(paths)} texture(s), {errors} with errors")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
