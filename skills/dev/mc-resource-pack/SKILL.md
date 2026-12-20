---
name: mc-resource-pack
description: "Make, port or fix a Minecraft resource pack or a mod's assets/: pack.mcmeta formats, models, blockstates, item definitions, textures, GUI sprites, sounds, lang. Use when writing or porting assets, or when textures show purple-black, models are missing, or a pack shows as incompatible."
---

# Resource packs and mod assets

The same `assets/` layout serves a resource pack (a zip with `pack.mcmeta`) and a mod (`src/main/resources/assets/<modid>/`). [`STRUCTURE.md`](STRUCTURE.md) has the layout and what changed between versions. [`scripts/pack_check.py`](scripts/pack_check.py) checks a pack folder, zip or mod jar.

## Steps

1. **Pin the target:** Minecraft version(s), and whether this is a standalone pack, a mod's assets, or an overlay pack serving several versions. Find the vanilla client jar of each target: Prism `libraries/com/mojang/minecraft/<version>/minecraft-<version>-client.jar`, official Java launcher `versions/<version>/<version>.jar` under the launcher root (base game version, not the loader ID or custom game folder), or Loom's `~/.gradle/caches/fabric-loom/<version>/minecraft-client.jar`. Its `version.json` `pack_version` is the format. Done when each target has a jar path or a format number.
2. **Lay it out** per [`STRUCTURE.md`](STRUCTURE.md), crossing every version boundary between what you have and the target. For a mod, let data generation write models, blockstates and item definitions wherever the loader supports it. Hand-write only what datagen can't make.
3. **Draw or change textures** with `minecraft-style-art` and its `check_texture.py`.
4. **Check:** `python scripts/pack_check.py <pack|zip|mod.jar> --jar <client.jar>`. Done = no ERR. Every WARN is either fixed or explained: another mod provides that namespace, or a lenient-JSON comment you keep on purpose.
5. **Test in game** (`mc-dev-client-test` for mods):
   - Load the pack, then press F3+T to reload after each change.
   - Read the log for `Unable to load model`, `Missing model`, `Unable to parse` and `Couldn't load` lines.
   - Look at each changed thing in game: item in hand and in a slot, block placed, GUI open.

   Done = no new resource errors in the log, and no purple-black texture or wrong model on screen.

## Rules

- File and folder names are lowercase `a-z 0-9 _ - . /`. A capital letter makes the game skip the file without an error on screen. `pack_check.py` flags it.
- One pack for several versions: set `pack.mcmeta`'s supported range and put version-specific files in **overlays**. Don't ship separate zips that drift apart.
- Don't copy vanilla files you aren't changing. An override wins over every other pack below it and goes stale on the next version.
- Texture art is `minecraft-style-art`'s job. Pack structure and formats are this skill's.
