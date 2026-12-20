---
name: "minecraft-style-art"
description: "Use when creating, critiquing or fixing Minecraft-style models and pixel textures (items, blocks, entities, Blockbench models and UVs), in the vanilla look or in a mod's look: GregTech, Mekanism, AE2, Create, generic tech or magic, including multiblock design."
---

# Minecraft Style Art Guide

Rules for making models and textures that fit the vanilla Minecraft look. Source: the Blockbench Wiki "Minecraft Style Guide" by MasterianoX (translated on Bilibili by 爱喝咖啡的当麻).

**Scope:** These rules are for vanilla-style Minecraft art. They don't automatically apply to non-Minecraft art or to deliberately stylized packs. If the user wants a different style, say which rules you are setting aside.

**Original inventory items:** before designing, revising or comparing sprites, follow [Item direction](ITEM-DIRECTION.md) for the brief, permitted peers, native-grid experiments, critique and blind review. Judge at 64 px display size before zooming.

**Mod styles:** when the new art must sit next to a mod with its own look, read that style's file too. It lists which vanilla rules it overrides. Use its measurements as examples of common choices, not design limits. For gaps marked "Not measured yet", look at relevant local references or ask for an in-game screenshot.

| Look | File | For |
|---|---|---|
| GregTech | [`styles/gregtech.md`](styles/gregtech.md) | GregTech CEu machines, casings, overlays, material items, GT-style multiblocks |
| Mekanism | [`styles/mekanism.md`](styles/mekanism.md) | Mekanism machines, factories, tiers, transmitters, modules |
| AE2 | [`styles/ae2.md`](styles/ae2.md) | Applied Energistics 2 blocks, storage cells, cards, crafting CPU, pylons |
| Create | [`styles/create.md`](styles/create.md) | Create machinery, building palettes, copper, belts, connected blocks |
| Generic tech | [`styles/tech.md`](styles/tech.md) | Machines and components that fit Thermal, Immersive Engineering, Industrial Foregoing, Powah, PneumaticCraft, Ender IO |
| Generic magic | [`styles/magic.md`](styles/magic.md) | Altars, rituals, spell items that fit Botania, Ars Nouveau, Blood Magic, Nature's Aura, Eidolon, Forbidden Arcanus, Iron's Spells |

No file for the look you need (Thaumcraft, a realistic or modern pack, another mod)? Compare permitted examples directly (or measure them with `mc-inspect` if available), and say which vanilla rules you set aside. The automatic check below compares with vanilla, so its WARN lines about colours, noise or light are expected in a mod style when the style file says so.

**Terms:** "Texture" here means what many Minecraft players call a "material" (材质). One Blockbench unit = one model pixel.

---

## 1. Modeling

### Element count
- The **model defines the overall shape**. The **texture carries the detail**.
- Use as few elements as you can while keeping the shape accurate. Don't simplify so far that the object stops being recognizable.

### Shapes, slopes and curves
- **Don't build slopes or curves out of stair-steps.** Use one rotated element for a slope instead.
- **Rotate only for a clear reason.** Rotating a row of neighboring elements to fake a smooth curve does not fit the Minecraft look.
- **Round or cylindrical objects are usually one element.** Vanilla examples: barrel, cake, log, grindstone, pumpkin, melon, cocoa beans.
- **Flat planes plus transparency:** for a small part, use one larger flat element with some pixels made transparent. This is better than many tiny voxels.

### UV mapping
- **1 texture pixel = 1 model pixel.** Keep this ratio the same everywhere so textures are never squashed or stretched.
- For single-face UVs, use Blockbench's **Auto UV**.
- Box UV face colors in Blockbench:
  - Blue = **North**. This is usually the "front", such as a face or a cabinet door.
  - Yellow = South
  - Pink = West
  - Green = East
  - White = Top
  - Grey = Bottom

### Mixels (mixed resolutions)
- A mixel is an element whose resolution does not match the rest of the model. Avoid them. The only exception is an element that is **slightly** inflated.
- Two common forms:
  1. Elements **smaller than 1 px** (less than one Blockbench unit)
  2. Elements that are **inflated too much**
- Spread detail evenly across the model. A model with very detailed parts next to plain parts looks unbalanced.

