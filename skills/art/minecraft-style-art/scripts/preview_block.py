"""Show a whole Minecraft block on one sheet: as a cube from the front and the back, unfolded, and as a wall.

    python scripts/preview_block.py <face=file.png ...> --out sheet.png [--on <face=file.png ...>]
    python scripts/preview_block.py <folder> --out sheet.png

A folder's files are named after faces (north.png, side.png, all.png); a name ending in _on, such as north_on.png, is
that face's working state.

Faces: north (= front), south (= back), west, east, up (= top), down (= bottom); side = all four sides, end = top and
bottom, all = every face. A more exact name wins, so `side=a.png front=b.png end=c.png` is a machine with one special face.
--on adds the working state: only the faces it names change. An animation strip shows its first frame.

The sheet, top row first:
  1. the block from the front, as in the inventory (east on the left, north on the right); from the back (west, south);
     the front again in its --on state; and both states at slot size on the slot's grey
  2. the unfolded block: north, west, south, east joined in the order you pass them walking round it, the top above
     north and the underside below it; then each different face as a 3 x 3 wall, and the same wall small, as from afar
Cubes use the game's own dimming (top 1.0, north and south 0.8, east and west 0.6). The inventory lights blocks a
little differently, and ambient occlusion and torchlight are left out.

It also prints how busy each face is: the mean step in tone (0 to 100) between neighbouring pixels. BLOCKS.md says what
is usual; compare a machine's front with its other sides. LOOK lines name things worth a second look: sides as busy as the
front, corners that don't meet, a front with little on it, a repeating spot. No LOOK line doesn't mean it looks good. Standard library only.
"""
import pathlib
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_texture import PngError, read_png, value, write_png  # noqa: E402

FACES = ("north", "south", "west", "east", "up", "down")
ALIASES = {"front": "north", "back": "south", "top": "up", "bottom": "down"}
GROUPS = {"all": FACES, "side": ("north", "south", "west", "east"), "end": ("up", "down")}
LIGHT = {"up": 1.0, "north": 0.8, "south": 0.8, "west": 0.6, "east": 0.6}
BACKGROUND, SLOT = (58, 62, 70, 255), (139, 139, 139, 255)
GAP = 16


class BlockError(Exception):
    pass


def read_face(path):
    try:
        w, h, rows = read_png(path)
    except (OSError, PngError) as e:
        raise BlockError(f"{path}: {e}")
    if h % w:
        raise BlockError(f"{path}: {w} x {h} is neither square nor a strip of square frames")
    return rows[:w]


def from_folder(folder, suffix=""):
    """The face=file arguments for a folder's face files, or for its <face>_on.png files with suffix "_on"."""
    names = (*GROUPS, *ALIASES, *FACES)
    return [f"{n}={p}" for n in names if (p := pathlib.Path(folder) / f"{n}{suffix}.png").exists()]


def load(args, base=None):
    """Turn face=file arguments into {face: rows}. With base, unnamed faces come from it."""
    exact, groups = {}, {}
    for a in args:
        name, sep, path = a.partition("=")
        name = ALIASES.get(name, name)
        if not sep or name not in FACES and name not in GROUPS:
            raise BlockError(f"{a}: expected face=file.png with a face from {', '.join([*FACES, *ALIASES, *GROUPS])}")
        (exact if name in FACES else groups)[name] = read_face(path)
    faces = dict(base or {})
    for g in ("all", "side", "end"):
        if g in groups:
            faces.update({f: groups[g] for f in GROUPS[g]})
    faces.update(exact)
    missing = [f for f in FACES if f not in faces]
    if missing:
        raise BlockError(f"no texture for: {', '.join(missing)}")
    return faces


