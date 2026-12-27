"""Give one colour the surface of a block: any block picture recoloured, or bricks and planks drawn from a seed.

    python scripts/block_styles.py --list
    python scripts/block_styles.py dirt --color "#7a4fa8" --out tile.png               # an included open-licensed block
    python scripts/block_styles.py minecraft:netherrack --color "#3f8f8a" --out tile.png  # a block of your own game
    python scripts/block_styles.py my_block.png --color "#c9c2b0" --out tile.png       # any 16x16 picture
    python scripts/block_styles.py "stone bricks" --color "#7a4fa8" --seed 3 --out tile.png

In a machine_block.py file the same names are a layer: {"fill": "#7a4fa8", "style": "dirt"}.

A recoloured picture keeps each pixel's light and dark and a little of its own hue. Its art still belongs to its author.
The included ones need the credit in bases/CREDITS.md. Game and mod textures are read from a jar on this computer and never
shipped with the skill; what you make from them is for private use unless their owner allows more. In a mod, point the
block model at the game's texture and tint it instead.

name:block reads assets/<name>/textures/block/<block>.png. The jar is --jar, the MINECRAFT_JAR variable, or the newest
client found in the usual launcher and Fabric Loom folders. Standard library only.
"""
import argparse
import os
import pathlib
import re
import sys
import zipfile
from functools import lru_cache

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_texture import PngError, read_png, write_png  # noqa: E402

SIZE, AREA = 16, 256
MORTAR = 1000                       # a mark for a pale grey joint instead of a tone
BASES = pathlib.Path(__file__).resolve().parent.parent / "bases"
RILEY, SLIME = "Malcolm Riley, Unused Textures, CC BY 4.0", "SlimeKnights, Tinkers' Construct, MIT"
# drawn here from a seed: usual colour, what it looks like
STYLES = {
    "stone bricks": ("#7a7a7a", "two courses of large bricks, dark joints"),
    "bricks": ("#96533f", "four courses of small bricks, pale grey joints"),
    "planks": ("#a2834f", "four boards with grain"),
}
# pictures in bases/: what it looks like, whom to credit
PICTURES = {
    "stone": ("level streaks", RILEY),
    "cobblestone": ("round lumps, dark gaps", SLIME),
    "lumpy rock": ("rough lumps close together", SLIME),
    "dirt": ("earth with a few dark specks", RILEY),
    "sand": ("soft uneven grain", RILEY),
    "gravel": ("small stones packed tight", RILEY),
    "marble": ("polished, short slanting veins", RILEY),
    "jade": ("carved-looking facets", RILEY),
    "concrete": ("almost flat", RILEY),
}
IN_JAR = re.compile(r"([a-z0-9_.-]+):([a-z0-9_./-]+)")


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


def grown(rolls, mix, shares):
    """Soft connected patches. mix: (blur across, blur down, weight). shares: (tone, pixels), dark to light, 256 in all."""
    best = None
    for _ in range(8):
        total = [0] * AREA
        for wide, tall, weight in mix:
            part = level(blur([next(rolls) % 1000 for _ in range(AREA)], wide, tall))
            total = [t + weight * p for t, p in zip(total, part)]
        total = level(total)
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
    if type(seed) is not int or seed < 0:
        raise StyleError(f"the seed has to be a whole number from 0, not {seed!r}")
    rolls, inner = dice(seed), dice(seed + 1)
    if kind == "stone bricks":
        face = grown(inner, [(4, 1, 10), (2, 0, 6), (0, 0, 2)], [(-15, 20), (-8, 64), (0, 84), (7, 64), (14, 24)])
        return tuple(courses(rolls, 16, 8, -36, 13, -10, (-3, 0, 3), [int(t * 2 / 3) for t in face]))
    if kind == "bricks":
        face = grown(inner, [(1, 1, 10), (0, 0, 4)], [(-25, 16), (-16, 34), (-8, 60), (0, 76), (8, 50), (17, 20)])
        return tuple(courses(rolls, 8, 4, MORTAR, 9, -9, (-10, -4, 0, 5), [int(t / 2) for t in face]))
    return tuple(boards(rolls))


