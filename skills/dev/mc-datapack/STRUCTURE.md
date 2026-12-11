# Datapack layout and version boundaries

**(checked)** = read from the vanilla client jars 1.19.3–26.1.2 on 2026-12-11. *(unchecked)* = known from docs or changelogs, not yet seen in a file. Format numbers aren't listed: read them from the target jar's `version.json` (`pack_check.py --jar` prints them).

## Layout (1.21+ names; the older plural names are in the table below)

```
pack.mcmeta                          description + supported formats (+ overlays)
data/<namespace>/
  function/<path>.mcfunction         commands, one per line, no leading /
  tags/function/load.json, tick.json in data/minecraft/: functions run at load / every tick
  tags/block|item|entity_type|fluid|…/<tag>.json   {"replace": false, "values": [...]}
  recipe/<id>.json                   crafting, smelting, …
  loot_table/blocks|entities|chests/…/<id>.json
  advancement/<id>.json
  predicate/, item_modifier/         conditions and item functions for commands and loot
  structure/<id>.nbt                 structure templates
  worldgen/biome|configured_feature|placed_feature|structure|structure_set|…/
  damage_type/ (1.19.4+), trim_pattern/ trim_material/ (1.20+), enchantment/ (1.21+), …
```

## Boundaries

| Version | What changed | Source |
|---|---|---|
| 1.19.4 | `damage_type/` (data-driven damage types) | (checked: absent 1.19.3, present 1.19.4) |
| 1.20 | `trim_pattern/`, `trim_material/` | (checked: present 1.20.1) |
| 1.20.2 | Function **macros**: lines starting with `$` take `$(name)` arguments from `function <id> {…}` | *(unchecked)* |
| 1.20.5 | Item NBT becomes data components. Recipe results use `"id"` instead of `"item"` (`{"id": "minecraft:stone", "count": 1}`) | `"item"` at 1.20.4, `"id"` at 1.21.1 (checked); the exact version is from changelogs *(unchecked)* |
| 1.21 | **Singular folder names:** `recipes`→`recipe`, `loot_tables`→`loot_table`, `advancements`→`advancement`, `structures`→`structure`, `functions`→`function`, `predicates`→`predicate`, `item_modifiers`→`item_modifier`, `tags/blocks`→`tags/block`, `tags/items`→`tags/item` (and the other tag folders). The old names are ignored, with no error | plural at 1.20.4, singular at 1.21.1 (checked) |
| 1.21 | `enchantment/`, `painting_variant/`, `jukebox_song/` are data-driven | (checked: present 1.21.1) |
| 1.21.2 – 1.21.4 | Recipe ingredients can be a plain string: `"minecraft:stone"` or `"#minecraft:oak_logs"` | object form at 1.21.1, string at 1.21.4 (checked) |
| 1.21.9 | `pack.mcmeta` `min_format`/`max_format` replace `pack_format` | (checked at 1.21.10) |

The data format of 1.20.5 – 1.20.6 lies between the two checked points. `pack_check.py` warns there instead of guessing.

## Lenient JSON

The game parses data JSON leniently (comments, trailing commas) *(unchecked in game here)*. Strict tools and some loaders' readers don't. `pack_check.py` warns.
