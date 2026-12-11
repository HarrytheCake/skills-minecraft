# Vanilla GUI measurements

**(checked)** = read from the vanilla client jars 1.20.4, 1.21.1 and 26.1.2 on 2026-12-11; **(checked 26.1.2 code)** = read from 26.1.2's unobfuscated bytecode with `javap` (other versions likely the same, not confirmed). *(unchecked)* = well known from vanilla code, not yet confirmed here. Read the current values from the target jar (`assets/minecraft/textures/gui/`) when it matters.

## Scale and space

- The screen your code draws on is the window size divided by the GUI scale. Auto picks the largest scale that keeps the scaled screen at least **320×240** (checked 26.1.2 code: `Window.calculateScale`). Design for 320×240 as the smallest case.
- The vanilla font's line height is 9 GUI pixels (checked 26.1.2 code: `Font.lineHeight`). Width varies per glyph and per language: measure it.
- CJK glyphs come from a bitmap font fallback (`font/include/unifont` is referenced by `font/default.json`) (checked). See the rule on GUI scale ≥ 2 in SKILL.md.

## Container screens

| Thing | Value | Source |
|---|---|---|
| Container background sheets (`textures/gui/container/*.png`) | 256×256 sheets, the panel in the top-left part | (checked: inventory, generic_54) |
| Default panel size (`imageWidth` × `imageHeight`) | 176 × 166 | (checked 26.1.2 code) |
| Slot sprite | 18×18 (16×16 item + 1 px frame) | (checked: `sprites/container/slot.png`) |
| Slot pitch | 18 px | (checked, from the sprite) |
| Title position | (8, 6), colour `0xFF404040`, no shadow | (checked 26.1.2 code) |
| Player inventory label | x 8, y = panel height − 94 | (checked 26.1.2 code) |

## Panel palette (vanilla container look)

From `gui/container/generic_54.png` (checked, 1.21.1):

| Colour | Use |
|---|---|
| `#C6C6C6` | panel body |
| `#FFFFFF` | top/left bevel highlight |
| `#555555` | bottom/right bevel shadow |
| `#000000` | outer outline |
| `#8B8B8B` | slot interior |
| `#373737` | slot top/left shadow |

## Sprites and nine-slice (1.20.2+)

Each sprite's `.png.mcmeta` holds `"gui": {"scaling": {"type": "nine_slice", "width", "height", "border"}}`. The border pixels stay sharp and the middle stretches (checked).

| Sprite | Size | Border |
|---|---|---|
| `widget/button` | 200×20 | 3 |
| `widget/text_field` | 200×20 | 1 |
| `popup/background` | 236×34 | 6 |
| `tooltip/background` (26.1.2) | 100×100 | 9 |
| `hud/hotbar` | 182×22 | – |
| `hud/hotbar_selection` | 24×23 | – |

(checked: 1.20.4, 1.21.1, 26.1.2; `tooltip/background` only in 26.1.2 of those)

## Code boundaries

- 1.20: drawing moves to `GuiGraphics` (blit, text, fill), replacing the older static helpers *(unchecked here)*.
- 1.20.2: `blitSprite` with sprite ids instead of UV offsets into a sheet (follows from the sprite files, checked; method name *(unchecked)*).
- 26.1.2: screens draw through `GuiGraphicsExtractor` (`extractLabels`, `text(...)`) rather than `GuiGraphics` / `renderLabels` (checked 26.1.2 code). The version that introduced it *(unchecked)*.
- GUI rendering changed more than once across 1.21.x. Diff the vanilla screen class you copy from between your versions (`mc-porting`).
