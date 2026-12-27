# Blocks

How to draw a cube block that looks good in a world: machines, natural ground, and building blocks. Learned by looking at open-licensed block art ([credits](examples/CREDITS.md)) as whole cubes and walls. Where a style file disagrees about layout, follow this page; take the palette, light and state overlays from the style file. Without a mod to match, use no style file, not even the generic tech one.

**Look first.** Open [`examples/machines.png`](examples/machines.png) for a machine or [`examples/materials.png`](examples/materials.png) for anything else, and say in one sentence each what the two blocks nearest to yours do. They show the level to reach. Draw your own pixels from an empty grid.

**Look at the real thing.** Anything named after a real object (a coffee roaster, a printing press, a loom) starts from pictures of it. Search the web for its parts, and view 5–10 photos whose licence allows reuse; Wikimedia Commons states each one's. Start from a category page such as `Category:Lead-acid batteries`, not from search, which often refuses scripts; wait about 5 seconds between requests, and read an error as an error, not as "no results". Without web access, ask for a picture, or list the parts from memory and say so. Photos give shapes, proportions and materials; never trace or shrink them. Then write down the **two or three parts that every photo shares and a furnace, crate or barrel doesn't have**. A coffee roaster has a funnel on top, a lying drum with a round faceplate, and a wide round tray with a stirring arm in front.

