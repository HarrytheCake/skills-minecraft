# Held items: slanted tools, narrow blades, drawn stages

For swords, staffs, picks, bows and other items drawn corner to corner. Numbers and file formats were read from vanilla 1.20.1, 1.21.1, 1.21.4 and 26.4; the advice comes from weapon sprites drawn with this skill.

## Lay it on the diagonal

A tool usually runs from the grip at the lower left to the head at the upper right. Along it, `x + y` stays the same, so count in diagonals instead of columns:

- **Width** is how many values of `x + y` the part covers. **Length** runs along `x - y`.
- **Gaps:** keep an opening (fork tines, wrench jaws, a ring) at least **two diagonals** wide. One diagonal is a line of pixels touching only at corners, and it closes at 64 px.
- **Matching halves:** draw one half and let `draw_grid.py` fill the other with `"mirror": "rising"` ([DRAW-GRID.md](DRAW-GRID.md#mirror)). Then light the upper-left half and darken the lower-right one, so the shape matches but the shading doesn't.

## Narrow blades

A blade three to five diagonals wide has room for a lit edge, a flat and a shaded edge. Those tones run side by side, and that is the form, not banding. It turns into banding when an extra tone names no plane, or when the same stripes appear on both sides of the middle, so the light has no direction.

`W` glint, `L` light, `M` mid, `D` dark; the blade is four diagonals wide:

```
Reads as a blade          Reads as stripes
........LWD.              ........DLD.
.......LMMD.              .......DLMD.
......LMMD..              ......DLMD..
.....WMMD...              .....DLMD...
....LMMD....              ....DLMD....
...LMMD.....              ...DLMD.....
```

On the left each tone is a plane: lit edge, flat, shaded edge, with a glint in two places. On the right the dark line returns on the lit side, and four thin stripes remain. If a blade looks striped, widen one plane before breaking up the lines: chopping the edges to avoid parallel tones made two sprites worse in our weapon set.

## Items with stages

Bows, crossbows, charging staffs:

1. **Fix the grip.** Choose the pixels the hand holds and keep them identical in every stage. Everything else moves around them.
2. **Move parts, don't redraw them.** Limbs bend, the string and arrow slide back along the diagonal. Between neighbouring vanilla bow stages, 34 to 51 of the 256 pixels change.
3. **Watch it move.** Flip through the stages in order at 64 px. Done = the grip stays still and no part jumps, grows or changes colour by accident.

Then wire the stages up. A model that only names `minecraft:item/bow` as its parent shows vanilla's bow, whatever your textures are called.

| Version | Where the stages are chosen |
|---|---|
| Up to 1.21.3 | `overrides` in `models/item/<id>.json`, on the predicates `pulling` and `pull`. Vanilla: stage 0 at `pulling` 1, stage 1 from `pull` 0.65, stage 2 from 0.9. Vanilla registers these predicates for its own bow, so a mod's bow must register both on the client (`ItemProperties.register`). |
| 1.21.4 and later | `items/<id>.json`: a `condition` on `using_item`, then a `range_dispatch` on `use_duration` with `scale` 0.05 and the same thresholds. No code needed. |

Vanilla's crossbow uses 0.58 and 1.0 instead, with extra states once loaded. Read the current values from the target version's jar.