def tinted(colour, tone, strength=1):
    """The colour made darker or lighter by a tone. It keeps its hue, unlike a mix with black or white."""
    if tone == MORTAR:
        return tuple(round(c + (g - c) * 0.6 * min(1, strength)) for c, g in zip(colour, (176, 168, 160))) + (255,)
    part = tone * strength / 100
    return tuple(max(0, min(255, round(c * (1 + part) + max(0, 24 * part)))) for c in colour[:3]) + (255,)


def is_style(text):
    """Whether a text names a surface and not a colour."""
    return isinstance(text, str) and (text in STYLES or text in PICTURES or text.lower().endswith(".png")
                                      or bool(IN_JAR.fullmatch(text)))


def credit(kind):
    """What to tell someone who uses this surface; None for the ones drawn here."""
    if kind in STYLES:
        return None
    if kind in PICTURES:
        return f"{kind}: ship it with this credit: {PICTURES[kind][1]}, recoloured"
    if IN_JAR.fullmatch(kind):
        return (f"{kind}: private use only, a recoloured copy is still its owner's art. In a mod, point the block model at "
                f"{kind.replace(':', ':block/', 1)} and tint it")
    return f"{kind}: check that its licence lets you change and share it"


def find_jar():
    chosen = os.environ.get("MINECRAFT_JAR")
    if chosen:
        return pathlib.Path(chosen)
    home, data = pathlib.Path.home(), pathlib.Path(os.environ.get("APPDATA") or pathlib.Path.home() / ".local/share")
    support = home / "Library/Application Support"
    places = [(p, "versions/*/*.jar") for p in (data / ".minecraft", home / ".minecraft", support / "minecraft")]
    places += [(p / "PrismLauncher", "libraries/com/mojang/minecraft/*/minecraft-*-client.jar") for p in (data, support)]
    places += [(home / ".gradle/caches/fabric-loom", "*/minecraft-client.jar")]
    found = [jar for folder, pattern in places if folder.is_dir() for jar in folder.glob(pattern)]
    if not found:
        raise StyleError("no Minecraft client jar found; name one with --jar or the MINECRAFT_JAR variable")
    return max(found, key=lambda jar: jar.stat().st_mtime)


def from_jar(kind):
    space, name = IN_JAR.fullmatch(kind).groups()
    jar, inside = find_jar(), f"assets/{space}/textures/block/{name}.png"
    try:
        with zipfile.ZipFile(jar) as z:
            return z.read(inside)
    except KeyError:
        raise StyleError(f"{jar.name} has no block picture {inside}")
    except (OSError, zipfile.BadZipFile) as e:
        raise StyleError(f"can't read the jar {jar}: {e}")