**Cube or model?** If those parts stick out, are round, or are open inside, build a [model](SKILL.md#block-and-item-models) with them as its biggest shapes. Check it first as plain coloured boxes: it should be recognisable before it has a texture. Draw a cube when the thing really is a box (a terminal, an oven, a crate) or a mass of material. Shading can paint a shallow recess, not a basin you look into from the side. If it has to stay a cube, lay the parts that stick out flat on the face where you'd see them, with a shadow at their lower right, and let one run over an edge onto the next face.

**The cover test.** Hide what the block holds or makes: the beans, the ore, the fire. Built-in parts, such as rollers, stay. If the rest could be any furnace, the design isn't there yet. Go back to the parts, not to the contents.

## Machines and devices

For a machine drawn as a cube: a good one is a **plain, well-made box with one interesting face**. Work in this order; the plain box comes first because it covers most of what players see.

1. **Follow the material through the machine.** Say where it goes in, where it is worked and where it comes out, and put each part on the face where you would really see it. In a crusher the rollers lie under the feed, so they show in the top, and the front has the chute. Something placed on top hides that face, so the front should still say something by itself. When no goods pass through, follow what does: the current from a battery's terminals to its cells, the water in a tank.
2. **Choose two body materials and one opening.** Write: "a [material] body on a [material] base, and the [opening] shows [one part of this machine]". Show the part that tells it from other machines (rollers, a blade, a screen), at the size of the opening. Leave the rest of the real machine out. For a machine that many mods have, such as an electric furnace, players already know the form: a plain metal box with a dark mouth, a hood or an oven door, that glows when it works. Follow it, with the works hidden inside, and let the materials and the small status lights make it yours.
3. **Build the empty box** with [`scripts/machine_block.py`](scripts/machine_block.py): one small file gives the materials and layout, and the script draws six matching faces with seam, edges and surface done.

   ```json
   {"body": {"layout": "split", "upper": "pale steel", "lower": "iron", "seam": 12, "rivets": true},
    "palette": {"K": "#101114", "L": "#24272d", "R": "#8a2612", "O": "#d9591a", "Y": "#ffa733"},
    "patches": {"front":    {"at": [3, 3], "grid": ["aaaaaaaaaa", "aKKKKKKKKd", "aKKKKKKKKd", "aKKKKKKKKd",
                                                    "aKKKKKKKKd", "aKLLLLLLKd", "aLLLLLLLLd", "eeeeeeeeee"]},
                "front_on": {"at": [3, 3], "grid": ["aaaaaaaaaa", "aRRRRRRRRd", "aRRRROORRd", "aRROOOORRd",
                                                    "aROOYOOORd", "aROYYYYOOd", "aOYYYYYYOd", "eeeeeeeeee"]}}}
   ```

   Finished machines to start from or learn from: three furnaces with an [open mouth](examples/furnace_mouth.json), [hooded mouth](examples/furnace_hood.json) and [oven door](examples/furnace_door.json), a [crusher](examples/crusher.json) with rollers on top and a chute in front, and a [battery box](examples/battery_box.json) whose straps run from the lid down into the window. `--list` shows the materials and layouts, and the script's own text explains the rest. Write three or four files with different materials, put them in one picture (`machine_block.py a.json b.json c.json --out compare.png`) and pick the best. For a mod of your own, keep one body and change only the openings.
4. **Judge the empty box.** If it wouldn't look good in a wall, change the materials now; a mechanism won't rescue it. A body of about three quarters one material over a quarter of the other, which is also the underside, is a safe start. Drawing it by hand is fine too: let the materials meet at a seam on the same row all the way round, and make the outer pixel one step from its own material.
5. **Open the front**, as the `front` patch. One dark shape, 9–14 pixels wide and 7–14 tall with its rim, so a quarter to three quarters of the face. A door fills the body almost to its edges, with a handle that stands out from the glass. What's inside is cut off by the rim, as if the machine went on behind the wall, and in the idle state is darker than the body. Make the surround uneven, with a heavy lintel or a wide sill: a dark rectangle in an even border with lamps below is a television. A bent line such as a coil or pipe can turn into a letter. Small parts (buttons, a vent, a lamp) sit in one group, usually on the base.
6. **Keep the other sides quiet.** Plain is good; at most a vent, a hatch or a socket, in the body's own colours. The top is a closed lid with one plain rim. Parts that belong on a lid, such as terminals or a plug, may sit on it. Open it only for a machine that is filled from above, with a clean hole that nothing crosses. For a hopper: a 2-pixel rim, four flat sloping planes (two lighter, two darker) and a dark hole about 6 pixels wide.
7. **Working state**, as the `front_on` patch: change only the opening, its rim where the light falls, and the lamps. A status light that is a line stays one unbroken line when lit; a row of dots looks like damage. A mechanism shows work by moving half a step and holding the goods, in a colour clearly unlike its metal; it needs no glow. The idle face still has to look finished without it.

### Layers and masks

When a face has several parts, give each its own layer instead of drawing them all in one patch. Then a frame can change without redrawing the ramp behind it. [The crusher](examples/crusher.json) is built this way: hole, ramp, ore, frame, lamp.

```json
"layers": {"front": [
  {"name": "hole",   "fill": "K", "at": [3, 5], "size": [10, 5]},
  {"name": "ore",    "when": "on", "at": [3, 7], "grid": ["...DUU....", ".DUUUUVDU.", "DUUUVDUUVU"], "mask": {"layer": "hole"}},
  {"name": "frame",  "at": [2, 4], "grid": ["444444444444", "3..........2"], "recolor": "brass"},
  {"name": "shadow", "shade": -40, "mask": [{"layer": "hole"}, {"layer": "frame", "shift": [0, 1]}]}]}
```

- The list runs from bottom to top. `recolor`, `style`, `gradient`, `shade`, `mask` and `opacity` on a layer that draws change that layer only.
- A layer that draws nothing is a mask layer: it changes everything under it, inside its mask. Use one for new paint, dirt toward the ground, a shadow, or `cut` to show the bare body again. It doesn't reach the layers above it, so its place in the list matters.
- Keep to about five layers a face, gradients to 3 or 4 steps, and opacity for a thin film such as dust. Many soft steps blur 16×16 art.
- A mask layer on the body goes under `"around"` (all four sides) or `"all"`, or the corners stop meeting.

A part that runs from the top down the front: row 0 of the top touches the front, mirrored, so column x of the front meets column 15 − x of the top.

All keys are explained at the top of [`scripts/face_layers.py`](scripts/face_layers.py).

### Rollers, chutes, teeth and blades

Learned from one crusher over several rounds with its reviewer, so treat it as a start:

- A chute needs depth: a rim, a dark top and a full-width ramp that gets lighter toward you. A ramp that narrows upward becomes a pile or a fire, and a stepped hood looks stuck on.
- Orange goods in a dark opening read as flames. Pick a colour away from fire as well as from the metal.
- Rollers seen from above are two lit bars with square studs and a dark gap between them. Two round shaft ends beside each other become eyes.

- Draw few, large and evenly spaced parts, and give the dark between them about as much room as the metal. Show the bodies that carry the teeth, not only the teeth.
- Two rows of pointed teeth facing each other become a mouth; a zigzag gap one pixel wide becomes a line graph; ragged light edges look like cracked ice.
- The opening may reach down over the seam into the base. The seam then meets on the other three sides.
- A cross-section diagram explains the machine best to you, but the view from the front may still make the better texture. Try both at slot size.

## Surface

A flat fill looks like plastic, and random speckle looks like noise. Between them:

- Lay the middle tone, then patches of 2–6 pixels one close step lighter or darker, about 3–6 points apart in HSV value (0–100, as the checker prints it). The patches follow the material: level for stone, along the grain for wood, diagonal and faint for polished metal.
- Keep strong steps for something real: a seam, an edge, a gap, a crack.
- One light for the whole block: upper-left edges lighter, lower-right edges darker, on every side. The game dims the sides by itself.

## Natural blocks

The wall matters more than the tile. Start with the material's own mark, spread it unevenly, and let some marks run off one edge and return on the opposite one.

**Start from a finished block and recolour it.** Stone, dirt and gravel drawn from rules or noise were turned down again and again; a good picture with a new colour was accepted at once. [`scripts/block_styles.py`](scripts/block_styles.py) lays any 16×16 block picture over one colour, and keeps its light, dark and small differences in hue.

```
python scripts/block_styles.py --list
python scripts/block_styles.py dirt --color "#7a4fa8" --out tile.png
python scripts/block_styles.py minecraft:netherrack --color "#7a4fa8" --out tile.png
```

| You make | Start from |
|---|---|
| Something to publish | An included block (`--list`), with its credit from [`bases/CREDITS.md`](bases/CREDITS.md), or a picture whose licence allows changes |
| A tinted vanilla block in a mod | No new picture: a block model on `minecraft:block/stone` with a `tintindex`, and the colour in code. Tinting only darkens, so pick a pale grey block |
| A private pack, or a trial | `minecraft:<block>`, read from your own game. A recoloured copy is still Mojang's art, so keep it private |

Bricks and planks have a clear grid, so the script draws those itself, with a `--seed`. In a machine file all of these are a layer: `{"fill": "#7a4fa8", "style": "dirt"}`. Where a pattern shouts, lower `--strength`; on near-white the drawn bricks and planks lose their lit edges. Then make it yours by hand, using the table.

| Block | Its mark |
|---|---|
| Stone | Level streaks, 2–6 long and 1 tall, in 3–4 close tones; a few darker ones, longer |
| Cobble, rubble | Lumps 3–6 pixels across, each with a lit upper-left edge and a dark lower-right gap; no two the same size |
| Soil, sand, snow | Almost flat. Small soft clumps, or a few long shallow slopes one step darker; very few light crumbs |
| Ore | The plain host stone with one uneven cluster, about 10–12 pixels across: 3–6 chunks of clearly different size, each with a lit and a dark side, and a thin shadow on the stone below |
| Columns (basalt) | Flat upright faces of different width, each with one lit edge and one dark groove, and cross cracks at different heights |
| Crystal, ice | Straight planes or parallel glints at one angle, with abrupt tone changes |
| Bark | Upright streaks grouped into 3–4 ridges of different width with dark grooves; the log's end shows rings inside a bark rim |
| Leaves | Clumps with a lit upper-left and dark or clear gaps between them |
| Lichen, moss in patches | Flat crusts in 2–3 close, muted tones with ragged edges, over about a fifth of the face; shading them round makes balls |
| Grass or moss over a block | A ragged lower edge, 2–5 pixels deep, with a shadow line under it on the ground material |

A living or strange block (fungus, coral, a hive) follows the same rule: pick one mark, vary its size, and group it with calm areas between. Even spacing looks like wallpaper.

A patch that contrasts with its ground will always repeat visibly in one 16×16 tile. Keep it muted, and offer 2–4 variants for the blockstate to pick from at random.

## Building and decorative blocks

Here a visible grid is part of the design, so make it deliberate.

- **Bricks:** 2–4 courses, each shifted by half a brick, with bricks running across the tile's edge. Each brick gets a lit top or left line and a dark bottom or right one. Vary the brick faces by one step, and leave them quieter than the joints.
- **Planks:** 4 boards of 4 rows, a dark line under each, and ends that don't line up.
- **Tiles, pavers, metal blocks:** a 1-pixel lit line along the top and left and a dark one along the bottom and right, with an almost plain face. A metal block may add one soft diagonal sheen.
- **Patterned tiles, mosaics:** a few large pieces in 3–4 muted hues, some split into a light and a dark half. Joints stay close in tone to the pale pieces; dark lines round tiny stones give a tablecloth. Let the corners form a second, smaller shape where four blocks meet.
- **Gem blocks:** 4–8 large flat facets, each clearly a different tone.
- **Carved blocks:** one motif that fills the tile, with cuts 1–2 pixels wide. A cut *into* the surface is dark on its upper-left side and lit on its lower-right; a raised shape is the reverse.
- **Lamps:** the bright part is large and uneven, brightest away from the rim, inside a thin dark holder. Unlit, the same shapes stay visible in dull tones.
- **Pillars:** the side lines run straight off the top and bottom edges, and the end face has a border that matches them.

A set (plain, bricks, carved, pillar) shares one palette and one edge treatment.

## Look at the whole block

`machine_block.py` makes the sheet by itself. For other blocks, write the faces as text rows for [`draw_grid.py`](DRAW-GRID.md) and preview the folder it writes. Name the files after the faces, and a working face `front_on.png`.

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

A line starting with LOOK names something measurable to check again: sides as busy as the front, corners that don't meet, a front with little on it, a spot that will repeat. Fix it or say why it's right. Neither the numbers nor a sheet without LOOK lines can tell you a block looks good; a quiet block can still be dull.

| You see on the sheet | Change |
|---|---|
| Four sides that each want attention | Keep the best one; make the rest the plain side |
| A small window lost in a frame inside a frame | One rim, and a bigger opening |
| A dark lump at slot size | Lighten the body material; keep near-black for the opening |
| A cage of dark lines along the cube's edges | Bring the body colour out to the edge |
| Stripes stacked from top to bottom | Merge them into two materials |
| Clean but like plastic or a diagram | Surface patches in close tones; fewer straight lines |
| Rows, columns or one spot repeating in the wall | Move marks across the tile's edge, vary their sizes, calm the loudest |
| It could be any furnace, or only its contents name it | Go back to the photos: change the outline or the main part, not the contents |
| Small goods turn into a brown or grey checkerboard | 5–6 pixels per piece, one flat tone, at most two light pixels, a dark gap between pieces |

## Done

Keep each round's sheet, compare the new one with the last at the same size, and carry on from the better one. Finished when, looking at the final sheet:

- [ ] Someone who doesn't know the name could say what it is or what it's made of, from the small slot picture alone.
- [ ] Beside the nearest example block it looks equally solid and equally calm. If it doesn't, name the difference and fix that.
- [ ] Named after a real object: its two or three telling parts are the biggest shapes, and it passes the cover test.
- [ ] Machines: the empty box looks good on its own, exactly one face leads, and the seam meets at all four corners.
- [ ] Natural blocks: the small wall shows neither a grid nor a repeating spot. Ores are the exception.
- [ ] Building blocks: the pattern the wall makes where blocks meet is one you chose.
- [ ] `check_texture.py --kind block` has no ERR, and each WARN is fixed or explained.
