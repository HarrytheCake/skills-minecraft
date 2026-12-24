# Generic magic style

Overrides for the vanilla rules in [`../SKILL.md`](../SKILL.md) for new magic content (altars, ritual blocks, spell items, arcane materials) that should fit next to common magic mods without copying any one of them. Measured for Minecraft 1.20.1 on Botania, Ars Nouveau, Blood Magic, Nature's Aura, Eidolon: Repraised, Forbidden & Arcanus and Iron's Spells 'n Spellbooks (about 3,400 block and item textures from their jars) against vanilla 1.20.1 (1,510 textures). Multiblock numbers come from 24 altar and ritual structures written as Patchouli book pages (ElementalCraft 20, Botania 2, Ars Nouveau 1, Iron's Spells 1); the big code-defined ones (Blood Magic's altar tiers and rituals, Botania's and Nature's Aura's structures) weren't read. A rule here holds for most of the seven; where one differs, it is named.

**Your own pixels:** this file describes a look so that new art can stand beside it. Draw from an empty grid; don't trace, recolour or paste the mod's textures. These mods' terms differ: Ars Nouveau, Iron's Spells, Eidolon: Repraised and Forbidden & Arcanus reserve their art. Checked 2026-12-24; read the current terms before any use of the files themselves.

## What changes from vanilla

| Vanilla rule | Magic |
|---|---|
| Saturated, warm blocks (saturation ~51, a quarter orange, lime and yellow accents) | Muted stone (saturation 20–41) with cool accents: azure, violet, blue, cyan, magenta |
| One brightness for everything | Brightness sets the mood: dark occult (value 33–45), pastel nature (Botania ~69) |
| Items with a hard dark outline (82%) | Softer item outlines (41–77% in six of seven) |
| No animation or translucency on items | Some animated items (4 of 7 mods) and translucent glows |

## Palette

- **Base:** neutral stone (32–42% grey in six of seven) with far less orange than vanilla (4–18%). Forbidden Arcanus is the warm exception: amber wood and gold.
- **Accents:** cool, mystical colours (azure, violet, blue, cyan, magenta) in small amounts on the stone. Keep lime and yellow rare (0–5%).
- **Mood through value:** occult mods (Iron's Spells, Blood Magic, Forbidden Arcanus) sit at value 33–45; nature magic (Botania) is pastel and bright (~69); the others stay near vanilla. Within a block, contrast is wider than vanilla's (range 37–59).
- **Items by theme:**
  - occult and scholarly items: muted (saturation 30–39)
  - jewel-like items (Botania, Forbidden Arcanus): brighter than vanilla (61–63)
- Colour counts sit a little above vanilla's (about 10+ on blocks and 11+ on items); Blood Magic and Nature's Aura go much higher for smooth gradients.

## Outline and shading

- **Blocks:** soft edges; five of seven almost never outline a block in dark (0–13%; vanilla 16%). Blood Magic is the exception (38%).
- **Frames: choose one habit and keep it.**
  - Unframed carved faces (Botania, Eidolon, Ars Nouveau: 5–9% framed).
  - Dark-bordered panels (Blood Magic 67%, Nature's Aura 43%).
- **Items:** a softer outline than vanilla (edge −4 to −20, 41–77% of items). Eidolon goes darker than vanilla.
- **Shading steps:** 5–12 on blocks and 6–10 on items in most of the seven (vanilla 4 and 5).
- **Light:** a little more top-left bevel on blocks than vanilla, less on items.
- **Grain:** item surfaces carry finer speckle than vanilla (noise 0.34–0.87). On blocks, choose smooth carved stone (0.17–0.28) or heavily speckled stone (0.5–0.98).

## Shape language

- Carved stone with concentric squares or circles, spirals, gilded corner brackets and a recessed socket or gem in the middle.
- Sculpted, non-cube blocks are common (pedestals, altars, basins, braziers, obelisks, lanterns, plants): 41–54% of block textures have clear pixels in five of seven (vanilla 38%), many as model atlases up to 128×128.
- **Shared item vocabulary:**
  - runes and slates with a glowing glyph
  - rings and circlets with a gem on top
  - faceted crystal clusters and swirling energy rings
  - spellbooks seen from three-quarters, unrolled scrolls
  - gem-tipped wands and staves, upright glass vials

## Overlays and states

- Animated items appear in four of seven mods (3–13% of items); blocks animate about as often as vanilla, except Ars Nouveau (15%).
- Translucent pixels on items (1–6%) for glass, halos and auras.
- Glow and tint go on separate files (`_layer`, `_overlay`, `_underlay`, `_tint`) instead of one texture per variant.
- States light a slit, socket or blade edge (neon cyan, emerald, crimson, amber) while the stone or metal frame stays dark.
- One silhouette carries many palettes (elements, alignments, dye colours, tiers); magical crops grow in 3–8 stages.

## Icon layout

- Weapons, staves and wands on vanilla's diagonal, tip to the top-right.
- Rings, crystals, amulets and rune stones face on, about 10–14 pixels wide with a 1–2 pixel margin.
- **Glyphs, tablets and runes** may fill the tile as a framed card (vanilla items never do):
  - a parchment card with a 1-pixel coloured or gold-cornered border and a dark glyph (Ars Nouveau)
  - a recessed stone tablet
  - an upright rounded rune slab (Iron's Spells, Blood Magic)
- Spellbooks in three-quarter view, spine back-left, metal corners; vials upright or tilted 45°.

## Multiblock look

- Altars and rituals are ceremonial arrangements, not machine shells: mostly the mod's own pedestals, devices and decorative blocks, around one centre block.
- No glass and almost no casing blocks; no input or output ports. Ars Nouveau's portal frame is the exception.
- Dress them with carved stone, stepped pedestals, obelisks, braziers, inset glowing runes and gold trim.

## Multiblock layout

- Small and low: most measured ones are 1–16 blocks and at most 5 blocks tall. A device on a pedestal (1×2×1) is the most common shape. A flat ring of pedestals around a centre on one layer (7×1×7) is the classic ritual.
- Open, not enclosed: rings and stacks with air between, never a hollow chamber.
- Symmetric left to right (21 of 24), with the centre block exactly in the middle of the footprint.

## Don'ts

- Don't use vanilla's saturation, or let orange, lime or yellow lead.
- Don't outline every block in dark, or give items vanilla's hard outline throughout.
- Don't build altars as glass-walled casing boxes with ports, or as hollow chambers.
- Don't put the focal block on an outer edge, or break the symmetry without a reason.

## Not measured yet

- Code-defined magic structures (Blood Magic's altar tiers and rituals, Botania's and Nature's Aura's structures): their sizes and tiers may exceed the small ones above.
- Particles, entities, armour layers and GUI or book textures.