def light(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


class Picture:
    """A 16x16 block picture that can be laid over any colour."""

    def __init__(self, kind):
        source = BASES / (kind.replace(" ", "_") + ".png") if kind in PICTURES else kind
        try:
            width, height, rows = read_png(from_jar(kind) if source == kind and IN_JAR.fullmatch(kind) else source)
        except (PngError, OSError) as e:
            raise StyleError(f"can't read the picture {kind}: {e}")
        if width != SIZE or height < SIZE or height % SIZE:
            raise StyleError(f"{kind} is {width}x{height}; a surface has to be 16x16")
        self.pixels = [tuple(p) for row in rows[:SIZE] for p in row]            # the first frame of an animation
        if any(p[3] < 255 for p in self.pixels):
            raise StyleError(f"{kind} has see-through pixels; choose a solid block")
        self.mean = [max(8, sum(p[k] for p in self.pixels) / AREA) for k in range(3)]
        middle = max(1, sum(map(light, self.pixels)) / AREA)
        self.parts = [light(p) / middle - 1 for p in self.pixels]               # how much lighter than the average
        order = sorted(self.parts)
        self.dark, self.bright = max(0.01, -order[5]), max(0.01, order[-6])     # leaves a few odd pixels out
        self.room = {}

    def over(self, colour, i, strength):
        """The colour with pixel i's light and dark, and a third of its difference in hue."""
        if colour not in self.room:
            top = max(1, max(colour[:3]))
            # Very strong contrast is calmed, and a pale colour gets no more light than there is room for above it.
            # The dark side is calmed along with it, or a pale block would come out darker than its colour.
            calm = min(1, 0.42 / self.bright)
            up = min(calm, 0.9 * (250 - min(top, 249)) / top / self.bright)
            self.room[colour] = (min(1, 0.42 / self.dark) * (0.45 + 0.55 * up / calm), up)
        down, up = self.room[colour]
        part = self.parts[i]
        level = 1 + part * strength * (up if part > 0 else down)
        out = []
        for c, own, mean in zip(colour, self.pixels[i], self.mean):
            hue = (max(0.4, min(2, own / mean)) - 1 - part) * min(1, strength)
            out.append(max(0, min(255, round(c * (level + 0.35 * hue) + 12 * (level - 1)))))
        return tuple(out) + (255,)


picture = lru_cache(maxsize=64)(Picture)


def surface(kind, seed=None, strength=1):
    """A function (colour, pixel number) -> pixel. Without a colour it gives the surface's usual one."""
    if not is_style(kind):
        raise StyleError(f"unknown style {kind!r}; one of: {', '.join([*STYLES, *PICTURES])}, minecraft:<block>, or a .png file")
    if kind in STYLES:
        marks, usual = tones(kind, 1 if seed is None else seed), tuple(bytes.fromhex(STYLES[kind][0][1:]))
        return lambda colour, i: tinted(colour or usual, marks[i], strength)
    if seed is not None:
        raise StyleError(f"{kind} is a picture and has no seed; only {', '.join(STYLES)} have one")
    shown = picture(kind)
    return lambda colour, i: shown.over(tuple(colour), i, strength) if colour else shown.pixels[i]


def tile(kind, colour=None, seed=None, strength=1):
    """16 rows of 16 pixels."""
    pixel = surface(kind, seed, strength)
    return [[pixel(colour, y * SIZE + x) for x in range(SIZE)] for y in range(SIZE)]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Give one colour the surface of a block.")
    parser.add_argument("style", nargs="?", help="a name from --list, minecraft:<block>, or a 16x16 .png file")
    parser.add_argument("--color", help="#rrggbb; without it, the surface's usual colours")
    parser.add_argument("--seed", type=int, help="for the drawn styles")
    parser.add_argument("--strength", type=float, default=1, help="contrast, 0 (flat) to 3")
    parser.add_argument("--jar", help="the client or mod jar to read name:block from")
    parser.add_argument("--out", help="the PNG to write")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        for name, (_, text) in STYLES.items():
            print(f"{name:13} drawn, takes a seed: {text}")
        for name, (text, owner) in PICTURES.items():
            print(f"{name:13} {text} ({owner})")
        print("name:block    from a game or mod jar, such as minecraft:dirt\nfile.png      any 16x16 picture")
        return 0
    if not args.style or not args.out:
        parser.error("give a style and --out, or --list")
    before = os.environ.get("MINECRAFT_JAR")
    try:
        if args.jar:
            os.environ["MINECRAFT_JAR"] = args.jar
            picture.cache_clear()
        digits = (args.color or "#000000").lstrip("#")
        if len(digits) != 6 or set(digits.lower()) - set("0123456789abcdef"):
            raise StyleError(f"colour {args.color!r} isn't #rrggbb")
        if not 0 <= args.strength <= 3:
            raise StyleError("strength goes from 0 to 3")
        write_png(pathlib.Path(args.out), tile(args.style, tuple(bytes.fromhex(digits)) if args.color else None, args.seed, args.strength))
    except (StyleError, OSError) as e:
        print(f"ERR  {e}", file=sys.stderr)
        return 2
    finally:
        if args.jar:
            os.environ.pop("MINECRAFT_JAR") if before is None else os.environ.update(MINECRAFT_JAR=before)
            picture.cache_clear()
    print(f"{args.out}: {args.style}. Look at it in a wall: preview_block.py all={args.out} --out sheet.png")
    if credit(args.style):
        print(f"NOTE {credit(args.style)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
