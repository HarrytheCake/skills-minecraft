"""Local PNG studies. Read report.md beside study.png for the panel key."""
import argparse
from collections import Counter
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))  # also under python -I
import png  # noqa: E402


CLEAR = (0, 0, 0, 0)
GAP = 12


def grey(v, a=255):
    return v, v, v, a


def luma(p):
    return (54 * p[0] + 183 * p[1] + 19 * p[2]) // 256


def load(path, side):
    if not path.is_file():
        raise ValueError('expected a local PNG file')
    limit = 16 * 1024 * 1024
    with path.open('rb') as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError('PNG exceeds 16 MiB')
    w, h, rows = png.read_png(data, max_side=side)
    if not any(p[3] for row in rows for p in row):
        raise ValueError('fully transparent input')
    return w, h, rows


def blank(w, h, colour):
    return [[colour] * w for _ in range(h)]


def paste(sheet, rows, left, top, side):
    """Centre with integer magnification; composite transparency on a quiet check."""
    h, w = len(rows), len(rows[0])
    k = side // max(w, h)
    left += (side - w * k) // 2
    top += (side - h * k) // 2
    for y in range(h * k):
        line = sheet[top + y]
        for x in range(w * k):
            p = rows[y // k][x // k]
            a = p[3]
            if a < 255:
                bg = 133 if (x // 10 + y // 10) % 2 else 152
                p = tuple((v * a + bg * (255 - a)) // 255 for v in p[:3]) + (255,)
            line[left + x] = p


def construction(rows, side):
    """Trace seams only where neighbouring source pixels differ; keep the original rim colours."""
    h, w = len(rows), len(rows[0])
    k = side // max(w, h)
    seams = blank(side, side, grey(42))
    rim = blank(w, h, CLEAR)
    for y, row in enumerate(rows):
        for x, p in enumerate(row):
            if not p[3]:
                continue
            neighbours = [rows[j][i] if 0 <= i < w and 0 <= j < h else CLEAR
                          for i, j in ((x - 1, y), (x, y - 1), (x + 1, y), (x, y + 1))]
            if any(not q[3] for q in neighbours):
                rim[y][x] = p
            left = (side - w * k) // 2 + x * k
            top = (side - h * k) // 2 + y * k
            # At native resolution there's no room for seams: mark boundaries instead.
            if k == 1:
                seams[top][left] = grey(108 if any(q != p for q in neighbours) else 240)
            else:
                for j in range(top + (neighbours[1] != p), top + k):
                    start = left + (neighbours[0] != p)
                    seams[j][start:left + k] = [grey(230)] * (left + k - start)
    return seams, rim


def style(paths):
    side = 256
    pitch = side + GAP
    sheet = blank(4 * pitch + GAP, len(paths) * (pitch + 24) + GAP, grey(32))
    report = ['# Style inspection', '', 'Open study.png. One row per input in argument order. Left to right:',
              '', '1. Colour. Checks show transparency here and throughout.',
              '2. Luma (approximate brightness, not HSV value).',
              '3. Cluster construction: seams between unequal RGBA neighbours, including changes in opacity. '
              'At 1x, grey marks boundary pixels instead.',
              '4. Original colours touching clear space or the canvas edge. Compare opposite sides and inner gaps.',
              '', 'Strips: up to 16 most frequent non-clear RGBA swatches, dark to light, then their luma. '
              'Equal widths, not coverage.']
    for n, path in enumerate(paths):
        w, h, rows = load(path, side)
        counts = Counter(p for row in rows for p in row if p[3])
        colours = sorted((p for p, _ in counts.most_common(16)), key=luma)
        seams, rim = construction(rows, side)
        values = [[grey(luma(p), p[3]) for p in row] for row in rows]
        top = GAP + n * (pitch + 24)
        for col, panel in enumerate((rows, values, seams, rim)):
            paste(sheet, panel, GAP + col * pitch, top, side)
        for i, p in enumerate(colours):
            for col, swatch in enumerate((p, grey(luma(p), p[3]))):
                paste(sheet, [[swatch]], GAP + col * pitch + i * 16, top + side + 4, 16)
        listing = ' '.join('#%02x%02x%02x%02x' % p for p in colours)
        report += ['', f'Row {n + 1}: {w}x{h} at {side // max(w, h)}x; {len(counts)} colours. `{listing}`']
    report += ['', 'Trace one material across a seam. Where does a bright cluster stop, break the rim or '
               'meet shadow? Compare another row before treating that choice as typical.']
    return sheet, report


def reduce_box(rows, size):
    """Fit the full canvas without stretching; average integer bins with alpha-weighted RGB."""
    h, w = len(rows), len(rows[0])
    if max(h, w) <= size:
        return rows
    nw, nh = [max(1, round(d * size / max(w, h))) for d in (w, h)]
    result = blank(nw, nh, CLEAR)
    for y in range(nh):
        y0, y1 = y * h // nh, (y + 1) * h // nh
        for x in range(nw):
            x0, x1 = x * w // nw, (x + 1) * w // nw
            r = g = b = a = 0
            for j in range(y0, y1):
                for pr, pg, pb, pa in rows[j][x0:x1]:
                    r += pr * pa
                    g += pg * pa
                    b += pb * pa
                    a += pa
            alpha = round(a / ((x1 - x0) * (y1 - y0)))
            if alpha:
                result[y][x] = (r // a, g // a, b // a, alpha)
    return result


def borders(rows):
    """Strong local changes in premultiplied colour or opacity, independent of hidden RGB."""
    result = []
    previous = None
    for row in rows:
        current = [(r * a, g * a, b * a, 255 * a) for r, g, b, a in row]
        line = []
        for x, p in enumerate(current):
            left = current[max(0, x - 1)]
            above = previous[x] if previous else p
            delta = max(max(abs(v - l), abs(v - t)) for v, l, t in zip(p, left, above)) // 255
            line.append(grey(255 - min(255, max(0, delta - 10) * 4)))
        result.append(line)
        previous = current
    return result


def masses(rows):
    """Average within five luma bands, separating neutrals and dominant channels."""
    def key(p):
        rgb = p[:3]
        return luma(p) // 52, rgb.index(max(rgb)) if max(rgb) - min(rgb) >= 32 else -1

    sums = {}
    for row in rows:
        for p in row:
            if p[3]:
                bucket = sums.setdefault(key(p), [0, 0, 0, 0])
                for i in range(3):
                    bucket[i] += p[i] * p[3]
                bucket[3] += p[3]
    colours = {k: (r // a, g // a, b // a) for k, (r, g, b, a) in sums.items()}
    return [[colours[key(p)] + (p[3],) if p[3] else CLEAR for p in row] for row in rows]


def subject(path, target):
    w, h, rows = load(path, 1536)
    if target > max(w, h):
        raise ValueError('target exceeds the long side of the concept')
    side = 256
    small = reduce_box(rows, target)
    image = reduce_box(rows, side)
    del rows
    alphas = [p[3] for row in image for p in row]
    mask = min(alphas) < 128 <= max(alphas)

    def shape(panel):
        if mask:
            return [[grey(0 if p[3] >= 128 else 255) for p in row] for row in panel]
        return [[grey(luma(p), p[3]) for p in row] for row in panel]

    groups = masses(image)
    sheet = blank(3 * (side + GAP) + GAP, 2 * (side + GAP) + target + 2 * GAP, grey(32))
    for n, panel in enumerate((image, shape(image), borders(image), groups, small, shape(small))):
        paste(sheet, panel, GAP + n % 3 * (side + GAP), GAP + n // 3 * (side + GAP), side)
    for col, panel in enumerate((small, shape(small)), 1):
        paste(sheet, panel, GAP + col * (side + GAP) + (side - target) // 2, 2 * (side + GAP) + GAP, target)
    key = ('black = alpha at least 128; white = gaps. This tests coverage, not object identity.' if mask else
           'greyscale instead of a silhouette. No usable alpha split (opaque background or faint marks); '
           'identify negative space by eye or ask for a cutout.')
    report = ['# Subject inspection', '', f'Open study.png. Input {w}x{h}, full canvas fitted to '
              f'{target}x{target} ({len(small[0])}x{len(small)} samples). Left to right:', '',
              f'- Top: concept; shape ({key}); contrast lines (colour or opacity changes against left/up, '
              'including texture, not inferred parts).',
              '- Bottom: colour groups (averages within five luma bands, split by neutral or strongest channel); '
              'target colour; target shape. Last two repeated at 1x below.', '',
              'Box averages can erase thin lines or merge gaps. Compare the original too. Which landmark '
              'or opening changes the reading when lost? Decide what to widen, move or omit in the redraw.']
    return sheet, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    refs = modes.add_parser('style', help='compare 1-4 pixel art PNGs, up to 256 per side')
    refs.add_argument('paths', type=Path, nargs='+')
    art = modes.add_parser('subject', help='study a concept PNG, up to 1536 per side')
    art.add_argument('path', type=Path)
    art.add_argument('--target', type=int, default=16, help='square canvas side, 4..64 (default 16)')
    for command in (refs, art):
        command.add_argument('--out', required=True, type=Path, help='new local study directory')
    args = parser.parse_args()
    try:
        if args.mode == 'style':
            if len(args.paths) > 4:
                parser.error('select at most four references')
            sheet, lines = style(args.paths)
        else:
            if not 4 <= args.target <= 64:
                parser.error('target must be 4..64')
            sheet, lines = subject(args.path, args.target)
        args.out.mkdir(parents=True, exist_ok=False)
        png.write_png(args.out / 'study.png', sheet)
        (args.out / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    except FileExistsError:
        parser.error('choose a new output directory')
    except (ValueError, png.PngError) as exc:
        parser.error(str(exc))
    except (OSError, IndexError, zlib.error, struct.error):
        parser.error('check PNG data, file access and output directory')
    print('Open study.png and report.md in the requested output directory.')


if __name__ == '__main__':
    main()
