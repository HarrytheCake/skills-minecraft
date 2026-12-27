"""Layers and masks for one face of a machine_block.py file. Not a command: machine_block.py reads "layers" with it.

    "layers": {"front": [
        {"name": "hole",  "fill": "K", "at": [3, 5], "size": [10, 5]},
        {"name": "ore",   "when": "on", "at": [3, 6], "grid": ["..UUU..", ".UUDUU."], "mask": {"layer": "hole"}},
        {"name": "frame", "at": [2, 4], "grid": ["444444444444", "4..........4"], "recolor": "brass"},
        {"name": "shadow", "shade": -40, "mask": [{"layer": "hole"}, {"layer": "frame", "shift": [0, 1]}]}]}

The list runs from the bottom layer to the top one, over the finished body. A layer that draws has either
  grid      text rows, "." for nothing, with "at" as its top left pixel
  fill      one colour, over "at" and "size", or the whole face without them
and its effects change only its own pixels. A layer that draws nothing is a mask layer: its effects change everything
under it. Effects, in the order they are applied:
  recolor   a material, or five colours dark to light, laid on by brightness; or {"K": "O"} to swap single colours
  gradient  {"from": -30, "to": 20, "toward": "down", "steps": 3}. Numbers darken or lighten in percent; two colours paint
  shade     one number, -100 (black) to 100 (white)
  cut       true, on a mask layer only: show the bare body again
Every layer can also have
  mask      where it may work: {"at": [x, y], "size": [w, h]}, {"at": [x, y], "grid": ["##55"]} with # for full, "." for
            nothing and 1-9 for tenths, or {"layer": "name"} for another layer's shape. "shift": [x, y] moves it and
            "invert": true turns it round. A list of masks keeps only what all of them allow.
  opacity   0 to 1. The game's block stays solid; this lets the layers under it show through.
  when      "on" or "idle", to leave the layer out of the other state
Colours are the file's codes or "#rrggbb". Standard library only.
"""
SIZE = 16
DRAW, EFFECTS = ("grid", "fill"), ("recolor", "gradient", "shade", "cut")
KEYS = {"name", "at", "size", "mask", "opacity", "when", *DRAW, *EFFECTS}
TOWARD = ("down", "up", "right", "left")


class LayerError(Exception):
    pass


