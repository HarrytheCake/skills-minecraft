# Create style

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) when new art must sit next to Create (mechanical contraptions, brass and andesite machinery, building palettes). Measured on Create 6.0.8 for Minecraft 1.20.1 (1,083 block and item textures from the mod's jar) against vanilla 1.20.1 (1,510 textures). Numbers are medians per texture folder. Create has few multiblocks; what is said about them comes from its connected textures.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. Create's assets are All Rights Reserved (its LICENSE.md); only its code is MIT. Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | Create |
|---|---|
| Saturated natural blocks (saturation ~51) | Muted (~30) grey, wood and brass, with warm metal accents |
| About 8 colours and 4 shading steps per block | 18 colours, 8 steps on machine textures |
| 16×16 blocks | A quarter of machine and palette textures at 32×32 to 128×128 (model sheets, connected textures) |
| Blocks mostly unframed, flat-lit | Machine casings framed with bolts; building stones bevelled and lit strongly from the top-left |

## Palette

- **Machines:** neutral grey (~44%) and warm brass, copper and wood (~37%) over charcoal (`#333`–`#555`). Saturation ~32, value ~44, wide range (58).
- **Material tiers:** andesite (grey), brass (gold) and copper (orange) mark a part's tier; dyed parts (belts, seats, sails, post boxes) come in all 16 dye colours with the same shape.
- **Building palette stones:** close to vanilla in colour count (10) but less saturated (30) and mostly grey and earth tones.
- **Copper:** bright orange new, then teal-green patina over several weathering steps.
- **Belts:** very dark rubber (value ~27) with coloured edge stripes.
- Keep pure red for signals: indicator bars, dials, powered gems.
- Items are brighter (value 60) and a little less saturated (38) than vanilla's.

## Outline and shading

- **Machine casings:** a 2-pixel frame of stone, brass or dark iron with corner bolts around planks, cross-braces or a recessed plate. A third of solid machine textures are framed (vanilla 17%), with light from the top-left (+2.4).
- **Building stones:** no dark outline and no frame (5% framed); separate the shapes with a strong top-left bevel (+14; vanilla ~0) and keep noise low (0.21).
- **Copper roofing:** no outline; top-left highlights on each shingle.
- **Items:** a darker outline than vanilla (edge −27.5; vanilla −22.4) and stronger top-left light (+9.2).
- **Model sheets** (the flat atlases that wrap 3D parts, packages and goggles): no outline; the model's edges do that job.

## Shape language

- Parts are built for 3D models: 58% of block textures have clear pixels (vanilla 38%), cut out to wrap shafts, cogs, funnels, bars and frames.
- **Casings:** frame and bolts around wood planks, X-braces or a dark opening.
- **Building stones:** crisp geometric cuts: herringbone, nested squares, basketweave, running bond, fluted columns, strata, small-brick grids.
- **Windows:** wood mullions, arched iron tracery or bronze lattice around pale cyan glass with a diagonal white glint.
- **Copper roofs:** overlapping rounded shingles or diamond tiles, with ribbed, riveted caps.
- **Belts:** ribbed treads in dark rubber, diagonal coloured bands on the edges.

## Overlays and states

- States light small parts against dark housings: a red or magenta gem, corner triangles, vents or slits, in sets such as idle, powered and powering.
- Stepped sprites show a level: 7-step red bar indicators, 6-step dials, open and closed lids.
- Copper weathers in steps (`exposed`, `weathered`, `oxidized`) with the same outlines and rivets each time; only the patina spreads.
- Animation is rarer than vanilla on blocks (3%); belts scroll (94% of belt textures are animated).
- Semi-transparent pixels only for tinted glass in funnels and tunnels.

## Icon layout

- 16×16 icons with clear backgrounds, as vanilla.
- Sheets and plates tilted into a diamond (parallelogram) lit from the top-left; flat cards and filters face front in a frame. The tilt tells a sheet from a card.
- Crushed ores as low heaps of rounded pebbles; ingots as diagonal bars or small isometric blocks; nuggets as faceted lumps.
- Long tools on the diagonal, gears and fans face on, doors, tubes and buckets upright.
- Paper (schedules, blueprints) as a slightly angled sheet, often with a quill across it.

## Multiblock look

- Create joins blocks with connected textures rather than formed structures: building stones (62 `_connected` textures), copper roofs, scaffolds and tunnels drop their inner seams and caps where they touch.
- Fluid tanks: panelled copper with riveted seams and cyan glass windows that line up across blocks.
- Item vaults come in small, medium and large face sets (mostly 64×64) so a big vault doesn't repeat one tile.
- Belts: a casing sheet whose slotted ends meet the scrolling tread.

## Multiblock layout

- Not measured: Create's larger assemblies (boilers, engines, crushing wheels, trains) are built in code.

## Don'ts

- Don't outline building stones or copper roof tiles; bevel them.
- Don't push block saturation to vanilla's level: copper, brass and red signals stand out because the rest is muted.
- Don't squeeze model textures into 16×16 when rivets or seams need 32 or 64.
- Don't draw a metal sheet face on (that reads as a filter or card), and don't paint outlines on model sheets.

## Not measured yet

- Screenshots of the big assemblies (steam engine and boiler, tanks and vaults at size, crushing wheels, trains) would settle sizes and how their faces combine.
