---
name: mc-datagen
description: "Generate a Minecraft mod's JSON (models, blockstates, item definitions, loot tables, recipes, tags, advancements, en_us lang, worldgen) from code with Fabric's or NeoForge/Forge's data generators, and keep the output in step with the code. Use when a mod has many similar data files, when adding datagen to a mod, or when generated files are stale or clash with hand-written ones."
metadata:
  status: beta
---

# Data generation

**Beta:** drafted from the loaders' docs and published jars. The projects it comes from write their few data files by hand, so no real datagen setup has been run through it yet.

**The official docs are the source.** Datagen APIs change in nearly every Minecraft version, so open the page for yours:
- [Fabric: data generation setup](https://docs.fabricmc.net/develop/data-generation/setup), with a page per provider in the same section.
- [NeoForge: data generation](https://docs.neoforged.net/docs/resources/#data-generation).
- [Forge: data generators](https://docs.minecraftforge.net/en/latest/datagen/).

## By loader (checked in the published jars)

| | Entry point | Run | Notes |
|---|---|---|---|
| Fabric | `fabric-datagen` entrypoint, a class implementing `DataGeneratorEntrypoint`; providers such as `FabricModelProvider`, `FabricRecipeProvider`, `FabricBlockLootTableProvider`, `FabricLanguageProvider`, `FabricAdvancementProvider`, tag providers (1.20.4 jar) | `./gradlew runDatagen` after `fabricApi { configureDataGeneration() }` in Loom | output in `src/main/generated` (current docs) |
| NeoForge ≤ 21.1 | `GatherDataEvent` on the mod bus (checked 20.4, 21.1) | `runData` *(unchecked)* | |
| NeoForge 26.1 | `GatherDataEvent.Client` / `GatherDataEvent.Server` (split; absent in 21.1, present in 26.1) | `runClientData` / `runServerData` | `.Client` may hold every provider (26.1 docs) |
| Forge 1.20.1 | `GatherDataEvent` (checked 47.4) | `runData` *(unchecked)* | |

## Steps

1. **Decide what's generated.** Datagen pays off for many similar files (a set of blocks with models, loot, tags, recipes and names). A handful of unusual files can stay hand-written. Done when the list says, per kind of file, generated or by hand.
2. **Set it up** from the docs page for your loader and version: the entrypoint or event, the Gradle run, and the output folder added as a resource source.
3. **Write providers next to the content they describe.** Registering a block and generating its model, loot, tags and lang entry belong in one change, so nothing is forgotten.
4. **Generated files are never edited by hand.** A hand-written file at the same path as a generated one clashes, because Gradle refuses duplicate resource entries unless told how to merge them. Move such a file into the generator or out of its path.
5. **Keep the output in step:**
   - Commit the generated files, so builds don't depend on a datagen run and reviews show what changed.
   - Then let CI run datagen and fail when the output differs from what's committed (`git diff --exit-code` on the output folder).
6. **Check:**
   - Run `pack_check.py` (from `mc-resource-pack` / `mc-datapack`) on the built jar for broken references and formats.
   - Run `lang_check.py` (`mc-translation`) for the generated `en_us.json`.
   - Then load a world and look at the new content (`mc-dev-client-test`).

   Done = datagen output committed and matching the code, both checks clean, and the content seen in game.
