# Resource pack layout and version boundaries

**(checked)** = read from the vanilla client jars 1.19.3–26.1.2 on 2026-12-11. *(unchecked)* = known from docs or changelogs, not yet seen in a file. Format numbers aren't listed: read them from the target jar's `version.json` (`pack_check.py --jar` prints them).

## Layout

```
pack.mcmeta                      pack description + supported formats (+ overlays)
pack.png                         optional icon
assets/<namespace>/
  blockstates/<block>.json       block state → model(s)
  models/block|item/<name>.json  geometry, textures, display transforms
  items/<item>.json              item model definitions (1.21.4+)
  textures/block|item|entity|gui/…  PNGs (+ <name>.png.mcmeta for animation or GUI scaling)
  textures/gui/sprites/…         GUI sprites (1.20.2+)
  atlases/<atlas>.json           which texture folders go into which atlas (1.19.3+)
  equipment/<material>.json      worn armour layers (1.21.4+)
  sounds.json + sounds/…/*.ogg   sound events → files
  lang/<locale>.json             translations (en_us, zh_cn, …)
  font/<font>.json               glyph providers
  shaders/, post_effect/         core and post shaders (post_effect/ 1.21.4+)
```

A mod's own files go under its mod id namespace. Files under `minecraft/` override vanilla and every other pack below.

## pack.mcmeta

| Versions | Form | Source |
|---|---|---|
| up to 1.20.1 | `"pack_format": <int>` | (checked: 1.19.3 – 1.20.1) |
| 1.20.2 – 1.21.8 | `pack_format` + optional `supported_formats` (int, `[min, max]` or `{min_inclusive, max_inclusive}`) and `overlays` | `pack_format` (checked); `supported_formats` and `overlays` *(unchecked: no vanilla file uses them)* |
| 1.21.9+ | `"min_format"` and `"max_format"`: an int or `[major, minor]` | (checked: 1.21.10 ints, 26.1.2 `min_format: [101, 1]`) |

`version.json` changed with it: `pack_version: {resource, data}` up to 1.21.4, then `{resource_major, resource_minor, data_major, data_minor}` (checked: 1.21.4 → 1.21.10).

## Boundaries

| Version | What changed | Source |
|---|---|---|
| 1.19.3 | `atlases/` decides which texture folders are stitched into each atlas. A texture outside an atlas source shows as missing | (checked: present from 1.19.3) |
| 1.20.2 | GUI textures split into `textures/gui/sprites/…`, one PNG per element. `.png.mcmeta` `"gui": {"scaling": {"type": "nine_slice", "width", "height", "border"}}` (or `stretch`/`tile` *(unchecked)*). Old 256×256 sheets remain for container backgrounds | (checked: sprites 1.20.2+, `container/*.png` still 256×256 in 26.1.2) |
| 1.21.4 | `items/<item>.json` item model definitions; `equipment/` + `textures/entity/equipment/`; `post_effect/` | (checked: absent in 1.21.1, present in 1.21.4) |
| 1.21.9 | `min_format`/`max_format` replace `pack_format` | (checked at 1.21.10) |

Textures the game generates at load time have no file. Examples: armour-trim colours from `atlases/armor_trims.json` "paletted_permutations", and `missingno`. `pack_check.py` reads the atlases to know them.

## Lenient JSON

The game reads JSON with Gson in lenient mode: `//` and `#` comments and trailing commas load *(unchecked in game here; released mods ship commented lang files)*. Strict tools and some loaders' data readers reject them. `pack_check.py` warns instead of failing.