def number(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise LayerError(f"{what} has to be a number from {low} to {high}, not {value!r}")
    return value


def pair(value, what):
    if not (isinstance(value, (list, tuple)) and len(value) == 2 and all(type(v) is int for v in value)):
        raise LayerError(f"{what} has to be two whole numbers, not {value!r}")
    return value


def only(spec, allowed, what):
    if not isinstance(spec, dict):
        raise LayerError(f"{what} has to be an object, not {spec!r}")
    extra = sorted(set(spec) - set(allowed))
    if extra:
        raise LayerError(f"{what}: unknown key {extra[0]!r}; one of: {', '.join(sorted(allowed))}")


def rectangle(spec, what):
    """The pixels of "at" and "size"; the whole face without a size."""
    (x, y), (w, h) = pair(spec.get("at", (0, 0)), what + " at"), pair(spec.get("size", (SIZE, SIZE)), what + " size")
    if "size" not in spec and "at" in spec:
        raise LayerError(f"{what}: 'at' needs a 'size' as well")
    if w < 1 or h < 1 or x < 0 or y < 0 or x + w > SIZE or y + h > SIZE:
        raise LayerError(f"{what}: {w}x{h} at ({x}, {y}) falls outside the face")
    return [(i, j) for j in range(y, y + h) for i in range(x, x + w)]


def cells(spec, what):
    """(x, y, code, row, column) for every mark in a grid that isn't a dot."""
    x, y = pair(spec.get("at", (0, 0)), what + " at")
    rows = spec["grid"]
    if not isinstance(rows, list) or not all(isinstance(r, str) for r in rows):
        raise LayerError(f"{what}: the grid has to be a list of text rows")
    for j, line in enumerate(rows):
        for i, c in enumerate(line):
            if c == ".":
                continue
            if not (0 <= x + i < SIZE and 0 <= y + j < SIZE):
                raise LayerError(f"{what}: row {j}, column {i} falls outside the face")
            yield x + i, y + j, c, j, i


def mix(p, q, part):
    return tuple(round(a + (b - a) * part) for a, b in zip(p[:3], q[:3])) + (255,)


def shaded(p, percent):
    return mix(p, (255, 255, 255) if percent > 0 else (0, 0, 0), abs(percent) / 100)


def light(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]


class Stack:
    """The layers of one face. pick(text) gives a colour, ramp(spec) a material's five colours."""

    def __init__(self, layers, name, pick, ramp):
        if not isinstance(layers, list):
            raise LayerError(f"{name}: layers have to be a list, bottom layer first")
        self.layers, self.pick, self.ramp, self.titles, self.named, self.shapes = layers, pick, ramp, [], {}, {}
        for i, layer in enumerate(layers):
            title = f"{name} layer {i + 1}"
            only(layer, KEYS, title)
            for key in ("name", "when"):
                if not isinstance(layer.get(key, ""), str):
                    raise LayerError(f"{title}: {key!r} has to be text, not {layer[key]!r}")
            if "name" in layer:
                title += f" ({layer['name']})"
                if layer["name"] in self.named:
                    raise LayerError(f"{title}: another layer already has this name")
                self.named[layer["name"]] = i
            self.titles.append(title)
            draws = [k for k in DRAW if k in layer]
            if len(draws) == 2:
                raise LayerError(f"{title}: use a grid or a fill, not both")
            if not draws and not any(k in layer for k in EFFECTS):
                raise LayerError(f"{title} does nothing: give it a grid, a fill or an effect ({', '.join(EFFECTS)})")
            if draws and "cut" in layer:
                raise LayerError(f"{title}: cut is for a mask layer; use this layer's own mask instead")
            if not draws and ("at" in layer or "size" in layer):
                raise LayerError(f"{title}: put 'at' and 'size' inside its mask")
            if "grid" in layer and "size" in layer:
                raise LayerError(f"{title}: a grid brings its own size")
            if layer.get("when", "on") not in ("on", "idle"):
                raise LayerError(f"{title}: 'when' is on or idle, not {layer['when']!r}")
            if layer.get("cut", True) is not True:
                raise LayerError(f"{title}: cut is true or left out")
            number(layer.get("opacity", 1), 0, 1, title + " opacity")
        self.drawn = [self.draw(i) for i in range(len(layers))]
        for i in range(len(layers)):
            self.shape(i, ())

    @property
    def has_states(self):
        return any("when" in layer for layer in self.layers)

    def draw(self, i):
        layer, title = self.layers[i], self.titles[i]
        if "fill" in layer:
            paint = self.colour(layer["fill"], title)
            return {at: paint for at in rectangle(layer, title)}
        if "grid" in layer:
            return {(x, y): self.colour(c, f"{title}: row {j}, column {k}") for x, y, c, j, k in cells(layer, title)}
        return None

    def colour(self, text, what):
        found = self.pick(text)
        if found is None:
            raise LayerError(f"{what}: unknown colour {text!r}")
        return found

    def shape(self, i, asking):
        """Where layer i works and how strongly, before its opacity: {(x, y): 0 to 1}."""
        if i in asking:
            raise LayerError(f"{self.titles[i]}: its mask leads back to itself")
        if i not in self.shapes:
            layer, whole = self.layers[i], [(x, y) for y in range(SIZE) for x in range(SIZE)]
            strength = dict.fromkeys(whole if self.drawn[i] is None else self.drawn[i], 1)
            masks = layer.get("mask", [])
            for mask in masks if isinstance(masks, list) else [masks]:
                allowed = self.mask(mask, self.titles[i] + " mask", asking + (i,))
                strength = {at: s * allowed[at] for at, s in strength.items() if allowed.get(at)}
            self.shapes[i] = strength
        return self.shapes[i]

    def mask(self, spec, title, asking):
        only(spec, ("at", "size", "grid", "layer", "shift", "invert"), title)
        kinds = [k for k in ("size", "grid", "layer") if k in spec]
        if len(kinds) != 1:
            raise LayerError(f"{title}: give it one of size, grid or layer")
        if kinds == ["layer"]:
            if not isinstance(spec["layer"], str) or spec["layer"] not in self.named:
                raise LayerError(f"{title}: no layer is called {spec['layer']!r}")
            if "at" in spec:
                raise LayerError(f"{title}: use 'shift' to move another layer's shape")
            found = self.shape(self.named[spec["layer"]], asking)
        elif kinds == ["size"]:
            found = dict.fromkeys(rectangle(spec, title), 1)
        else:
            found = {}
            for x, y, c, j, k in cells(spec, title):
                if c not in "#123456789":
                    raise LayerError(f"{title}: row {j}, column {k} is {c!r}; use #, 1-9 or a dot")
                found[x, y] = 1 if c == "#" else int(c) / 10
        dx, dy = pair(spec.get("shift", (0, 0)), title + " shift")
        found = {(x + dx, y + dy): s for (x, y), s in found.items()}
        if spec.get("invert"):
            found = {(x, y): 1 - found.get((x, y), 0) for y in range(SIZE) for x in range(SIZE)}
        return found

    def compose(self, face, state):
        """The face with every layer of this state ("idle" or "on") laid over it."""
        out = {(x, y): p for y, row in enumerate(face) for x, p in enumerate(row)}
        bare = dict(out)
        for i, layer in enumerate(self.layers):
            if layer.get("when", state) != state:
                continue
            shape, drawn = self.shapes[i], self.drawn[i]
            pixels = dict(drawn) if drawn is not None else {at: (bare if "cut" in layer else out)[at] for at in shape}
            pixels = self.effects(layer, pixels, self.titles[i])
            for at, strength in shape.items():
                out[at] = mix(out[at], pixels[at], strength * layer.get("opacity", 1))
        return [[out[x, y] for x in range(SIZE)] for y in range(SIZE)]

    def effects(self, layer, pixels, title):
        if "recolor" in layer:
            pixels = self.recolor(layer["recolor"], pixels, title + " recolor")
        if "gradient" in layer:
            pixels = self.gradient(layer["gradient"], pixels, title + " gradient")
        if "shade" in layer:
            percent = number(layer["shade"], -100, 100, title + " shade")
            pixels = {at: shaded(p, percent) for at, p in pixels.items()}
        return pixels

    def recolor(self, spec, pixels, title):
        if isinstance(spec, dict):
            swap = {self.colour(a, title): self.colour(b, title) for a, b in spec.items()}
            return {at: swap.get(p, p) for at, p in pixels.items()}
        ramp, lights = self.ramp(spec), [light(p) for p in pixels.values()]
        low, span = min(lights, default=0), max(lights, default=0) - min(lights, default=0)
        return {at: ramp[round((light(p) - low) / span * 4) if span else 2] for at, p in pixels.items()}

    def gradient(self, spec, pixels, title):
        only(spec, ("from", "to", "toward", "steps"), title)
        toward, steps = spec.get("toward", "down"), spec.get("steps", 3)
        if toward not in TOWARD:
            raise LayerError(f"{title}: toward is one of {', '.join(TOWARD)}, not {toward!r}")
        if type(steps) is not int or not 2 <= steps <= SIZE:
            raise LayerError(f"{title}: steps has to be a whole number from 2 to {SIZE}, not {steps!r}")
        if "from" not in spec or "to" not in spec:
            raise LayerError(f"{title} needs both 'from' and 'to'")
        ends = spec["from"], spec["to"]
        paints = [isinstance(e, str) for e in ends]
        if paints[0] != paints[1]:
            raise LayerError(f"{title}: 'from' and 'to' are two numbers or two colours")
        ends = [self.colour(e, title) if paints[0] else number(e, -100, 100, title) for e in ends]
        axis = toward in ("down", "up")
        places = [at[axis] for at in pixels]
        low, length = min(places, default=0), max(places, default=0) - min(places, default=0) + 1
        out = {}
        for at, p in pixels.items():
            band = (at[axis] - low) * steps // length
            part = band / (steps - 1)
            if toward in ("up", "left"):
                part = 1 - part
            out[at] = mix(*ends, part) if paints[0] else shaded(p, ends[0] + (ends[1] - ends[0]) * part)
        return out
