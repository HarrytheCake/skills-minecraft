# Generic tech style

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) for new tech content (machines, generators, conduits, components) that should fit next to common tech mods without copying any one of them. For GregTech, Mekanism, AE2 or Create, use their own style files. Measured for Minecraft 1.20.1 on Thermal Series, Immersive Engineering, Industrial Foregoing, Powah, PneumaticCraft: Repressurized and Ender IO (about 3,300 block and item textures from their jars) against vanilla 1.20.1 (1,510 textures). Multiblock numbers come from 46 structure templates of Immersive Engineering and two of its add-ons. A rule here holds for most of the six; where one mod differs, it is named.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. These mods' terms differ: Thermal's repositories reserve all rights, and Immersive Engineering asks for permission before its assets are copied. Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | Tech |
|---|---|
| Saturated natural blocks (saturation ~51) | Neutral housings (50–100% grey, saturation 2–25); colour only on ports, cores and lights |
| Blocks unframed (17%) | Machine faces framed: a 1–2 pixel border around a recessed bay |
| Value range ~33 within a block | 59–82: deep recesses against bright frames |
| One texture per state | Idle and active faces share the frame; only the bay and LEDs change |

## Palette

- Housings are grey metal. Thermal, Immersive Engineering, PneumaticCraft and Ender IO run darker than vanilla (value 24–45; Powah ~18); Industrial Foregoing is the light exception, with white and light-grey casings (value 53–63).
- Put the contrast inside the face: `#000`–`#222` recesses against `#aaa`–`#fff` frames.
- Saturated colour stays small, 1–4 pixels: cyan and azure, orange and red, sometimes green or violet, on ports, coils, cores and tier trims.
- Detail level varies by mod: Thermal, Powah and PneumaticCraft use 11–19 colours per block; Immersive Engineering, Industrial Foregoing and Ender IO use 40+ for smooth metal gradients. Choose one level and keep it across the mod.
- Items are greyer and less saturated than vanilla's (52–63% grey, saturation 20–39); Thermal's bright coins, plates and dusts are the exception.

## Outline and shading

- Edge every machine face with one border: Thermal machines and Industrial Foregoing blocks are framed nearly always (88–100%), the others by a lighter 1–2 pixel bevel.
- Inside the frame, outline the bay in near-black (Thermal machines: every one) or bevel it (Powah, Ender IO, Industrial Foregoing).
- Light: block faces near flat (0–3), except Industrial Foregoing blocks and Thermal dynamos (≈ +7 to +10, from the top-left).
- Items keep a dark outline, a little softer than vanilla in four of the six mods (58–67% of items; Thermal and PneumaticCraft match vanilla's ~82%), with weaker top-left light.

## Shape language

- Lay a machine out as [Blocks](../BLOCKS.md#machines-and-devices) says: one leading face, quiet other sides. In these mods the leading feature is a window, vent, hopper opening or core.
- Corners carry 1-pixel rivets or 2×2 brackets (Thermal sometimes a 1-pixel corner light).
- Vents are stacked 1-pixel louvres or vertical grates; ports and cores are pixel-stepped circles or octagons.
- Cube machines are mostly opaque (8–33% with clear pixels); cut-outs belong to pipes, ducts, connectors, cells and face overlays.
- Cube blocks and simple items stay 16×16; conduits, fluids, non-cube devices and formed-multiblock models may use 32×32 to 128×128 sheets.

## Overlays and states

- `_active` keeps the frame pixel for pixel; only the bay changes (flame orange, arc cyan, screen green) and 1–2 pixel LEDs switch.
- Animate working machines and fluids: 17–35% of Thermal's machine textures, 22–25% of Industrial Foregoing's and Ender IO's blocks (vanilla 5%).
- Side configuration as clear overlays or face dots: blue or cyan for input, orange or red for output, plain or dark for none.
- Tiers and fill levels swap a 1–3 pixel core, corner pixel or bar inside the same frame.

## Icon layout

- 16×16 items with a 1–2 pixel clear margin, as vanilla.
- Material families share silhouettes, and a new material only swaps the ramp: coin stacks, tilted banded plates, 8-tooth gears, dust mounds, three-quarter ingots, spools.
- Upgrades, augments, moulds, capacitors and filters sit on a framed plate with a small emblem or status bar in the middle (framed in half to all of them in Thermal, Immersive Engineering, Powah, Ender IO; vanilla items never are).
- Tools, drills, wrenches, canisters on the diagonal.
- Tintable or charge-dependent items as base, outline and glow layers.

## Multiblock look

- Measured on the Immersive family only: built from ordinary-looking parts: casing-type blocks (43–62%) with scaffolding, pipes, slabs and machine blocks (38–55%).
- No glass walls (glass in 1 of 46 structures) and no controller block among the parts (none of 46).
- Formed machines look dark iron, steel, brick and rust: Immersive Engineering's formed-multiblock textures are value ~34, saturation 14, 61% grey with red and orange.

## Multiblock layout

- Small and solid: median 3×3×3 (Immersive Engineering, 27 blocks, fill 0.78, no hollow), 3×4×3 (Immersive Technology), 5×8×5 for refinery towers (Immersive Petroleum: fill 0.59, inside 38% open).
- Shapes follow the machine, not a box: thin walls (7×7×1), long bays (3×4×10), tall towers (3×21×3).
- Symmetry is optional: about half mirror left to right; piped towers don't.

## Don'ts

- Don't colour the whole casing; keep saturation for cores, ports and LEDs.
- Don't add a frame inside a frame: one border per face, in the body's own colour.
- Don't move frame pixels between idle and active textures.
- Don't swap the port colours (blue/cyan in, orange/red out).
- For Immersive-style multiblocks, don't build glass-walled boxes around a controller block.

## Not measured yet

- PneumaticCraft's pressure chamber and other multiblocks built in code.
- Where Immersive multiblocks put their input and output points (templates don't say).
- Item silhouettes of Industrial Foregoing, Powah, PneumaticCraft and Ender IO (no item sheets were looked at).
