"""Build the six faces of a cube machine from one small file: the body from materials and a layout, the rest from patches.

    python scripts/machine_block.py machine.json --out <folder>     # north.png ... down.png, <face>_on.png, sheet.png
    python scripts/machine_block.py a.json b.json c.json --out compare.png   # several versions side by side, to pick from
    python scripts/machine_block.py --list                          # the materials and layouts, with their colours

machine.json:
    {"body": {"layout": "split", "upper": "steel", "lower": "iron", "seam": 12, "edge": "dark", "rivets": true},
     "palette": {"K": "#141518", "O": "#e8862c"},
     "patches": {"front": {"at": [3, 2], "grid": ["KKKK", "KOOK"]},
                 "front_on": {"at": [3, 2], "grid": ["KKKK", "KYYK"]}}}

The body gives every side the same seam and surface, so corners always meet, and a closed lid. "band": "brass" adds a line of
a third material above the seam. A patch is a block of text rows laid on one
face with its top left pixel at [x, y]; "." leaves the body showing. Patch names: front, back, left, right (as you face
the front), sides (left and right), top, bottom, around (all four sides), all; add _on for the working state, which starts from the finished idle face.

A face with several parts reads better as "layers" instead of patches: {"layers": {"front": [layer, layer, ...]}}, with the
same face names. Each layer can have its own mask, opacity, recolour, gradient and shade, and a layer that draws nothing
applies them to everything under it. face_layers.py describes them all.

Codes in a grid: your own palette, plus the body's colours, so parts can be made of the same stuff. a b c d e are the
upper material from dark to light (g and f are half a step darker and lighter than its middle, c), A B C D E and G F the
lower one, and v w x y z the band's. If your palette uses one of these letters, yours wins in the patches. A material can also be a list of
five colours of your own, dark to light: "upper": ["#...", "#...", "#...", "#...", "#..."] with "surface": "metal".
Standard library only.
"""
import json
import pathlib
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ in the skill folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_texture import write_png  # noqa: E402
from block_styles import credit  # noqa: E402
from face_layers import LayerError, Stack, surfaces  # noqa: E402
from preview_block import BACKGROUND, FACES, GAP, busy, cube, look, paste, sheet, slot  # noqa: E402

# Five steps, dark to light, and the surface each is drawn with. The middle step fills most of the area.
MATERIALS = {
    "pale steel": ("metal", "#7f8b92 #a3aeb3 #c3cbcd #d6dcdb #e9ece8"),
    "steel": ("metal", "#454c55 #626b74 #7f8990 #99a3a7 #b9c1c1"),
    "iron": ("metal", "#25272d #383b43 #4b4f58 #61666f #7d838a"),
    "copper": ("plates", "#5f2f22 #8a4830 #b0623f #c97c54 #e09f75"),
    "aged copper": ("plates", "#28483f #37665a #4b8472 #66a08a #8abda3"),
    "bronze": ("metal", "#4a3420 #6b4c2b #8b683b #a88550 #c6a670"),
    "brass": ("metal", "#5f421a #8a6326 #b38736 #d2a94f #edcf80"),
    "cream enamel": ("enamel", "#8a7d68 #b3a68c #d2c7ac #e0d7bf #efe9d6"),
    "red enamel": ("enamel", "#4b191c #6d2526 #8e3430 #a8483d #c36750"),
    "blue enamel": ("enamel", "#1f2f48 #2d4666 #3f6085 #567c9f #7a9fbb"),
    "green enamel": ("enamel", "#20382e #2f5242 #437059 #5c8b71 #80a98d"),
    "stone": ("stone", "#46464a #5e5e62 #757578 #88888a #a0a0a0"),
    "deep stone": ("stone", "#242429 #35353b #47474e #5a5a61 #717177"),
    "fired brick": ("bricks", "#54291f #7a3c2c #97513c #ab674f #c38770"),
    "oak planks": ("planks", "#58401f #7d5e32 #a07d47 #b59158 #cbab74"),
    "dark planks": ("planks", "#24170e #382516 #4d3521 #60452d #785a3e"),
}
# Tone steps over the middle colour: o and x are half a step lighter and darker, for the surface itself; - is a full step
# darker, for joints and cracks. Patches follow the material and tile in both directions.
SURFACES = {
    "metal": """................
...oooo.........
..oooo......xx..
................
..........ooo...
.xxx............
................
......ooooo.....
.......ooo......
................
oo...........xxx
o............xx.
.....xx.........
.........ooo....
................
................""",
    "enamel": """................
.ooo............
..............oo
................
.........xx.....
................
................
.....oo.........
................
...............x
xx..............
................
...........oo...
................
....xx..........
................""",
    "stone": """....ooo.........
.xx.......xx....
.......oo.....xx
ooo..........o..
.....----....oo.
................
..oo.......xxx..
x........oo.....
xxx..oo......ooo
........xx......
....o.......xx..
.xx..ooo........
...........oo...
o....----......o
......o.....xx..
..xx......oo....""",
    "plates": """ooooooo-oooooooo
.......-........
....o..-.....o..
.xx..o.-..o.....
..x....-.......x
.......-..xx....
.......-........
----------------
ooo-oooooooooooo
...-............
...-...o......o.
.o.-......xx.o..
...-..o.........
x..-........o...
...-............
----------------""",
    "bricks": """oooooo-ooooooo-o
......-..o....-.
..o...-.......-.
----------------
oo-ooooooo-ooooo
..-.......-...o.
..-..o....-.....
----------------
oooooo-ooooooo-o
...o..-.......-.
......-....o..-.
----------------
oo-ooooooo-ooooo
..-....o..-.....
..-.......-..o..
----------------""",
    "planks": """oooo..oooooo..oo
......x....o....
..o.........xx..
----------------
..oooooo..oooooo
.x.......o......
.....xx.....o...
----------------
ooo..ooooooo..oo
....o.....xx....
.......o........
----------------
ooooo..oooooo..o
..........o.....
.xx...........o.
----------------""",
}
LAYOUTS = {
    "split": "upper body over a base of the lower material; the seam row is where the base starts (default 12: a 75/25 split)",
    "cap": "a cap of the upper material, 3-4 rows, over a body of the lower one (seam default 4)",
    "plain": "one material all over, the upper one, on a one-row foot of the lower one",
    "posts": "corner posts, top rail and base rail of the lower material round panels of the upper one",
    "stepped": "split, with the seam climbing 3 rows toward the back on both sides",
}
SIDES = ("north", "west", "south", "east")
UPPER, LOWER, BAND = "abcde", "ABCDE", "vwxyz"          # dark to light
HALF = {UPPER: "gf", LOWER: "GF"}                        # half a step darker and lighter than the middle
TARGETS = {"all": ("north", "west", "south", "east", "up", "down"), "around": SIDES,     # these two go under the rest
           "front": ("north",), "back": ("south",), "left": ("east",), "right": ("west",), "sides": ("east", "west"),
           "top": ("up",), "bottom": ("down",)}


