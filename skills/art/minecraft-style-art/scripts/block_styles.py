"""Turn one plain colour into a block surface: stone, dirt, cobblestone, stone bricks, netherrack and more.

    python scripts/block_styles.py --list
    python scripts/block_styles.py netherrack --out tile.png                       # its usual colour, seed 1
    python scripts/block_styles.py "stone bricks" --color "#7a4fa8" --seed 3 --out tile.png

In a machine_block.py file the same styles are a layer: {"fill": "#7a4fa8", "style": "stone bricks"}.
A seed always gives the same pixels, and every pattern runs on from one block to the next. The grown styles draw eight
candidates for each seed and keep the most even one, so no seed is much worse than another.
Drawn from rules of our own; no game texture is copied or read. Standard library only.
"""
import argparse
import pathlib
import sys
from functools import lru_cache

SIZE, AREA = 16, 256
MORTAR = 1000                       # a mark for a pale grey joint instead of a tone
# name: usual colour, what it looks like
STYLES = {
    "stone": ("#7d7d7d", "soft level patches"),
    "deepslate": ("#505054", "strong level layers"),
    "dirt": ("#86603f", "small crumbs"),
    "sand": ("#dbcfa0", "fine grain, almost flat"),
    "gravel": ("#847f7d", "small pebbles of different tones"),
    "cobblestone": ("#7a7a7a", "large lumps with dark gaps"),
    "stone bricks": ("#7a7a7a", "two courses of large bricks, dark joints"),
    "bricks": ("#96533f", "four courses of small bricks, pale grey joints"),
    "planks": ("#a2834f", "four boards with grain"),
    "netherrack": ("#6b2e2e", "rough lumps, strong light and dark"),
}


class StyleError(Exception):
    pass


def dice(seed):
    """Endless whole numbers from a seed (SplitMix64). Written out so that no Python version can change the pixels."""
    state, full = seed, 2 ** 64 - 1
    while True:
        state = (state + 0x9E3779B97F4A7C15) & full
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & full
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & full
        yield (z ^ (z >> 31)) >> 16


def pick(rolls, low, high):
    return low + next(rolls) % (high - low + 1)


def blur(values, wide, tall):
    """Each pixel becomes a weighted sum of its neighbours. Whole numbers only, and it wraps at the edges."""
    for reach, dx, dy in ((wide, 1, 0), (tall, 0, 1)):
        if reach:
            values = [sum((reach + 1 - abs(k)) * values[((y + k * dy) % SIZE) * SIZE + (x + k * dx) % SIZE]
                          for k in range(-reach, reach + 1)) for y in range(SIZE) for x in range(SIZE)]
    return values