def fit(rows, size):
    """The texture at size x size px, nearest neighbour, whatever its own resolution."""
    n = len(rows)
    return [[rows[y * n // size][x * n // size] for x in range(size)] for y in range(size)]


def cube(faces, half, back=False):
    """The block at the inventory's angle, half px wide per side face. Pixels outside it are None."""
    left, right = ("west", "south") if back else ("east", "north")
    side = round(half * 1.2247)  # cos 30 / sin 45, the inventory's 30 degree tilt
    out = [[None] * (2 * half) for _ in range(half + side)]
    turn = -1 if back else 1

    def put(px, py, face, u, v):
        rows = faces[face]
        n = len(rows)
        r, g, b, a = rows[min(n - 1, int(v * n))][min(n - 1, int(u * n))]
        if a >= 128:
            k = LIGHT[face]
            out[py][px] = (round(r * k), round(g * k), round(b * k), 255)

    for py, line in enumerate(out):
        for px in range(len(line)):
            a, b = (px + .5) / half - 1, (py + .5) / (half / 2) - 1
            if abs(a) + abs(b) <= 1:
                put(px, py, "up", (1 + turn * (b - a)) / 2, (1 - turn * (a + b)) / 2)
                continue
            v = (py + .5 - half + abs(a) * half / 2) / side
            if 0 <= v < 1:
                put(px, py, left if a < 0 else right, a + 1 if a < 0 else a, v)
    return out


def net(faces, size):
    """The four sides joined in walking order, with the top above north and the underside below it."""
    up = [row[::-1] for row in fit(faces["up"], size)[::-1]]    # half a turn, so its north edge meets the front
    down = [row[::-1] for row in fit(faces["down"], size)[::-1]]
    sides = [sum(rows, []) for rows in zip(*(fit(faces[f], size) for f in ("north", "west", "south", "east")))]
    blank = [None] * (len(sides[0]) - len(up[0]))
    return [r + blank for r in up] + sides + [r + blank for r in down]


def busy(rows):
    """Mean difference in tone, 0 to 100, between pixels that touch. Clear pixels don't count."""
    pairs = [(a, b) for line in (*rows, *zip(*rows)) for a, b in zip(line, line[1:]) if a[3] >= 128 and b[3] >= 128]
    return sum(abs(value(a) - value(b)) for a, b in pairs) / max(1, len(pairs))


def apart(p, q):
    """How different two colours are: the largest difference in red, green or blue, 0 to 255."""
    return max(abs(a - b) for a, b in zip(p[:3], q[:3]))


def standout(rows, size=5):
    """The 5 x 5 spot whose colour is farthest from the tile's own average, as (0 to 100, x, y of its middle)."""
    n = len(rows)
    mean = [sum(p[c] for row in rows for p in row) / n / n for c in range(3)]
    best = (0, 0, 0)
    for y in range(n):
        for x in range(n):
            spot = [rows[(y + j) % n][(x + i) % n] for j in range(size) for i in range(size)]
            far = max(abs(sum(p[c] for p in spot) / len(spot) - mean[c]) for c in range(3)) / 2.55
            best = max(best, (far, (x + size // 2) % n, (y + size // 2) % n))
    return best


def look(faces, on=None):
    """Things worth a second look, as sentences. The limits are set so that finished open-licensed blocks rarely trip them."""
    if any(len(faces[f]) != 16 for f in FACES):
        return []
    notes, round_ = [], ("north", "west", "south", "east")
    others = round_[1:]
    machine = faces["north"] not in [faces[f] for f in others]
    if machine:
        for a, b in zip(round_, round_[1:] + round_[:1]):
            rows = [y for y in range(16) if apart(faces[a][y][-1], faces[b][y][0]) > 40]
            if len(rows) > 10:
                notes.append(f"{a} and {b} don't meet at their corner: {len(rows)} of 16 rows differ. Wrap the body round it")
        front = busy(faces["north"])
        loud = [f for f in others if busy(faces[f]) > max(9.5, .75 * front)]
        if len(loud) > 1:
            notes.append(f"{', '.join(loud)} are about as busy as the front, so no face leads. Make them the plain side")
        plain = faces[min(others, key=lambda f: busy(faces[f]))]
        own = {(x, y) for y in range(16) for x in range(16) if apart(faces["north"][y][x], plain[y][x]) > 16}
        if len(own) < 38:
            notes.append(f"only {len(own) * 100 // 256}% of the front differs from the plain side. Make the opening bigger")
        if on and len(on["north"]) == 16:
            moved = sum((x, y) not in own and apart(faces["north"][y][x], on["north"][y][x]) > 24
                        for y in range(16) for x in range(16))
            if moved > 16:
                notes.append(f"the working front changes {moved} pixels of the plain body. Fine for glow; otherwise keep the body")
    elif all(faces[f] == faces["north"] for f in others):
        far, x, y = standout(faces["north"])
        if far > 12:
            notes.append(f"the spot around ({x}, {y}) stands out and will repeat in a wall. Fine for an ore or a chosen "
                         "pattern; otherwise calm it or spread it")
    return notes


def wall(rows, size):
    return [row * 3 for row in fit(rows, size // 3) * 3]


def slot(img):
    size = 72
    out = [[SLOT] * size for _ in range(size)]
    paste(out, img, (size - len(img[0])) // 2, (size - len(img)) // 2)
    return out


def paste(canvas, img, x, y):
    for dy, row in enumerate(img):
        for dx, p in enumerate(row):
            if p is not None and p[3] >= 128:
                canvas[y + dy][x + dx] = (*p[:3], 255)


def sheet(faces, on=None):
    states = [faces] + ([on] if on else [])
    top = [cube(faces, 112), cube(faces, 112, back=True)] + ([cube(on, 112)] if on else [])
    top += [slot(cube(s, 28)) for s in states]
    walls = []
    for s in states:
        for f in ("north", "west", "south", "east", "up"):
            if s[f] not in walls:
                walls.append(s[f])
    low = [net(faces, 96)]
    columns = [walls[i:i + 2] for i in range(0, len(walls), 2)]

    def width(images):
        return sum(len(i[0]) + GAP for i in images)

    tile, small = 144, 48
    top_h = max(map(len, top))
    w = GAP + max(width(top), width(low) + len(columns) * (tile + small + 2 * GAP))
    h = GAP + top_h + GAP + max(len(low[0]), 2 * tile + GAP) + GAP
    canvas = [[BACKGROUND] * w for _ in range(h)]
    x = GAP
    for img in top:
        paste(canvas, img, x, GAP)
        x += len(img[0]) + GAP
    x, y = GAP, GAP + top_h + GAP
    paste(canvas, low[0], x, y)
    x += width(low)
    for column in columns:
        for i, rows in enumerate(column):
            paste(canvas, wall(rows, tile), x, y + i * (tile + GAP))
            paste(canvas, wall(rows, small), x + tile + GAP, y + i * (tile + GAP))
        x += tile + small + 2 * GAP
    return canvas


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    named, active, out = [], [], None
    target = named
    it = iter(args)
    for a in it:
        if a == "--on":
            target = active
        elif a == "--out":
            out = next(it, None)
        else:
            target.append(a)
    try:
        if not out:
            raise BlockError("give the sheet a file name with --out")
        if len(named) == 1 and pathlib.Path(named[0]).is_dir():
            active = active or from_folder(named[0], "_on")
            named = from_folder(named[0])
        faces = load(named)
        working = load(active, faces) if active else None
        picture = sheet(faces, working)
    except BlockError as e:
        print(f"ERR  {e}", file=sys.stderr)
        return 2
    write_png(out, picture)
    print(f"{out}: cube front and back{', working' if active else ''}, slot | unfolded N W S E, walls")
    for note in look(faces, working):
        print(f"LOOK {note}")
    print("busy: " + ", ".join(f"{f} {busy(faces[f]):.1f}" for f in ("north", "west", "south", "east", "up", "down")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
