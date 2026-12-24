---
name: "minecraft-style-art"
description: "Use when creating, critiquing or fixing Minecraft-style models and pixel textures (items, blocks, entities, Blockbench models and UVs), in the vanilla look or in a mod's look: GregTech, Mekanism, AE2, Create, generic tech or magic, including multiblock design."
---

# Minecraft-style art

How to draw textures and models that sit comfortably beside vanilla's or a mod's. The numbers were measured for this skill on the client jars of 1.20.1 and 1.21.1; the working habits come from sprites and models drawn and reviewed with it. A share says what vanilla usually does, so it tells you when you are unusual, not when you are wrong.

**Draw your own pixels.** Start from an empty grid; never trace, recolour or paste a texture from Minecraft, a mod or a pack unless its *art* licence allows that use. Many mods license art separately from code, so a jar that says MIT may hold reserved textures. Read the art licence and any AI policy before opening someone's files or showing them to an agent.

## Pick the guidance

- **Inventory items:** follow [Item direction](ITEM-DIRECTION.md) for the brief, permitted peers, redraws and blind review.
- **Tools, weapons, bows and anything held at a slant or drawn in stages:** also read [Held items](HELD-ITEMS.md).
- **Art that must sit next to a mod:** read that look's file. It says which vanilla habits it replaces. For gaps marked "Not measured yet", look at permitted local references or ask for an in-game screenshot.

| Look | File | For |
|---|---|---|
| GregTech | [`styles/gregtech.md`](styles/gregtech.md) | GregTech CEu machines, casings, overlays, material items, GT-style multiblocks |
| Mekanism | [`styles/mekanism.md`](styles/mekanism.md) | Mekanism machines, factories, tiers, transmitters, modules |
| AE2 | [`styles/ae2.md`](styles/ae2.md) | Applied Energistics 2 blocks, storage cells, cards, crafting CPU, pylons |
| Create | [`styles/create.md`](styles/create.md) | Create machinery, building palettes, copper, belts, connected blocks |
| Generic tech | [`styles/tech.md`](styles/tech.md) | Machines and components that fit Thermal, Immersive Engineering, Industrial Foregoing, Powah, PneumaticCraft, Ender IO |
| Generic magic | [`styles/magic.md`](styles/magic.md) | Altars, rituals, spell items that fit Botania, Ars Nouveau, Blood Magic, Nature's Aura, Eidolon, Forbidden Arcanus, Iron's Spells |

No file for the look you need (Thaumcraft, a realistic or modern pack, another mod)? Compare permitted examples directly, or measure them with `mc-inspect` if available, and say which vanilla habits you set aside. The automatic check compares with vanilla, so its WARN lines about colours, noise or light are expected where a style file says so.

## 1. Decide what must survive

Write down the two or three features that make the subject recognisable at its real size: 64 px in a slot, a wall seen from a few blocks away, a mob across a field. A wrench may need a wide gap between its jaws more than a detailed grip. Give those features their pixels first and let proportions change to fit.

With reference pictures you may use, make `mc-inspect`'s visual study (`study.png` with its `report.md`), or compare them at actual size and enlarged with nearest-neighbour scaling:

- **Style reference** (same job as the new asset): how do groups of pixels describe a surface or separate two parts? Name one technique to try and where it works.
- **Subject reference** (concept image, sketch, photo): which shapes, gaps and material borders identify it, and which vanish at the target size?

Done = the features are written down and each has a place on the grid.

## 2. Draw

### Colours

Vanilla items use few colours: half have 10 or fewer, 95% have 17 or fewer. Half of block textures have 8 or fewer, 95% about 40 or fewer.

- Give each material its own **ramp**, a short run of colours from dark to light. Three or four steps carry most materials on 16×16.
- Make every step visible at real size. Two steps you can't tell apart in the slot are one colour.
- Moving only the brightness gives a flat, greyish ramp, which suits iron or stone. For livelier materials, let hue and saturation drift as the ramp darkens.
- Name the ramps for [`scripts/draw_grid.py`](scripts/draw_grid.py) (`"ramps": ["KDRL"]`, dark to light), so its stray check is exact.

### Items

1. **Shape in one colour.** Fill the silhouette and look at `silhouettes.png` from `draw_grid.py`. Fix the shape until the feature from section 1 shows without any shading. Vanilla items cover a little under half of the 16×16 canvas.
2. **Rim and light.** On 92% of vanilla items the outermost pixels are darker than the inside, typically by about a fifth of the brightness range, and on 91% the upper-left rim is lighter than the lower-right. Use each material's own darkest step for its rim rather than one black line around everything.
3. **Material.** Say what it is made of by where the brightest pixels sit and how abruptly they end: a thin glint against a dark neighbour for metal, wide close steps for cloth, separate flat planes for a cut gem, long runs along the grain for wood.
4. **Slot.** Look at `slots.png` before zooming. The slot is `#8b8b8b`: a mid-grey rim melts into it. 94% of vanilla items have no rim pixel near that grey, and `draw_grid.py` lists yours.

Write the sprite as a palette and one text row per pixel row; [DRAW-GRID.md](DRAW-GRID.md) has the format, the previews and what each report line means.

### Block textures