def level(values):
    """The same picture around 0, with a mean distance from it of about 1000."""
    middle = sum(values) // AREA
    values = [v - middle for v in values]
    spread = max(1, sum(map(abs, values)) // AREA)
    return [v * 1000 // spread for v in values]


def grown(rolls, mix, shares, relief=None):
    """Soft connected patches. mix: (blur across, blur down, weight). shares: (tone, pixels), dark to light, 256 in all.
    relief: a light direction; the patches then look raised."""
    best = None
    for _ in range(8):
        total = [0] * AREA
        for wide, tall, weight in mix:
            part = level(blur([next(rolls) % 1000 for _ in range(AREA)], wide, tall))
            total = [t + weight * p for t, p in zip(total, part)]
        total = level(total)
        if relief:
            dx, dy = relief
            total = level([total[i] - total[(i // SIZE - dy) % SIZE * SIZE + (i % SIZE - dx) % SIZE] for i in range(AREA)])
        total = [t - b // 625 for t, b in zip(total, blur(total, 4, 4))]        # no large spot that would repeat in a wall
        order, tones, at = sorted(range(AREA), key=lambda i: (total[i], i)), [0] * AREA, 0
        for tone, share in shares:
            for i in order[at:at + share]:
                tones[i] = tone
            at += share
        spots = blur(tones, 3, 3)
        if best is None or max(spots) - min(spots) < best[0]:
            best = max(spots) - min(spots), tones
    return best[1]


def lumps(rolls, across, push, tones, gap, lit):
    """across x across lumps, pushed off their grid; every pixel joins the nearest one. Lit upper left, gap lower right."""
    found = [(SIZE * i // across + pick(rolls, 0, push), SIZE * j // across + pick(rolls, 0, push),
              tones[pick(rolls, 0, len(tones) - 1)]) for j in range(across) for i in range(across)]

    def nearest(x, y):
        def far(k):
            dx, dy = abs(x - found[k][0]) % SIZE, abs(y - found[k][1]) % SIZE
            return min(dx, SIZE - dx) ** 2 + min(dy, SIZE - dy) ** 2
        return min(range(len(found)), key=far)

    homes, out = [nearest(i % SIZE, i // SIZE) for i in range(AREA)], []

    def home(x, y):
        return homes[y % SIZE * SIZE + x % SIZE]

    for i in range(AREA):
        x, y, me = i % SIZE, i // SIZE, homes[i]
        if home(x + 1, y) != me or home(x, y + 1) != me:
            out.append(gap)
        else:
            out.append(found[me][2] + (lit if home(x - 1, y) != me or home(x, y - 1) != me else 0))
    return out


def courses(rolls, wide, tall, joint, lit, low, vary, face):
    """Bricks in courses, each shifted by half a brick, over the tones of a surface."""
    out, own = list(face), {}
    for i in range(AREA):
        x, y = i % SIZE, i // SIZE
        row, along = y // tall, (x + (wide // 2 if y // tall % 2 else 0)) % SIZE
        brick, u, v = (row, along // wide), along % wide, y % tall
        if brick not in own:
            own[brick] = vary[pick(rolls, 0, len(vary) - 1)]
        if v == tall - 1 or u == wide - 1:
            out[i] = joint
        else:
            out[i] += own[brick] + (lit if v == 0 or u == 0 else 0) + (low if v == tall - 2 or u == wide - 2 else 0)
    return out


def boards(rolls):
    out = grown(rolls, [(5, 0, 10), (2, 0, 4)], [(-12, 30), (-5, 70), (0, 76), (5, 60), (9, 20)])
    end = pick(rolls, 0, 15)
    for board in range(4):
        end, own = (end + pick(rolls, 5, 11)) % SIZE, (-4, 0, 0, 4)[pick(rolls, 0, 3)]
        for x in range(SIZE):
            for v in range(4):
                i = (board * 4 + v) * SIZE + x
                out[i] = -34 if v == 3 else -26 if x == end else out[i] + own + (4 if v == 0 else 0)
    return out


@lru_cache(maxsize=256)
def tones(kind, seed):
    """256 whole numbers, row by row: percent darker (below 0) or lighter than the plain colour, or MORTAR."""
    if kind not in STYLES:
        raise StyleError(f"unknown style {kind!r}; one of: {', '.join(STYLES)}")
    if type(seed) is not int or seed < 0:
        raise StyleError(f"the seed has to be a whole number from 0, not {seed!r}")
    rolls = dice(seed)
    if kind == "stone":
        out = grown(rolls, [(4, 1, 10), (2, 0, 6), (0, 0, 2)], [(-15, 20), (-8, 64), (0, 84), (7, 64), (14, 24)])
    elif kind == "deepslate":
        out = grown(rolls, [(4, 0, 10), (1, 0, 3), (0, 0, 1)],
                    [(-28, 18), (-16, 50), (-5, 68), (5, 70), (15, 36), (24, 14)], relief=(0, 1))
    elif kind == "dirt":
        out = grown(rolls, [(1, 1, 10), (0, 0, 4)], [(-25, 16), (-16, 34), (-8, 60), (0, 76), (8, 50), (17, 20)])
    elif kind == "sand":
        out = grown(rolls, [(1, 0, 6), (0, 0, 5)], [(-7, 8), (-4, 52), (0, 128), (4, 68)])
    elif kind == "gravel":
        out = lumps(rolls, 5, 4, (-18, -9, -3, 0, 6, 13), -24, 7)
    elif kind == "cobblestone":
        out = lumps(rolls, 3, 4, (-11, 0, 11), -33, 22)
    elif kind == "stone bricks":
        out = courses(rolls, 16, 8, -36, 13, -10, (-3, 0, 3), [int(t * 2 / 3) for t in tones("stone", seed + 1)])
    elif kind == "bricks":
        out = courses(rolls, 8, 4, MORTAR, 9, -9, (-10, -4, 0, 5), [int(t / 2) for t in tones("dirt", seed + 1)])
    elif kind == "planks":
        out = boards(rolls)
    else:
        out = grown(rolls, [(2, 2, 10), (1, 1, 8), (0, 0, 2)],
                    [(-42, 16), (-26, 42), (-12, 62), (0, 64), (16, 48), (36, 24)], relief=(1, 1))
    return tuple(out)


def tinted(colour, tone, strength=1):
    """The colour made darker or lighter by a tone. It keeps its hue, unlike a mix with black or white."""
    if tone == MORTAR:
        return tuple(round(c + (g - c) * 0.6 * min(1, strength)) for c, g in zip(colour, (176, 168, 160))) + (255,)
    part = tone * strength / 100
    return tuple(max(0, min(255, round(c * (1 + part) + max(0, 24 * part)))) for c in colour[:3]) + (255,)


def tile(kind, colour=None, seed=1, strength=1):
    """16 rows of 16 pixels."""
    marks = tones(kind, seed)
    colour = colour or tuple(bytes.fromhex(STYLES[kind][0][1:]))
    return [[tinted(colour, marks[y * SIZE + x], strength) for x in range(SIZE)] for y in range(SIZE)]


def main(argv=None):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from check_texture import write_png
    parser = argparse.ArgumentParser(description="Turn one colour into a block surface.")
    parser.add_argument("style", nargs="?", help="a name from --list")
    parser.add_argument("--color", help="#rrggbb; without it, the style's usual colour")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--strength", type=float, default=1, help="0 (flat) to 3")
    parser.add_argument("--out", help="the PNG to write")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        for name, (colour, text) in STYLES.items():
            print(f"{name:13} {colour}  {text}")
        return 0
    if not args.style or not args.out:
        parser.error("give a style and --out, or --list")
    try:
        digits = (args.color or "#000000").lstrip("#")
        if len(digits) != 6 or set(digits.lower()) - set("0123456789abcdef"):
            raise StyleError(f"colour {args.color!r} isn't #rrggbb")
        if not 0 <= args.strength <= 3:
            raise StyleError("strength goes from 0 to 3")
        rows = tile(args.style, tuple(bytes.fromhex(digits)) if args.color else None, args.seed, args.strength)
        write_png(pathlib.Path(args.out), rows)
    except (StyleError, OSError) as e:
        print(f"ERR  {e}", file=sys.stderr)
        return 2
    print(f"{args.out}: {args.style}, seed {args.seed}. Look at it in a wall: preview_block.py all={args.out} --out sheet.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
