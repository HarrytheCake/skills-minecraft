# Mekanism style

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) when new art must sit next to Mekanism (machines, factories, tiered storage and transmitters). Measured on Mekanism and Mekanism Generators 10.4.16 for Minecraft 1.20.1 (732 block and item textures from their jars, interlaced files included) against vanilla 1.20.1 (1,510 textures). Numbers are medians per texture folder. Mekanism's multiblocks (boilers, induction matrix, evaporation tower, turbine, reactors) are assembled in code; only their parts' textures were read.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. Mekanism is MIT (its LICENSE). Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | Mekanism |
|---|---|
| Saturated natural blocks (saturation ~51, value ~55) | Machines are achromatic dark steel: 91–100% grey, saturation ~0, value 24–36 |
| About 8 colours, 4 shading steps per block | 40–120 colours, 8–11 steps, fine metallic grain |
| Blocks lit almost flat | Machine faces lit from the top-left (+5 to +9) |
| Lights painted into the block | Lights on separate `led` and `glow` layers; side configuration as tinted grey masks |

## Palette

- **Machine cubes:** dark charcoal steel, almost no colour. Factories are 96% `#111`–`#777`, with a yellow-and-black hazard stripe (~2%) and tiny mint lights as the only colour.
- **Tier colours**, on cables, pipes, energy cubes, induction parts, factory LEDs and port collars:
  - basic: mint green (`#a4ffd7`)
  - advanced: coral (`#f9a789`)
  - elite: cyan (`#96e6f1`)
  - ultimate: pink-magenta (`#f196e6`)
- **Ports:** mint or teal for input; coral, red or orange for output.
- **Model sheets** (the flat atlases wrapping 3D machines): dark grey, few colours (about 8–9), small teal, red or cyan accents. Solar parts add a deep navy blue.
- **Items:** brighter and much less saturated than vanilla (value 62, saturation 12; vanilla 48 and 48), about 60% grey.

## Outline and shading

- **Machine faces, casings and generator blocks:** a recessed dark bevel frame (ring −7 to −12), present in 40–100% of each machine's faces and 59–77% of casing and generator blocks (vanilla 17%).
- **Factories and bins:** no outer frame (5–11% framed); the bays and the hazard band run edge to edge.
- Shade machine faces in 8–11 steps with fine single-pixel metal grain (noise 0.7–0.9; vanilla 0.31). Model sheets are the exception: smooth, about 4 steps, no grain.
- Light machine faces and factories from the top-left (+5 to +9; vanilla ~0); casings and model sheets stay flat.
- Items: softer outlines than vanilla (68% of items; generator items 40%), 10 shading steps, stronger top-left light (+10 to +12), metallic grain (noise ~0.6).

## Shape language

- Each face of a machine cube has a role:
  - bottom: a recessed square with four corner rivets
  - top: a stepped square port around a dark centre, or twin windows
  - front: a recessed upper bay (glass with 1-pixel diagonal glints, a screen or a mechanism) over a solid or slotted skirt
  - sides and back: horizontal bands or slotted vents that meet the front
- **Factories:** a checkered yellow-black hazard band across the lower third of front and sides (2-pixel period), small silver latch tabs on top and bottom, a wide upper viewport.
- **Casings and ports:** clean 1–2 pixel bevels, single-pixel rivets 2 pixels in from the corners, concentric square port collars.
- **Transmitters:** long straight strips with tier-coloured rails along both sides of a metal core; square collars at junctions.
- Half of the model sheets are 32×32 to 128×128 atlases; cube faces stay 16×16, a few animated mechanisms 32 or 64.

## Overlays and states

- `_active` keeps the chassis; only windows, screens or side prongs light up: warm amber behind glass, teal on displays, glowing copper bars.
- Glow lives on separate transparent `led` and `glow` textures (16 of 94 general blocks; bins; a shared factory strip with four tier bars).
- Side configuration uses 9 grey-and-white masks (saturation 0, unframed) that the game tints by transfer type.
- Items keep tint and overlay layers apart (clumps, dirty dusts, armour, handheld screens) instead of one texture per colour.

## Icon layout

- **Modules and control circuits:** one tall rounded pale-grey card about 10–11 pixels wide, copper contact pins at the bottom (modules also on the left edge), and a dark square window with a mint-green glyph.
- **Upgrades:** a dark upright card with a light top tab and a mint icon.
- **Handheld tools:** upright boxy grey or brass housings with a screen.
- **Ore processing:** one silhouette per stage, recoloured per metal:
  - dust: a broad cone, with rock chunks for dirty dust
  - crystal: tall and narrow
  - shard: a diagonal sliver
  - clump: an irregular cluster
  - ingot and nugget: low-outline bars and pebbles

## Multiblock look

- Not measured: assembled in code. The parts' own textures follow the casing rules above (bevel frame, corner rivets, port collars in tier or flow colours, glass with a thin frame).

## Multiblock layout

- Not measured.

## Don'ts

- Don't give machine blocks vanilla's saturation, brightness or flat 8-colour ramps.
- Don't leave machine faces smooth; do leave model sheets smooth.
- Don't frame factory or bin faces; do frame machine faces and casings.
- Don't paint tier colours, side-config colours or active lights into shared base textures; use the `led` or `glow` layer or the grey mask.
- Don't reorder the tier colours: players read them as information. Mark a new factory as one with a warning band and side details of your own design.

## Not measured yet

- Screenshots of assembled multiblocks (boiler, dynamic tank, induction matrix, evaporation tower, turbine, fission and fusion reactors, SPS) from outside, through the glass and while running would settle size limits, where frame, wall and inner blocks go, and how the shell's borders join.
- How the large model atlases wrap onto the 3D machines (placed-block screenshots).
