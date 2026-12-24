# Applied Energistics 2 style

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) when new art must sit next to AE2 (ME networks, storage, crafting). Measured on Applied Energistics 2 15.4.12 for Minecraft 1.20.1 (354 block and item textures from the mod's jar) against vanilla 1.20.1 (1,510 textures). Numbers are medians per texture folder. AE2's multiblocks (crafting CPU, spatial array) are assembled in code; only their textures were read.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. AE2's textures and models are CC BY-NC-SA 3.0 (its README), separate from its LGPL code. Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | AE2 |
|---|---|
| Warm, saturated blocks (saturation ~51, a quarter orange) | Cool and pale: saturation ~16, half grey, a fifth azure; white and light grey dominate |
| Light from the top-left on blocks | Blocks shaded symmetrically around a centred bay or bevel (light ~0) |
| About 8 colours per block | 20–46 colours per block, fine 1-pixel detail |
| One look per block | Glow and seams as separate layers; connected glass and pylons in edge variants |

## Palette

- Machine housings: light grey and white plates (`#fff`, `#ccc`, `#bbb`) with dark rims (`#444`, `#333`, `#222`), saturation ~16–19. Avoid vanilla's warm browns on housings.
- Certus quartz and fluix: icy pale blue (`#bdf`-like) for quartz, violet-purple for fluix and energised parts. These two are the mod's signature accents.
- Keep strong colour small: purple status lights, orange or copper lugs, and the hue that marks a tier or role on crafting units (orange, yellow, lime, cyan, violet, magenta).
- Storage-cell colours follow the content type: slate blue for items, brick red for fluids, violet for creative.
- Items are brighter than vanilla (value 58) and half as saturated (26).

## Outline and shading

- Blocks have a 1-pixel dark rim and a recessed inner panel: half of the solid blocks are framed (vanilla 17%), with the rim darker than the inside by about 9.
- Don't light blocks from the top-left; shade around the centre (a bay, bezel or cross).
- Items keep vanilla's dark outline (85% of items) with weaker top-left light (3.4; vanilla 6.7).
- Cut-outs are crisp: no semi-transparent pixels in crafting units, drives, glass, pylons or items.
- Detail is dense: 30–46 colours per block, noise 0.5–0.8 (vanilla 0.31). The density comes from 1-pixel circuit lines and seams, not from random speckle.

## Shape language

- **Machines:** a grey plate with a dark 1-pixel rim and 2–3 pixel corner brackets around a square bay about 8–10 pixels wide. The bay holds frosted blue glass, a cream panel or a dark recess.
- **Controller and network blocks:** 1-pixel orthogonal circuit channels winding over a dark charcoal grid.
- **Energy blocks:** concentric square bezels, or crossbars splitting the face into four corner cells around a 2×2 or 4×4 hub.
- **Housings:** flat plates cut by 1-pixel slits, drive-slot grids, small copper lugs.
- **Quartz:** pale blue mottling and right-angle bevel lines; crystal clusters with jagged diagonal silhouettes.
- **Glass:** clear in the middle, a 1-pixel dark edge where it meets something else, one or two short white diagonal glints.

## Overlays and states

- Animate more than vanilla: 11% of blocks and 22% of crafting units (vanilla blocks 5%).
- Put lights and seams on transparent layers over the base (57% of crafting textures and every glass and pylon texture have clear pixels).
- States change light, not geometry:
  - network blocks: dark when unpowered, lit when powered, red on a channel conflict
  - energy cells: corner pads brighten with charge
  - crafting monitors: four dots, then sparkles, then a full disc
- Show machine output with centred 1-pixel arrows and 1–2 pixel purple or orange LEDs.
- Connected blocks come as edge sets: glass as 16 edge combinations plus glint variants; pylons as single, end and middle pieces.

## Icon layout

- **Storage cells, patterns and portable cells:** one shared three-quarter-view rounded cassette about 11–13 pixels wide. Its body colour, a stripe colour and a 1-pixel status LED tell them apart.
- **Upgrade cards:** upright metal rectangles with a dark bottom contact strip, a symbol in the middle and connector prongs on the right.
- **Processors:** top-down square chips about 10 pixels wide with pins on all four edges. Presses are flat grey plates with grooves, seen from above.
- **Tools:** vanilla's diagonal and outline. Dusts are low mounds in the lower half.
- Keep the family readable: a new cell should still say "cell" by its size, view and status light. Design its body, stripe and symbol yourself.

## Multiblock look

- **Crafting CPU:** every unit shares one housing: light grey, a dark rim with notched corners, seam overlays that join neighbours. Only the central bay's colour and symbol tell storage, accelerator and monitor apart.
- **Spatial pylons:** a hollow frame (1 dark pixel, then 1 silver pixel) around a glowing core about 10 pixels wide. The core is violet-blue when working and maroon-coral when in error. End pieces leave the inner edge open, so a stacked column reads as one tube.

## Multiblock layout

- Not measured: AE2 builds these in code. The textures only show that crafting CPUs are framed boxes with corner and edge strips, and that pylons form 1-block-wide columns capped at both ends.

## Don'ts

- Don't use vanilla's warm, saturated block palette or its top-left block lighting.
- Don't leave machine blocks without the dark rim and recessed bay.
- Don't use semi-transparent pixels for glass or glow; use clear pixels and a separate lit layer.
- Don't change the view or size class of a cell, card or chip, or players won't know which slot it belongs in. The outline details and symbol should be your own.

## Not measured yet

- Screenshots of assembled crafting CPUs, spatial arrays and controller blocks would show how the edge pieces combine, and the sizes players build.
