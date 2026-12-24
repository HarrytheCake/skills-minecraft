# Drawing on the grid with `draw_grid.py`

Write each sprite as a palette and one text row per pixel row, then let [`scripts/draw_grid.py`](scripts/draw_grid.py) check it, write the PNG and previews, and report symmetry and stray pixels. You place every pixel yourself, so the result stays on the native grid. Edit the rows and run again.

## Format

```json
{
  "palette": {"K": "#3b1f12", "D": "#7a2a1c", "R": "#c8402c", "L": "#f07a4a",
              "B": "#4a2e1a", "S": "#7d5531", "G": "#5f9e3a"},
  "ramps": ["KDRL", "BS"],
  "sprites": {
    "red_fruit": {"grid": [
      "................",
      "........S.......",
      "........SGG.....",
      ".....KKKBKK.....",
      "....KRLLRRDK....",
      "...KRLLRRRRDK...",
      "..KRLLRRRRRRDK..",
      "..KRLRRRRRRRDK..",
      "..KRRRRRRRRRDK..",
      "..KRRRRRRRRDDK..",
      "..KDRRRRRRDDDK..",
      "...KDRRRRDDDK...",
      "....KDDDDDDK....",
      ".....KKKKKK.....",
      "................",
      "................"
    ]}
  }
}
```

- **Grid:** N rows of exactly N characters, one per pixel; `.` is transparent. Textures are square (16×16 vanilla; 32 or 64 for HD packs).
- **Palette:** one character per colour, `#rrggbb` (or `#rrggbbaa`, though vanilla items use only clear or solid pixels). Pick codes that say the role, such as `K` for the darkest step and `L` for a highlight, rather than digits.
- **Ramps** (optional): each string lists the codes of one colour ramp from dark to light. In the example, the fruit body and stem are separate ramps, and the leaf `G` is in neither ramp, so it forms its own. The script notes a ramp that isn't dark to light.
- **Several sprites:** a top-level `palette` and `ramps` apply to every sprite. A sprite's own `palette` adds or overrides codes; its own `ramps` replaces the shared list. Sprite names become file names: use lowercase letters, digits, `_`, `.` and `-`.

## Mirror

`"mirror"` in a sprite fills its clear pixels from the other half, so you draw a matching shape once: `"vertical"` (left and right halves), `"rising"` (across the lower-left to upper-right diagonal, the way tools lie) or `"falling"` (the other diagonal). A pixel you drew on both halves keeps its own colour, so shade the second half by writing over it. A hole has to be clear on both halves.

## Problems

The script lists every problem with its position (row length, unknown code, bad colour, not square, ramp code missing). If there is any problem, it writes nothing.

## Run

```
python scripts/draw_grid.py sprites.json --out <textures folder>    # previews go to <textures folder>-preview
python scripts/check_texture.py <textures folder> --kind item
```

Open `slots.png` in the preview folder first: every sprite at 64 px inventory size on slot grey, the first view from [Item direction](ITEM-DIRECTION.md). `silhouettes.png` is the same sheet in one flat colour: can you still tell what each sprite is? Then use `<name>.x8.png` to find pixels by coordinate.

Output for the example after two pixels were added by mistake, a leaf-green `G` in the fruit body and an `R` floating below it:

```
sprite red_fruit 16x16 -> out/red_fruit.png
     colours   7 used
     symmetry  vertical axis x = 7.5: silhouette 95.6%, exact colour 60.2% (of 113 occupied pixels)
     strays    2 (exact, from ramps): (9,8) 'G' #5f9e3a off-ramp, (2,14) 'R' #c8402c detached
```

- **Symmetry:** this line reports the vertical mirror axis that maps the most occupied pixels (alpha ≥ 128) onto other occupied pixels. Pixels on the axis count, and reflections past the canvas edge miss. *Silhouette* is the share of occupied pixels whose mirror is also occupied. *Exact colour* is the share whose mirror also has the same RGB. An axis of `x = 7.5` lies between columns 7 and 8; `x = 8` runs through column 8. Use the line to check a design that is meant to be symmetrical, such as a front-facing cell or potion. A low exact-colour share is normal, because light from the top-left breaks colour symmetry. Side views are asymmetric on purpose; ignore the line for them. When a diagonal axis fits the silhouette better than the vertical one, a second line gives both diagonals, for example `symmetry  diagonal axes: rising 91.2%, falling 64.0%`. For a tool that lies from lower left to upper right, *rising* compares its two long sides.
- **Slot:** this line appears when outermost pixels are close to the slot grey `#8b8b8b`, and lists them. The shape fades into the slot there. 94% of vanilla 1.21.1 items have no such pixel.
- **Strays:** these are listed as (x, y) from the top-left, with the code, colour and reason. See *Stray pixel* under [Diagnose](SKILL.md#3-diagnose) for the rule. With `ramps`, "same ramp" is exact. Without them, it is estimated from hue, which is all `check_texture.py` can do with a PNG. The estimate flags steps of a strongly hue-shifted ramp (more than 45° apart). If `check_texture.py` lists a stray that `draw_grid.py` doesn't when ramps are named, trust `draw_grid.py`.

## Stray rule as the scripts apply it

A pixel is checked if it differs from each of its opaque 4-neighbours. If it touches the sprite only at corners, the diagonal neighbours count instead. A checked pixel is **off-ramp** if its colour shares a ramp with none of the 8 pixels around it. A glint or shading step of the colour beside it is fine. A pixel with no opaque pixel among its 8 neighbours is **detached**. A pixel that touches the sprite only at a corner is attached, because vanilla draws diagonal lines that way. The scripts report strays but never fail on them.