class MachineError(LayerError):
    pass


def material(spec, surface=None):
    if isinstance(spec, list):
        if len(spec) != 5:
            raise MachineError(f"a material of your own needs five colours, dark to light, not {len(spec)}")
        ramp, own = spec, "metal"
    elif spec in MATERIALS:
        own, ramp = MATERIALS[spec][0], MATERIALS[spec][1].split()
    else:
        raise MachineError(f"unknown material {spec!r}; use a list of five colours or one of: {', '.join(MATERIALS)}")
    name = surface or own
    if name not in SURFACES:
        raise MachineError(f"unknown surface {name!r}; one of: {', '.join(SURFACES)}")
    return [colour(c) for c in ramp], SURFACES[name].split("\n")


def colour(text):
    digits = str(text).lstrip("#")
    try:
        if len(digits) != 6:
            raise ValueError
        return tuple(bytes.fromhex(digits)) + (255,)
    except ValueError:
        raise MachineError(f"colour {text!r} isn't #rrggbb")


def between(p, q):
    return tuple((a + b) // 2 for a, b in zip(p, q))


def tone(codes, mark):
    """The code for a surface mark, or for a step of -2 to 2 from the middle colour."""
    if isinstance(mark, int):
        return codes[2 + mark]
    return {"x": HALF[codes][0], "o": HALF[codes][1], "-": codes[1]}.get(mark, codes[2])


def seam_rows(body, side):
    """The row where the lower material starts, for each of the 16 columns of a side."""
    layout, seam = body["layout"], body["seam"]
    if layout == "stepped" and side != "north":
        if side == "south":
            return [seam - 3] * 16
        climb = [seam] * 7 + [seam - 1, seam - 2] + [seam - 3] * 7
        return climb if side == "west" else climb[::-1]    # west's left edge meets the front, east's right edge does
    return [seam] * 16


def draw_side(body, side):
    """One side as rows of codes: a-e upper, A-E lower, v-z band."""
    seams = seam_rows(body, side)
    edge = {"dark": -1, "light": 1, "none": 0}[body["edge"]]
    grid = []
    for y in range(16):
        row = []
        for x in range(16):
            seam = seams[x]
            low = y >= seam
            post = body["layout"] == "posts" and (x in (0, 1, 14, 15) or y < 2)
            step = body["surface"][low or post][(y - (seam if low else 0)) % 16][x]
            if x in (0, 15):
                step = edge
            if y == 0:
                step = 1 if x not in (0, 15) or edge > 0 else 0
            if y == 15:
                step = -1
            if not (low or post) and y == seam - 1:
                step = -1                                   # shadow where the upper body ends
            if low and y == seam and body["layout"] != "plain":
                step = 1                                    # lit lip of the base
            if post and not low:
                step = 0 if x in (0, 15) or y == 0 else 1 if x == 1 else -1
            if not (low or post) and body["layout"] == "posts" and (y == 2 or x == 2):
                step = -1                                   # the panel sits behind its posts
            code = tone(LOWER if low or post else UPPER, step)
            if body["rivets"] and x in (2, 13) and y == 2 and code in UPPER + HALF[UPPER]:
                code = UPPER[1]
            if body["band"] and y == seam - 1:
                code = BAND[3 if x % 16 not in (0, 15) else 2]
            row.append(code)
        grid.append(row)
    return grid


def draw_end(body, top):
    use_lower = not top or body["layout"] == "posts"
    codes = LOWER if use_lower else UPPER
    surface = body["surface"][use_lower]
    grid = []
    for y in range(16):
        row = []
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            step = surface[y][x]
            if top and body["layout"] == "posts" and ring >= 2:
                row.append(tone(UPPER, -1 if ring == 2 and (x == 2 or y == 2) else body["surface"][0][y][x]))
                continue
            if ring == 0:
                step = {"dark": -1, "light": 1, "none": 0}[body["edge"]] if top else 0    # one plain rim, closed lid
            elif not top:
                step = -2 if ring == 2 and (x == 2 or y == 2) else -1
            if top and body["rivets"] and x in (2, 13) and y in (2, 13):
                step = -1
            row.append(tone(codes, step))
        grid.append(row)
    return grid


def read_body(spec):
    body = {"layout": "split", "edge": "dark", "band": None, "rivets": False, **spec}
    if body["layout"] not in LAYOUTS:
        raise MachineError(f"unknown layout {body['layout']!r}; one of: {', '.join(LAYOUTS)}")
    if body["edge"] not in ("dark", "light", "none"):
        raise MachineError(f"unknown edge {body['edge']!r}; one of: dark, light, none")
    for part in ("upper", "lower"):
        if part not in body:
            raise MachineError(f"the body needs a material for {part!r}")
    seam = body.setdefault("seam", {"cap": 4, "plain": 15, "posts": 12}.get(body["layout"], 12))
    if not isinstance(seam, int) or not 3 <= seam <= 15:
        raise MachineError(f"seam {seam!r} has to be a row from 3 to 15")
    upper, lower = (material(body[p], body.get("surface") if isinstance(body[p], list) else None) for p in ("upper", "lower"))
    body["surface"] = (upper[1], lower[1])
    body["codes"] = {**dict(zip(UPPER, upper[0])), **dict(zip(LOWER, lower[0]))}
    for codes, (ramp, _) in ((UPPER, upper), (LOWER, lower)):
        body["codes"].update(zip(HALF[codes], (between(ramp[1], ramp[2]), between(ramp[3], ramp[2]))))
    if body["band"]:
        body["codes"].update(zip(BAND, material(body["band"])[0]))
    return body


def lay(face, patch, codes, name):
    grid, (px, py) = patch.get("grid", []), patch.get("at", (0, 0))
    problems = []
    out = [list(r) for r in face]
    for y, line in enumerate(grid):
        for x, c in enumerate(line):
            if c == ".":
                continue
            if c not in codes:
                problems.append(f"{name}: unknown code {c!r} at row {y}, column {x}")
            elif not (0 <= px + x < 16 and 0 <= py + y < 16):
                problems.append(f"{name}: row {y}, column {x} falls outside the face")
            else:
                out[py + y][px + x] = codes[c]
    if problems:
        raise MachineError("\n".join(problems[:12]))
    return out


def build(data):
    """Return {face name: rows of pixels}, working faces as <face>_on."""
    body = read_body(data.get("body", {}))
    codes = dict(body["codes"])
    for c, text in data.get("palette", {}).items():
        if len(c) != 1 or c == ".":
            raise MachineError(f"palette code {c!r} has to be one character, and not a dot")
        codes[c] = colour(text)
    faces = {s: draw_side(body, s) for s in SIDES}
    faces.update(up=draw_end(body, True), down=draw_end(body, False))
    faces = {f: [[body["codes"][c] for c in row] for row in g] for f, g in faces.items()}
    patches = data.get("patches", {})
    known = [n + s for n in TARGETS for s in ("", "_on")]
    for name in patches:
        if name not in known:
            raise MachineError(f"unknown patch {name!r}; one of: {', '.join(TARGETS)}, or one of these with _on")
    for name, targets in TARGETS.items():
        if name in patches:
            for f in targets:
                faces[f] = lay(faces[f], patches[name], codes, name)
    for name, targets in TARGETS.items():
        if name + "_on" in patches:
            for f in targets:
                faces[f + "_on"] = lay(faces[f], patches[name + "_on"], codes, name + "_on")
    lay_layers(faces, data.get("layers", {}), patches, codes, known_steps(body["codes"]))
    return faces


def known_steps(codes):
    """The place, 0 to 4, of every colour of this body and of the listed materials; half steps for g, f, G and F."""
    steps = {}
    for letters in (UPPER, LOWER, BAND):
        for i, c in enumerate(letters + HALF.get(letters, "")):
            if c in codes:
                steps.setdefault(codes[c], i if i < 5 else i - 3.5)
    for _, ramp in MATERIALS.values():
        for i, text in enumerate(ramp.split()):
            steps.setdefault(colour(text), i)
    return steps


def lay_layers(faces, stacks, patches, codes, steps):
    """Lay each face's layers over its body, and add <face>_on when a layer belongs to one state only."""
    for name in stacks:
        if name not in TARGETS:
            raise MachineError(f"unknown face {name!r} in layers; one of: {', '.join(TARGETS)}")
    patched = {f: n for n in patches for f in TARGETS[n[:-3] if n.endswith("_on") else n]}

    def pick(text):
        if not isinstance(text, str):
            return None
        return codes.get(text) or (colour(text) if text.startswith("#") else None)

    working = {}
    for name, targets in TARGETS.items():
        if name not in stacks:
            continue
        stack = Stack(stacks[name], name, pick, lambda spec: material(spec)[0], steps)
        for f in targets:
            if f in patched:
                raise MachineError(f"{name} has layers, and the patch {patched[f]!r} draws on the same face; make the patch a layer")
            if stack.has_states or f in working:
                working[f] = stack.compose(working.get(f, faces[f]), "on")
            faces[f] = stack.compose(faces[f], "idle")
    faces.update({f + "_on": rows for f, rows in working.items()})


def split_states(built):
    faces = {f: built[f] for f in FACES}
    on = {f: built.get(f + "_on", built[f]) for f in FACES} if any(f.endswith("_on") for f in built) else None
    return faces, on


def compare(machines):
    """One column per machine: the front, the front working, and both at slot size."""
    half, column = 90, 2 * 90 + 2 * GAP
    tall = len(cube(machines[0][0], half))
    canvas = [[BACKGROUND] * (GAP + column * len(machines)) for _ in range(2 * tall + 72 + 4 * GAP)]
    for i, (faces, on) in enumerate(machines):
        x = GAP + i * column
        for k, state in enumerate((faces, on)):
            if state:
                paste(canvas, cube(state, half), x, GAP + k * (tall + GAP))
                paste(canvas, slot(cube(state, 28)), x + k * (72 + GAP), 3 * GAP + 2 * tall)
    return canvas


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args == ["--list"]:
        for name, (surface, ramp) in MATERIALS.items():
            print(f"{name:14} {surface:8} {ramp}")
        print("\nlayouts")
        for name, text in LAYOUTS.items():
            print(f"{name:14} {text}")
        return 0
    if "--out" not in args or args.index("--out") + 1 == len(args) or len(args) < 3:
        print(__doc__)
        return 0 if args[:1] in (["-h"], ["--help"]) else 2
    at = args.index("--out")
    out, files = pathlib.Path(args[at + 1]), args[:at] + args[at + 2:]
    machines, notes = [], []
    for name in files:
        try:
            data = json.loads(pathlib.Path(name).read_text(encoding="utf-8"))
            machines.append(build(data))
            taken = [c for c in data.get("palette", {}) if c in UPPER + LOWER + "gfGF" + (BAND if data["body"].get("band") else "")]
            if taken:
                notes.append(f"{name}: your palette replaces the body's own {', '.join(taken)} in grids; use other letters if you didn't mean to")
            notes += [credit(k) for k in surfaces(data) if credit(k) and credit(k) not in notes]
        except (OSError, ValueError, LayerError) as e:
            print(f"ERR  {name}: {e}", file=sys.stderr)
            return 2
    for note in notes:
        print(f"NOTE {note}")
    if len(machines) > 1:
        write_png(out, compare([split_states(m) for m in machines]))
        print(f"{out}: left to right {', '.join(files)}; idle, working, slots")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in machines[0].items():
        write_png(out / f"{name}.png", rows)
    faces, on = split_states(machines[0])
    write_png(out / "sheet.png", sheet(faces, on))
    print(f"{out}: {', '.join(machines[0])}, and sheet.png to look at")
    for f in FACES:
        if f + "_on" not in machines[0] and (out / f"{f}_on.png").exists():
            print(f"NOTE {f}_on.png is from an earlier run; {files[0]} no longer makes it")
    for note in look(faces, on):
        print(f"LOOK {note}")
    print("busy: " + ", ".join(f"{f} {busy(faces[f]):.1f}" for f in FACES))
    return 0


if __name__ == "__main__":
    sys.exit(main())
