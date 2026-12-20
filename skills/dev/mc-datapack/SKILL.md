---
name: mc-datapack
description: "Make, port or fix a Minecraft datapack or a mod's data/: functions, tags, recipes, loot tables, advancements, predicates, worldgen, pack formats. Use when writing or porting data files, or when a datapack or recipe doesn't load, a function doesn't run, or a pack shows as incompatible."
---

# Datapacks and mod data

The same `data/` layout serves a datapack (a folder or zip in a world's `datapacks/`) and a mod (`src/main/resources/data/<modid>/`). [`STRUCTURE.md`](STRUCTURE.md) has the layout and what changed between versions. [`scripts/pack_check.py`](scripts/pack_check.py) checks a pack folder, zip or mod jar. The same script ships with `mc-resource-pack`.

## Steps

1. **Pin the target:** Minecraft version(s), and whether this is a datapack, a mod's data, or both. Find the vanilla client jar of each target: Prism `libraries/com/mojang/minecraft/<version>/minecraft-<version>-client.jar`, official Java launcher `versions/<version>/<version>.jar` under the launcher root (base game version, not the loader ID or custom game folder), or Loom's `~/.gradle/caches/fabric-loom/<version>/minecraft-client.jar`. Its `version.json` gives the data format, and its `data/minecraft/` is the reference for every file type. Done when each target has a jar path.
2. **Copy the shape from vanilla.** For a recipe, loot table, advancement or worldgen file, open the closest vanilla file of the **target** version from its jar and change it. Don't write the JSON from memory: these formats change between versions. For a mod, generate data with the loader's data generation and hand-write only what it can't make.
3. **Write functions** in `function/` (`functions/` before 1.21). Commands have no leading `/`. The `minecraft:load` and `minecraft:tick` function tags run them at load and every tick.
4. **Check:** `python scripts/pack_check.py <pack|zip|mod.jar> --jar <client.jar>`. Done = no ERR, and each WARN fixed or explained.
5. **Test in game:**
   - Run `/reload` and `/datapack list`, and check that the pack is listed as enabled.
   - Read the log for `Failed to load`, `Couldn't parse` and `Unknown` lines. One bad file can stop the whole reload on some versions.
   - Run each changed thing: `/function <id>`, the recipe in the recipe book or a crafting table, `/loot spawn ~ ~ ~ loot <id>`, `/advancement grant @s only <id>`.

   Done = it loads without errors in the log, and each changed file did what it should in game.

## Rules

- Names are lowercase `a-z 0-9 _ - . /`. A capital letter makes the game skip the file. `pack_check.py` flags it.
- Tags merge across packs unless `"replace": true`. Use `replace` only when the pack has to own the whole list.
- One pack for several versions: a supported range in `pack.mcmeta` plus **overlays** for the files that differ (folder renames, recipe format). Don't keep two packs in sync by hand.
- Prefer a datapack or a mod's data over code for recipes, loot, tags and worldgen: pack makers can change data without a rebuild.