### Scale and proportion
- 1 block = 16×16×16 px = 1 m³. So **1 px ≈ 6.25 cm**.
- **Recognizability beats real-world proportion**, especially for small things. A bee at true scale would be smaller than 1 px, so it is drawn larger.
- **Gameplay comes before realism.** Steve is bulkier than a real person, so interactive objects (doors, chairs, tools) must fit the player model, not a real human.
- **Exaggerated proportions change how a mob feels:**
  - Big head on a small body reads as cute (e.g. the Education Edition Agent).
  - Large torso and arms read as strong (e.g. the iron golem).

---

## 2. Texturing

### Color basics (HSV)
- Hue is 0–360° and wraps around. Saturation is 0–100. Value is 0–100.
- A **palette** is the set of all color ramps used in one texture file.

### Building color ramps
1. Start each ramp from a **middle color**.
2. Add **one shadow, one highlight and a base shadow**.
3. Then add more colors in between or beyond as needed.
- Make shadows and highlights by shifting **hue, saturation and value together**. Keep the steps between neighboring colors even.
- A **straight ramp** only changes value. It is easy to make but looks dull, and it only suits some materials.
- A **hue-shifted ramp** also changes hue and saturation. It looks more alive (e.g. honeycomb).
- The source does not set a fixed palette size or a required hue direction. Choose what fits the material and keep the palette small.

### Shading tools and techniques
- Use a **deliberately limited palette**.
- Use only hard-edged tools: pencil, shape, fill bucket, eraser. **Never use soft or smoothing brushes.**
- Make each material's properties clear: is it metal, wood, cloth, gem?
- **Anti-aliasing (AA):** place edge pixels by hand in in-between colors to smooth a shape (e.g. the egg).
- **Dithering:** alternate pixels of two colors to make a transition. Checkerboard dithering is the most common kind. Use it sparingly.

### Common mistakes to look for and fix
| Problem | What it looks like | Fix |
|---|---|---|
| **Noise** | Random brush texture with no meaning | Replace it with detail that tells you what the material is |
| **Banding** | Light-to-dark pixel runs lined up along edges, diagonals or corners. It shows the pixel grid and bends the shape. It often comes from trying to AA or shade hard shapes (e.g. a diamond sword) | Break up the lines and shift where each tone sits |
| **Pillow shading** | Shading that rings outward from the center, ignoring the light direction (e.g. a bucket) | Shade from one fixed light source |
| **Pancake shading** | Highlight and shadow on opposite edges, so the object looks flat (e.g. an apple) | Shade by the object's form, with light from the top-left |
| **Unneeded dithering** | Dithering that is too wide, used where no transition is needed, or applied unevenly (e.g. kelp) | Use it only where needed, and apply it consistently |
| **Texture mixels** | Detail at a finer resolution, added while zoomed in (e.g. Heart of the Sea) | If 16×16 can't hold the detail, simplify or stop adding detail |
| **Jaggies** | Rough step patterns on lines or edges | Keep the steps on a straight line the same length. Smooth curves with even steps and AA |
| **Stray pixel** | A lone pixel, different from every pixel beside it, whose colour belongs to none of its neighbours' ramps, or a pixel cut off from the silhouette. A lone lighter or darker step of a neighbour's ramp (glint, shading step, light detail) is fine | Recolour it to a step of the ramp around it, join it to the form or remove it. Keep a deliberate one-pixel detail (gem, dial mark, vein tip) |

---

## 3. Workflows

### Before drawing: what should survive at game size?

Use original references or ones cleared for the intended use, including any AI analysis or transfer to a hosted agent. With `mc-inspect`, open each visual study (`study.png`) alongside its `report.md`. Without it, compare the originals at actual size and enlarged with nearest-neighbour scaling. With no reference, sketch directly on the target grid and check the result against the brief.

- **Style inspection:** choose references with the same role as the new asset. Look for how groups of pixels describe a surface or separate parts. Identify a technique to try and where it works, not just a palette size to match.
- **Subject inspection:** for a concept image or sketch, pick the shapes, gaps and material boundaries that identify the object. Check which disappear at the target size. Redraw the important ones first, even if the proportions change. A wrench may need a wider gap between its jaws more than it needs a detailed grip.

### Item textures (vanilla: 16×16; use the pack's native grid for HD)
1. **Base shape:** fill it with a mid-tone and add a dark outline.
2. **Light and shadow:** light comes from the **top-left**. Add highlights and shadows, and recolor the outline to match.
3. **Detail:** add the rest of the palette and finer highlight and shadow detail.
4. **Surface properties:** show what the surface is like, such as translucent and smooth (emerald), rough, cracked, wrinkled or dirty.

