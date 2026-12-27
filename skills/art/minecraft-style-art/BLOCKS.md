# Blocks

How to draw a cube block that looks good in a world: machines, natural ground, and building blocks. Learned by looking at open-licensed block art ([credits](examples/CREDITS.md)) as whole cubes and walls. Where a style file disagrees about layout, follow this page; take the palette, light and state overlays from the style file.

**Look first.** Open [`examples/machines.png`](examples/machines.png) for a machine or [`examples/materials.png`](examples/materials.png) for anything else, and say in one sentence each what the two blocks nearest to yours do. They show the level to reach. Draw your own pixels from an empty grid.

**Cube or model?** Draw a cube when the thing is a solid box or a pile of material. Legs, a basin, an arm or an open frame need a real [model](SKILL.md#block-and-item-models): shading can paint a shallow recess, but not a hole you look into from the side.

## Machines and devices

A good machine is a **plain, well-made box with one interesting face**. Work in this order; the plain box comes first because it covers most of what players see.

1. **Choose two body materials and one opening.** Write: "a [material] body on a [material] base, and through the [opening] you see [one thing]". The one thing is what the machine works with (fire, a screen, rollers, a blade), at the size of the opening. Leave the other parts of the real machine out.
2. **Draw the plain side.** Give each material a large area: half and half, or a cap of 3–4 rows over a body. They meet at a seam on a fixed row. The outermost pixel is one step darker or lighter than its own material, so the body colour reaches every edge of the cube. Near-black there turns the block into a cage.
3. **Judge the empty box.** Use the plain side for all four sides, add the top and underside, and preview it. If this block wouldn't look good in a wall, change the materials or the surface now; a mechanism won't rescue it.
4. **Open the front.** One dark shape, 9–14 pixels wide and 7–14 tall with its rim, so a quarter to three quarters of the face. Its rim is a lit line or a frame of the base material. What's inside is cut off by that rim, as if the machine went on behind the wall, and in the idle state is darker than the body. Small parts (buttons, a vent, a lamp) sit in one group.
5. **Keep the other sides quiet.** Copy the plain side. At most, add a vent, a hatch, or the same opening on the back. The seam meets itself at all four corners; it may step up or down in the middle of a side.
6. **Top and underside.** The top is seen most, from above: the cap material with a slightly raised border, plus one hole or grid only if something goes in there. The underside is a dark plate.
7. **Working state.** Copy the finished front and change only the opening, its rim where the light falls, and one group of lamps. The idle face still has to look finished without it.

## Surface

A flat fill looks like plastic, and random speckle looks like noise. Between them:

- Lay the middle tone, then patches of 2–6 pixels one close step lighter or darker, about 3–6 points apart in HSV value (0–100, as the checker prints it). The patches follow the material: level for stone, along the grain for wood, diagonal and faint for polished metal.
- Keep strong steps for something real: a seam, an edge, a gap, a crack.
- One light for the whole block: upper-left edges lighter, lower-right edges darker, on every side. The game dims the sides by itself.

## Natural blocks

The wall matters more than the tile. Start with the material's own mark, spread it unevenly, and let some marks run off one edge and return on the opposite one.

| Block | Its mark |
|---|---|
| Stone | Level streaks, 2–6 long and 1 tall, in 3–4 close tones; a few darker ones, longer |
| Cobble, rubble | Lumps 3–6 pixels across, each with a lit upper-left edge and a dark lower-right gap; no two the same size |
| Soil, sand, snow | Almost flat. Small soft clumps, or a few long shallow slopes one step darker; very few light crumbs |
| Ore | The plain host stone with one uneven cluster, about 10–12 pixels across: 3–6 chunks of clearly different size, each with a lit and a dark side, and a thin shadow on the stone below |
| Crystal, ice | Straight planes or parallel glints at one angle, with abrupt tone changes |
| Bark | Upright streaks grouped into 3–4 ridges of different width with dark grooves; the log's end shows rings inside a bark rim |
| Leaves | Clumps with a lit upper-left and dark or clear gaps between them |
| Grass or moss over a block | A ragged lower edge, 2–5 pixels deep, with a shadow line under it on the ground material |

A living or strange block (fungus, coral, a hive) follows the same rule: pick one mark, vary its size, and group it with calm areas between. Even spacing looks like wallpaper.

## Building and decorative blocks

Here a visible grid is part of the design, so make it deliberate.

- **Bricks:** 2–4 courses, each shifted by half a brick, with bricks running across the tile's edge. Each brick gets a lit top or left line and a dark bottom or right one. Vary the brick faces by one step, and leave them quieter than the joints.
- **Planks:** 4 boards of 4 rows, a dark line under each, and ends that don't line up.
- **Tiles, pavers, metal blocks:** a 1-pixel lit line along the top and left and a dark one along the bottom and right, with an almost plain face. A metal block may add one soft diagonal sheen.
- **Gem blocks:** 4–8 large flat facets, each clearly a different tone.
- **Carved blocks:** one motif that fills the tile, with cuts 1–2 pixels wide. A cut *into* the surface is dark on its upper-left side and lit on its lower-right; a raised shape is the reverse.
- **Lamps:** the bright part is large and uneven, brightest away from the rim, inside a thin dark holder. Unlit, the same shapes stay visible in dull tones.
- **Pillars:** the side lines run straight off the top and bottom edges, and the end face has a border that matches them.

A set (plain, bricks, carved, pillar) shares one palette and one edge treatment.

## Look at the whole block

Write the faces as text rows for [`draw_grid.py`](DRAW-GRID.md), all sides from the same body rows, then preview the folder it writes. Name the files after the faces, and a working face `front_on.png`.

```
python scripts/preview_block.py side=side.png front=front.png top=top.png bottom=bottom.png --on front=front_on.png --out sheet.png
python scripts/preview_block.py <folder with side.png, front.png, front_on.png, top.png ...> --out sheet.png
python scripts/preview_block.py all=stone.png --out sheet.png
```

The sheet shows the cube from the front and the back, the working state, slot size, the unfolded sides, and walls near and far. The script also prints how busy each face is (the mean tone step between neighbouring pixels). Usual values in the open art:

| Face | Usual | Seldom above |
|---|---|---|
| Machine side, back, top | 3–7 | 9 |
| Machine front | 7–14 | 17 |
| Stone, soil, sand | 2–5 | 8 |
| Bricks, tiles, planks | 3–8 | 12 |
| Ore, metal and gem blocks | 7–13 | 17 |

These numbers find a side that shouts; they can't tell you a block looks good. A quiet block can still be dull.

| You see on the sheet | Change |
|---|---|
| Four sides that each want attention | Keep the best one; make the rest the plain side |
| A small window lost in a frame inside a frame | One rim, and a bigger opening |
| A dark lump at slot size | Lighten the body material; keep near-black for the opening |
| A cage of dark lines along the cube's edges | Bring the body colour out to the edge |
| Stripes stacked from top to bottom | Merge them into two materials |
| Clean but like plastic or a diagram | Surface patches in close tones; fewer straight lines |
| Rows, columns or one spot repeating in the wall | Move marks across the tile's edge, vary their sizes, calm the loudest |
| You need the name to know what it is | Make the one thing in the opening bigger and plainer |

## Done

Keep each round's sheet, compare the new one with the last at the same size, and carry on from the better one. Finished when, looking at the final sheet:

- [ ] Someone who doesn't know the name could say what it is or what it's made of, from the small slot picture alone.
- [ ] Beside the nearest example block it looks equally solid and equally calm. If it doesn't, name the difference and fix that.
- [ ] Machines: the empty box looks good on its own, exactly one face leads, and the seam meets at all four corners.
- [ ] Natural blocks: the small wall shows neither a grid nor a repeating spot. Ores are the exception.
- [ ] Building blocks: the pattern the wall makes where blocks meet is one you chose.
- [ ] `check_texture.py --kind block` has no ERR, and each WARN is fixed or explained.
