# GregTech style (GregTech CEu)

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) when new art must sit next to GregTech CEu (Modern) content. Measured on GregTech CEu 7.5.3 for Minecraft 1.20.1 (3,483 block and item textures from the mod's own jar) against vanilla 1.20.1 (1,510 textures). Numbers are medians per texture folder; "framed" and "dark outline" shares count only the textures each measure applies to. Multiblock numbers come from 190 pack-made machines built to GregTech's conventions in two packs; GregTech's own multiblocks are defined in code and weren't read.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. GregTech CEu Modern is LGPL-3.0 (its LICENSE). Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | GregTech |
|---|---|
| Saturated, natural palette (block saturation ~51) | Grey metal (~45–60% grey pixels), saturation ~20–25; colour only for signals |
| Blocks are unframed (17% framed) and flat-lit | Casings are bevelled panels: 61% framed, light from the top-left |
| One texture per face | A plain casing + transparent overlays (machine face, hatch, state, glow) |
| Items carry their own colours | Material items are greyscale and tinted in code |
| 16×16 everywhere | 16×16, plus 32×32 connected-texture casings and lamps, some 64×64 pipes |

## Palette

- Build casings and machine housings from neutral greys: casings median 11 colours, saturation 24.6 (vanilla blocks 50.7), value 54. Machine and controller faces are darker: value ~35–40, with almost half the pixels between `#000` and `#444`.
- Keep accents small and functional: orange/amber, azure and cyan for parts; saturated colour belongs to lamps (saturation ~78), fluids and warning panels (amber-and-black hazard stripes).
- Draw tintable material items (ingots, plates, dust, gears, rotors) in pure greyscale (saturation 0, value ~65, about 5 colours) and leave the colour to the material tint. The same holds for tool heads, cables and pipes.
- Allow longer ramps than vanilla on hulls: 7 value steps on casings (vanilla blocks 4).

## Outline and shading

- **Casings:** a bevel. Lighter top and left rim, darker bottom and right rim, a 1-pixel darker border (ring about −13 against the inside), often rivets in the corners. Light from the top-left (+7.5; vanilla blocks ~0).
- **Items:** a dark outline, as vanilla, but more consistent: 89% of items, 95% of tools, every battery and energy crystal. Outlines can take a dark tint of the item's colour rather than black.
- **Overlays** (machine faces, hatches, state layers) are flat-lit and unframed, so they sit on any casing tier.
- Keep noise lower than vanilla (casings 0.23, machine overlays 0.20; vanilla blocks 0.31). Controller fronts are the exception: their 1-pixel keypads and LED grids read as dense detail on purpose.

## Shape language

- Hulls are rectilinear: bevelled frames, stepped concentric squares, seam lines, 2×2 sub-panels, corner rivets. No organic grain.
- Coils use 45° diagonal stripes; vents are evenly spaced louvres or round grilles; hazard casings put one yellow symbol inside the standard riveted frame.
- Machine faces are dark consoles: a screen, a small keypad of 1-pixel cells, LEDs, a viewport with a 1–2 pixel diagonal glint.
- Items are hardware: riveted square plates and moulds with a symbol in the middle, tilted chips and wafers with pins, upright canisters and batteries, and one silhouette per part (motor, piston, robot arm, conveyor, emitter, sensor) recoloured per voltage tier.

## Overlays and states

- Every machine and controller face is a transparent overlay (99–100% of those textures have clear pixels) drawn over a casing; never bake the casing into it.
- Name and draw one overlay per face and state: `overlay_front`, `_side`, `_top`, `_back`, `_bottom`, each in idle, `_active` and `_paused`, each with an `_emissive` twin. About 45% of machine and controller overlays have an emissive layer.
- **State colours:** the controller's status light is red when idle, yellow when paused and green when active. Keep that code.
- **Emissive layers** hold only what glows (screen, LEDs, heat bars, flames); delete the dark housing from them.
- **Hatch overlays** code their function: energy input green, energy output red (rings or corner brackets, larger for higher amperage); fluids blue; items orange. Arrows or edge triangles show the direction.
- Animate working faces: about a quarter of machine and controller overlays and nearly every fluid are animated (vanilla blocks ~5%).

## Icon layout

- 16×16 with a clear background; plates, moulds and covers centred in a 12–14 pixel square with a 1–2 pixel margin.
- Long parts (tools, cells, arms, pistons) on the bottom-left to top-right diagonal; canisters and batteries upright.
- Material items: a base layer, a `secondary` layer and an overlay layer for glints or tier marks in the top-left; charge states as a set of 8 icons.

## Multiblock look

- Walls are casings, and most wall slots also accept hatches: in the two packs measured, 40–49% of blocks are "casing or hatch", 23–31% plain casing.
- Show the structure: frame blocks 6–11% of blocks, glass windows in 30–59% of machines (about 5–8% of their blocks), coil blocks inside or in bands (4–5%).
- One controller on the front face carries the detail; hatches carry colour-coded overlays; the casing tier stays plain.

## Multiblock layout

- Size: median 7×5×7 to 9×7×7 (x × y × z), 150–250 blocks; the smallest are 3×3×3.
- Hollow or carved, not solid: fill 0.47–0.69 of the bounding box, insides about half to two-thirds empty.
- Symmetric left to right (77–83%).
- Controller centred on the front face (84–90%), on the bottom layer or one up. One controller; two only on very large late machines.
- Hatches on the outer shell (76–100%), placed in any casing slot of the front, sides or back.

## Don'ts

- Don't put casing pixels or a frame into an overlay, and don't light overlays from the top-left: the overlay goes on every casing tier.
- Don't colour material items, tool heads, cables or pipes; the tint does that.
- Don't paint casings in vanilla's saturated, grainy, unframed way.
- Don't leave items without a dark outline, and don't change the state colours (red idle, yellow paused, green active) or the hatch colours.
- Don't design solid, asymmetric multiblocks with the controller off-centre or the hatches buried.

## Not measured yet

- GregTech CEu's own multiblocks (code-defined): sizes and placement may differ from the pack-made ones above. In-game previews (JEI/EMI multiblock pages) would settle it.
- Animation frame counts and timings (`.mcmeta`), and how connected-texture casings join across blocks.