**Drawing pixel by pixel:** write the sprite as a palette and one text row per pixel row, then run [`scripts/draw_grid.py`](scripts/draw_grid.py). [DRAW-GRID.md](DRAW-GRID.md) has the format and an example. The script lists malformed rows and unknown codes by position. It writes the PNG, a 64 px slot preview and a zoomed one, and reports the best vertical mirror axis and any stray pixels. List the colour ramps (`"ramps": ["KDRL"]`, dark to light) to make the stray test exact. Then run the automatic check below and look at the slot preview before you read the numbers.

### Block textures
- A block must look good **on its own and when placed next to copies of itself**.
- **Tiling:** repeated blocks must not show an obvious repeating pattern. Fix any spot that gives the repeat away.
- **Check tiling on a 3×3 wall.** Use Blockbench Paint mode, or preview an external texture in real-time 3D.
- **Check tiling early,** with a 2–3 tone version, before heavy shading. Keep re-checking as you add shading.

### Entity textures (box UV)
- **Tops and fronts are lighter than bottoms and backs.** This holds within each face and between faces. For example, the top should be clearly lighter than the bottom.
1. **Generate a texture template.** Blockbench lays out the elements automatically.
2. **Paint the color areas,** then add shadows and highlights.
3. **Add more tones.**
4. **Define the material** by moving where each tone sits. Remove banding and other shading artifacts.

---

## 4. Automatic check

Before the review checklist, run [`scripts/check_texture.py`](scripts/check_texture.py) on the PNG or its folder:

```
python scripts/check_texture.py <file.png | folder> --preview <out folder>    # --kind item|block|entity|gui if the path doesn't say
```

- **ERR** lines break in game (wrong size, an animation strip without its `.png.mcmeta`, unreadable file): fix them.
- **WARN** lines mean the texture is outside what 95% of vanilla 1.21.1 textures of that kind do: semi-transparent pixels, too many or near-duplicate colours, noise, light not from the top-left, stray pixels (listed by x, y). Look at each one. Some are right on purpose (glass is translucent). Strays are estimated from hue, so a gem or vein tip shows up too. In one reviewer's blind ratings of original sprites, strays didn't separate accepted from rejected sprites. That makes the check a pointer to look, not a quality score *(unchecked)*.
- **INFO** shows the palette from dark to light, to check the ramps.
- Open the previews: `<name>.x8.png` (scaled up) and, for blocks, `<name>.3x3.png` (the 3×3 wall).

Compare the draft at game size with the brief and any references. Can you still recognize the subject and distinguish its materials? If a key feature is lost, change the shape or shading, rerun the check and compare the two drafts at the same size. Report any context you couldn't check. A clean file alone doesn't establish a visual match.

## 5. Review checklist

Done = no ERR, every WARN fixed or explained, and the relevant checklist items reviewed on the final draft.

- [ ] Is the element count as low as possible while the object is still recognizable?
- [ ] Are there stair-stepped slopes or curves? Are all rotations justified?
- [ ] Is UV scale exactly 1:1 everywhere, with nothing stretched or squashed?
- [ ] Are there elements under 1 px, or inflated too much?
- [ ] Does the scale make sense against Steve and the 16 px block? Is it still readable?
- [ ] Is the palette small? Are the ramps hue-shifted where that suits the material?
- [ ] Is there any soft brushing or noise?
- [ ] Is there banding, pillow shading or pancake shading?
- [ ] Is dithering used only where needed, and evenly?
- [ ] Is there any detail finer than the texture grid?
- [ ] Are lines and curves clean, with even steps?
- [ ] Is every lone pixel a lighter or darker step of a ramp beside it, and attached to the form (or a deliberate detail)?
- [ ] Items: does it read in the slot and match the target grid and lighting (vanilla: 16×16, top-left)?
- [ ] Blocks: did you test it on a 3×3 wall, with no visible repeat?
- [ ] Entities: are tops and fronts lighter than bottoms and backs?

When giving feedback, name the problem (e.g. "pillow shading on the left face"), say where it is, and give the fix from the tables above.

Reference: https://www.blockbench.net/wiki/guides/minecraft-style-guide