- **Three tones first.** Tile a rough version 3×3 (the checker's `<name>.3x3.png`) before adding detail, and again after each round.
- **Hunt the landmark.** The pixel group your eye returns to in every copy is what gives the repeat away. Quieten it, or move part of it across the edge.
- **Check the four edges:** a line that stops at the border draws a grid over the whole wall.
- **Leave the sides to the game.** It already dims block faces by direction: the top at full brightness, two sides at 0.8, two at 0.6, the underside at 0.5. Paint material and depth inside a face, not a second darkening of the whole side.

### Block and item models

Of the 308 vanilla 1.21.1 block models with boxes of their own, half use 1 or 2, 95% use 9 or fewer and the largest uses 16. One in four has a tilted box, always at 22.5° or 45°.

- **Start with one or two boxes.** Add another only when it changes the outline seen from a normal playing angle; put everything else in the texture.
- **Tilt a part that really leans** (a lever, a brace). For something round, let one box and its shading do the work: a ring of small tilted boxes looks foreign in the game.
- **Thin or lacy parts** work as a flat plane with clear pixels.
- **One texel per model unit.** 89% of vanilla faces with written UVs keep it. A part with larger or smaller texels is the first thing that looks out of place, so resize the part, not its texture. Fractions of a unit are for lifting a plane off a surface, not for detail.
- **Stand a player next to it:** 0.6 blocks wide, 1.8 tall. Handles, seats and openings must suit that body, even when a real one would be smaller.

### Mobs and other entity textures

- Let the model editor unwrap the boxes, then paint one body part at a time at one texel per unit.
- Keep any light direction gentle, and the same on every part. In 15 vanilla humanoid skins, the front of the head was lighter than the back in 11, and the top lighter than the underside in 9: a tendency, not a rule.
- Look at it from four sides with the limbs moved. Faces hidden in the rest pose show up when it walks.

## 3. Diagnose

Work from what you see at real size. Fix one thing, then compare both versions at the same size and keep the better one.

| You see | Usual cause | Try |
|---|---|---|
| It reads as another object | The identifying gap or angle is too small, or a detail outweighs it | Redraw the silhouette; enlarge the gap, drop the detail |
| Grainy surface, no material | **Noise:** scattered pixels that describe nothing | Group them into a crack, grain, rivet or chip, or remove them |
| A soft ball, brightest in the middle | **Pillow shading:** tones follow the outline instead of a light | Pick the light, then shade each plane by how far it turns away |
| A flat plate with one light and one dark side | The light was put on the outline only | Give the front plane its own tones, and shape the shadow by the form |
| Contour stripes, or a shape that looks stepped | **Banding:** several tones end side by side along the same edge | Let a tone stop earlier or cover two steps. For blades, see [Held items](HELD-ITEMS.md#narrow-blades) |
| A visible checkerboard | **Dithering** over a wide area or on a small sprite | Use a middle step, or keep the pattern to a short, rough patch |
| A wobbly line or curve | Uneven step lengths | Keep runs equal on a line; on a curve let them grow or shrink steadily |
| One part looks finer than the rest | Mixed texel sizes, or detail added while zoomed in | Redraw it at the native grid, or leave it out |
| A speck that belongs to nothing | **Stray pixel:** its colour is in none of its neighbours' ramps, or it is cut off from the silhouette. A lone lighter or darker step of a neighbour's ramp (glint, shading step) is fine | Recolour it to a step beside it, join it to the form or remove it. Keep a deliberate one-pixel detail (gem, dial mark, vein tip) |
| It fades in the slot | Rim close to `#8b8b8b` | Darken the rim or shift its hue |

## 4. Automatic check

Before the final checks in section 5, run [`scripts/check_texture.py`](scripts/check_texture.py) on the PNG or its folder:

```
python scripts/check_texture.py <file.png | folder> --preview <out folder>    # --kind item|block|entity|gui if the path doesn't say
```

- **ERR** lines break in game (wrong size, an animation strip without its `.png.mcmeta`, unreadable file): fix them.
- **WARN** lines mean the texture is outside what 95% of vanilla 1.21.1 textures of that kind do: semi-transparent pixels, too many or near-duplicate colours, noise, light not from the top-left, stray pixels (listed by x, y). Look at each one. Some are right on purpose (glass is translucent). Strays are estimated from hue, so a gem or vein tip shows up too. In one reviewer's blind ratings of original sprites, strays didn't separate accepted from rejected sprites. That makes the check a pointer to look, not a quality score *(unchecked)*.
- **INFO** shows the palette from dark to light, to check the ramps.
- Open the previews: `<name>.x8.png` (scaled up) and, for blocks, `<name>.3x3.png` (the 3×3 wall).

Compare the draft at game size with the brief and any references. Can you still recognize the subject and distinguish its materials? If a key feature is lost, change the shape or shading, rerun the check and compare the two drafts at the same size. Report any context you couldn't check. A clean file alone doesn't establish a visual match.

## 5. Done

Done = all of these hold on the final draft, each checked by looking at it:

- [ ] No ERR, and every WARN fixed or explained.
- [ ] The features from section 1 still show at real size, beside neighbours it will be seen with.
- [ ] Every ramp step is visible, and every pixel belongs to a form or is a deliberate detail.
- [ ] Items: the silhouette reads on its own and the rim stands clear of the slot.
- [ ] Blocks: a 3×3 wall shows no grid and no landmark.
- [ ] Models: no box that leaves the outline unchanged, and one texel size throughout.
- [ ] Entities: checked from four sides with the limbs moved.
- [ ] Nothing was traced, recoloured or pasted from someone else's art.

When giving feedback, name what you see from section 3, where it is and what to try.
