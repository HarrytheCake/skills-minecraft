# Library catalogue, by need

**Checked on 2026-12-11.** Facts go stale. Before recommending a library, refresh it with `scripts/lib_facts.py` (`modrinth <slug> --loader <l> --mc <v>` for one target, `matrix <slug> …` for all focus targets, `maven <repo> <group:artifact>` for code-only libraries). Then update the row and the date.

**Where each fact comes from:**
- **[MR]**: Modrinth API via `lib_facts.py`. Gives the licence, loaders and newest version per target.
- **[MV]**: the repository's `maven-metadata.xml` via `lib_facts.py maven`.
- **[docs]**, **[gh]**, **[cf]**: the project's docs, GitHub page or CurseForge page, linked in the row.
- *(unchecked)*: seen once or remembered. Confirm it before relying on it.

**Focus targets** are the columns of the matrix: Forge 1.20.1, NeoForge 1.21.1, Fabric 1.20.1, Fabric 1.21.1, NeoForge 26.x, Fabric 26.x. In the tables, **F20** = Forge 1.20.1, **N21** = NeoForge 1.21.1, **Fa20/Fa21** = Fabric 1.20.1/1.21.1, **26** = some 26.x build exists (the loader is named if only one has it). "–" = no Modrinth build for that target. Some libraries ship a target on CurseForge or Maven only, so check those before ruling one out.

**Cost** is what a dependency asks of users:
- *req*: players install it.
- *JiJ*: you can bundle it (jar-in-jar), if its licence allows. See `mc-licence-check`.
- *compile*: you compile against its API, and it only matters when the other mod is present.

## Name traps

- Modrinth `flywheel` = **Flywheel (Legacy)**, Forge 1.18.2–1.19.2 only. Flywheel 1.0 is on Maven, and Create bundles it. [MR][MV]
- Modrinth `configured` is a different Fabric mod. MrCrayfish's Configured and Framework (LGPL-2.1) are on [CurseForge](https://www.curseforge.com/minecraft/mc-mods/framework). [MR][cf]
- Modrinth `lodestone-lib` is an unrelated Fabric content loader. LodestarMC's Lodestone is `lodestonelib`. [MR]
- Modrinth `photon` is a Paper backup plugin. Low-Drag's VFX editor is `photon-editor`. [MR]
- Dependency links can be wrong too: Multiblocked2's NeoForge 1.21.1 build lists the Paper plugin `photon` as its optional dependency; it means `photon-editor`. `lib_facts.py` prints each dependency's title and loaders, so a `paper` loader on a mod's dependency gives it away. [MR]
- `ldlib` is one Modrinth project for two libraries: **LDLib 1.0.x** (Forge/Fabric 1.20.1) and **LDLib2 2.x** (NeoForge 1.21.1+, a rewrite with a different API). [MR][gh](https://github.com/Low-Drag-MC/LDLib2)
- Maven's `latest` can be stale or a snapshot: EMI's NeoForge artifact said 1.20.4, and GTM's said 8.0.0-SNAPSHOT. Read `release` and the versions list instead. [MV]

## Built in: reach for these first

| Need | Fabric | NeoForge / Forge | Source |
|---|---|---|---|
| Registration, events, networking, data generation, tags, rendering hooks | Fabric API (Apache-2.0, *req*; Fa20, Fa21, Fabric 26) | Built into the loader | [MR] |
| Changing vanilla where no hook exists | Mixin + **MixinExtras**: bundled since Fabric Loader 0.15, MixinExtras 0.5 since 0.17 | Mixin + MixinExtras: bundled since NeoForge 20.2.84. On Forge, bundle it yourself (`jarJar` `mixinextras-forge`) | [gh](https://github.com/LlamaLad7/MixinExtras), [Fabric wiki](https://wiki.fabricmc.net/tutorial:mixin_introduction) |
| Per-entity, per-chunk or per-item data | Fabric data attachment API *(unchecked: which version added it)*; Cardinal Components API (MIT, Fa20, Fa21, Fabric 26) | NeoForge data attachments (1.20.2+) *(unchecked)*; Forge 1.20.1 capabilities | [MR] |
| Config | Forge Config API Port gives you NeoForge's config on Fabric | `ModConfigSpec` (NeoForge), `ForgeConfigSpec` (Forge) | [MR] |
| Bundling a library | Loom `include(...)` | `jarJar(...)` with a version range; module names must be unique | [docs](https://docs.neoforged.net/toolchain/docs/dependencies/jarinjar/), [MDG](https://projects.neoforged.net/neoforged/moddevgradle) |
| Kotlin | Fabric Language Kotlin (Apache-2.0) | Kotlin for Forge (LGPL-2.1; F20, N21, NeoForge 26) | [MR] |

## Item, fluid and energy transfer

| Loader and version | Use | Notes | Source |
|---|---|---|---|
| Forge 1.20.1 | Capabilities (`IItemHandler`, `IFluidHandler`, `IEnergyStorage`, `LazyOptional`) | Forge Energy (FE) is the energy standard | *(unchecked here)* |
| NeoForge 1.20.5 – 1.21.8 | `Capabilities.ItemHandler/FluidHandler/EnergyStorage` (block, entity and item capabilities) | No `LazyOptional`. Cache lookups with `BlockCapabilityCache` | [docs](https://docs.neoforged.net/docs/inventories/capabilities/) |
| NeoForge 1.21.9+ | **Transfer rework**: `ResourceHandler<ItemResource>`, `ResourceHandler<FluidResource>`, `EnergyHandler`, `Capabilities.Item/Fluid/Energy`, transactions | Arrived in 21.9.1-beta. Old interfaces are deprecated, and `IItemHandler.of(...)` wraps new → old only. The old API is removed in 26.3 *(issue tracker)* | [news](https://neoforged.net/news/21.9-transfer-rework/), [21.10 changelog](https://maven.neoforged.net/releases/net/neoforged/neoforge/21.10.43-beta/neoforge-21.10.43-beta-changelog.txt) |
| Fabric | **Transfer API** in Fabric API (`Storage<ItemVariant/FluidVariant>`, transactions). Fluids count in droplets: 81,000 per bucket, not mB | Energy: **Team Reborn Energy** (MIT, `teamreborn:energy` on maven.modmuss50.me, *JiJ*; 3.0.0 for 1.20.1, 4.1.0 for 1.21.1; newest 5.0.0, Minecraft version unchecked) | [gh](https://github.com/TechReborn/Energy), [MV] |
| One API on every loader | Botarium (MIT; F20, Fa20; nothing past 1.20.4) | Stale for 1.21 | [MR] |
| Gases and chemicals | Mekanism API (MIT; F20, N21; `mekanism:Mekanism:<mc>-<ver>:api` on modmaven.dev, newest 1.21.1-10.7.19.85) | *compile* | [MR][MV] |

## Multiloader code (one codebase for Fabric + NeoForge/Forge)

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| None: [MultiLoader-Template](https://github.com/jaredlll08/MultiLoader-Template) with a common module and `ServiceLoader` glue | CC0-1.0 | any | You want no runtime dependency. This is the default | [gh] |
| Architectury API | LGPL-3.0 | all six | You want a ready-made layer for registries, events, networking and menus. *req* | [MR] |
| Puzzles Lib | MPL-2.0 | all six | You already use Fuzs' style of abstraction | [MR] |
| Resourceful Lib | MIT | all six | Small cross-loader helpers | [MR] |
| Moonlight Lib | LGPL + extra dependency clause | all six, 26.1.2 | You need dynamic data/resource packs or map markers. Read its clause | [MR] |
| Balm | All Rights Reserved | all six | Only to make an addon for a Balm mod: you can't bundle or fork it | [MR] |
| owo-lib | MIT | N21, Fa20, Fa21, Fabric 26 | Fabric-first mods that also want owo's UI and config | [MR] |
| Forgified Fabric API / Sinytra Connector | Apache-2.0 / MIT | F20, N21, NeoForge 26 | These are not a way to write code. They let players run Fabric mods on NeoForge. Test with them, don't target them | [MR] |

## Config screens

| Library | Licence | Targets | Notes | Source |
|---|---|---|---|---|
| Cloth Config | LGPL-3.0 | all six | The usual builder. Mod Menu / Configured integrations | [MR] |
| YACL | LGPL-3.0+ | all six | A modern builder with nicer widgets | [MR] |
| MidnightLib | MIT | all six | Annotated fields → a screen. Small | [MR] |
| owo-lib config | MIT | see above | An annotation processor generates the config class | [MR] |
| Fzzy Config | **TDL-M** (custom) | all six | Validation, sync and auto GUI. Read the licence before bundling or forking | [MR] |
| Forge Config API Port | MPL-2.0 | N21, Fa20, Fa21, 26 | NeoForge's config spec on Fabric. Pair it with any of the screens above | [MR] |

## Screens and UI

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| Vanilla `Screen`, widgets and `AbstractContainerMenu` | – | any | A few buttons, a container menu. Most mods stop here | – |
| owo-lib UI | MIT | N21, Fa20, Fa21, Fabric 26 | Declarative layouts (XML or code), components, hot reload | [MR] |
| LDLib (1.0.x) | LGPL-3.0 | F20, Fa20 | Modular UI and editor on 1.20.1, as GTM 1.20.1 and MBD2 use it | [MR] |
| LDLib2 (2.x) | LGPL-3.0 | N21, NeoForge 26.3 | Rich UI system, node-graph toolkit (KilaGraph), editors. Maven `com.lowdragmc.ldlib2:ldlib2-neoforge-<mc>` on maven.firstdark.dev/snapshots (newest 2.2.49 for 1.21.1) | [MR][MV] |
| Modern UI | LGPL-3.0+ | all six, 26.1.2 | A whole UI framework (text engine, desktop-style views). A heavy dependency | [MR] |
| Recipe viewer plugins | MIT | JEI: all six. REI: all six. EMI: F20–Fa21, no 26.x | *compile* against the API artifact and register your recipe categories | [MR] |
| Tooltips for the block you look at | CC-BY-NC-SA-4.0 | Jade, WTHIT: all six | Plugin API only. *compile* | [MR] |

## Rendering, effects and animation

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| **Flywheel 1.0** | MIT | Maven `dev.engine-room.flywheel:flywheel-<loader>-api-<mc>` (+ runtime artifact) on maven.createmod.net, newest 1.0.7 for NeoForge 1.21.1 | Many moving block entities or entities: instanced rendering. Create 6 bundles it, and Vanillin is its companion for vanilla objects | [gh](https://github.com/Engine-Room/Flywheel), [MV] |
| Veil | LGPL-3.0 | N21, Fa21 only | Shader and post-processing pipeline, dynamic lights, a game-engine-style toolkit | [MR] |
| Lodestone (`lodestonelib`) | LGPL-3.0 | F20, N21, Fa20, Fa21; no 26.x | Particles, world shaders, screenshake, simple multiblocks | [MR] |
| Photon2 (`photon-editor`) | **custom licence** | F20, N21, Fa20, NeoForge 26.3 | Effects designed in an in-game editor. 1.21.1+ needs LDLib2 ≥ 2.2.43 and KilaGraph | [MR][gh](https://github.com/Low-Drag-MC/Photon) |
| GeckoLib | MIT | all six | Animated entities, blocks, items and armour from Blockbench | [MR] |
| AzureLib | MIT | all six | A GeckoLib-style alternative using Bedrock models | [MR] |
| playerAnimator | MIT | F20, N21, Fa20, Fa21; no 26.x | Player body animations (emotes, attacks) | [MR] |
| Iris / Sodium | LGPL-3.0 / **Polyform Shield** | Iris: N21, Fa20, Fa21, 26. Sodium: N21, Fa20, Fa21, 26 | Compatibility targets, not dependencies. Sodium's licence forbids bundling. Test custom rendering with both installed | [MR] |

## Entities and AI

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| Vanilla goals or brains | – | any | A mob with a few behaviours | – |
| SmartBrainLib | MPL-2.0 | all six | Brain-based AI with reusable behaviours | [MR] |
| Citadel | LGPL-3.0 | F20, N21 | Animation, entity and AI helpers used by Alex's mods | [MR] |
| Pehkui | MIT | F20, N21, Fa20, Fa21 (last update 2024) | Scaling entity size. On 1.20.5+, check vanilla's `scale` attribute first *(unchecked)* | [MR] |

## World generation

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| Data-driven worldgen (JSON) | – | any | Features, structures, biome modifiers. Most worldgen needs no library | – |
| TerraBlender | LGPL-3.0 | all six | Adding biomes to the overworld or nether without clashing with other biome mods | [MR] |
| Lithostitched | MIT | all six | Worldgen modifiers and structure helpers in data | [MR] |
| Structure Gel API | All Rights Reserved | F20, NeoForge 26.1.2 (Modrinth) | Structure building helpers. *req*, no bundling | [MR] |

## Equipment slots

| Library | Licence | Targets | Source |
|---|---|---|---|
| Curios API | LGPL-3.0+ | F20, N21, NeoForge 26.3 | [MR] |
| Accessories | MIT | F20, N21, Fa20, Fa21 (beta); no 26.x | [MR] |
| Trinkets | MIT | Fa20, Fa21 only | [MR] |

## In-game guides and documentation

| Library | Licence | Targets | Notes | Source |
|---|---|---|---|---|
| Patchouli | CC-BY-NC-SA-3.0 | all six (26.1 beta) | Data-driven books with multiblock previews. *req*: its licence rules out bundling or forking | [MR] |
| Modonomicon | MIT + CC-BY-4.0 | all six | Patchouli-like, with quest-style unlocks | [MR] |
| GuideME | multiple OSS licences | F20, N21, NeoForge 26.3 | Markdown pages with live 3D scenes, made by the AE2 team | [MR] |
| Lavender | MIT | Fa20, Fa21 (ends at 1.21.4) | owo-based books on Fabric | [MR] |

## Machines and multiblocks

Choose in this order: **hand-written** (a block entity checks a pattern; enough for one or two fixed structures) → **Lodestone** simple multiblocks → **Multiblocked2** or **GTCEu Modern** when the structures are many, data-driven or a pack author should edit them.

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| Multiblocked2 (MBD2) | LGPL-3.0 | F20, N21 (Modrinth) | Data- and editor-driven multiblocks and recipes. As a library or as a pack tool. 1.20.1 needs LDLib (Create optional); 1.21.1 needs KilaGraph (Photon optional) | [MR][gh](https://github.com/Low-Drag-MC/Multiblocked2) |
| GTCEu Modern (GTM) addon | LGPL-3.0+ | F20 (7.5.3), N21 (7.0.2) | Your mod extends GregTech: machines, materials, recipe types. Java API + KubeJS. No official addon docs: start from the community addon templates. Maven `com.gregtechceu.gtceu:gtceu-<mc>` on maven.gtceu.com. 1.21.1 requires LDLib + Configuration | [MR][MV][gh](https://github.com/GregTechCEu/GregTech-Modern) |
| Custom Machinery | LGPL-3.0 | N21 (Modrinth); older targets *(unchecked)* | A pack tool: machines defined in JSON or KubeJS, no Java | [MR] |
| Modular Machinery Reborn | LGPL-3.0 | NeoForge 1.21–1.21.1 | A pack tool in the Modular Machinery tradition | [MR] |

## Addons to large mods

| Mod | Its API | Targets | How to depend | Source |
|---|---|---|---|---|
| **Create** | Create's API (semantic versioning from 6.0.0) + **Ponder** (scenes) + **Flywheel** (rendering) | F20 (6.0.8), N21 (6.0.10); Fabric 1.20.1 = Create Fabric (MIT, separate port) | maven.createmod.net: `com.simibubi.create:create-<mc>:<ver>:slim` with `transitive = false`, `net.createmod.ponder:ponder-<loader>`, Flywheel *compile*, plus Registrate. Start from the Create addon templates. The Create licence is custom: read it before copying code | [MR][MV][docs](https://wiki.createmod.net/) |
| **Applied Energistics 2** | AE2 API (MIT; the mod is LGPL) | F20, N21, Fa20, NeoForge 26.1.2 | Maven Central `org.appliedenergistics:appliedenergistics2:<ver>:api` (older versions `appeng` on modmaven.dev). Cap the major version: the API breaks between majors | [MR][MV][gh](https://github.com/AppliedEnergistics/Applied-Energistics-2) |
| **GregTech CEu Modern** | see Machines | | | |
| **Mekanism** | Mekanism API (MIT) | F20, N21 | modmaven.dev `mekanism:Mekanism:<mc>-<ver>:api`, runtime: the full mod | [MR][MV] |
| Registrate (a helper, not an addon target) | MPL-2.0 | Forge, NeoForge | Builder-style registration and datagen, which Create uses. Not on Modrinth: maven.ithundxr.dev/snapshots, newest `MC1.21-1.3.0+66` | [gh](https://github.com/tterrag1098/Registrate), [MV] |
| Titanium | MIT | F20, N21, NeoForge 26.1.2 | Only for addons to its family of mods (Industrial Foregoing and others) | [MR] |

## Modpack tools (no Java mod needed)

| Tool | Licence | Targets | Does | Source |
|---|---|---|---|---|
| KubeJS | LGPL-3.0 | F20, Fa20, N21 (7.x, NeoForge only on 1.21), NeoForge 26.1.2 | JavaScript for recipes, events, custom items and blocks | [MR] |
| ProbeJS | LGPL-2.1 | F20 (7.0.0), N21 (8.0.3), Fa20 (6.0.0) | Generates TypeScript typings for KubeJS scripts. On 1.21 it needs its VS Code extension, and the workflow differs between versions | [MR][gh](https://github.com/Prunoideae/ProbeJS) |
| CraftTweaker | MIT | F20, N21, Fa20, Fa21 | ZenScript recipe and item changes | [MR] |
| Almost Unified | All Rights Reserved | F20, N21, Fa20, Fa21 | Merges duplicate ores and items from several mods | [MR] |
| Custom Machinery, MBD2 | see Machines | | Machines and multiblocks without Java | |
| **packwiz** | MIT | any | Pack as text files (`pack.toml`, `index.toml`, `*.pw.toml`), `packwiz modrinth/curseforge add`, `refresh`, `serve`, export to `.mrpack`/CurseForge. Players update through packwiz-installer-bootstrap as a pre-launch command | [gh](https://github.com/packwiz/packwiz), [docs](https://packwiz.infra.link/) |

## Server-side only content

| Library | Licence | Targets | Pick when | Source |
|---|---|---|---|---|
| Polymer | LGPL-3.0 | Fa20, Fa21, Fabric 26.4 | Blocks, items and entities that vanilla clients can join without the mod | [MR] |

## Not checked yet

Candidates from CurseForge's popularity list and from community lists ([awesome-fabric](https://github.com/Siphalor/awesome-fabric)) that this file doesn't cover yet: Cyclops Core, McJtyLib, ConnectedTexturesMod, FTB Library, Iron's Lib, Apothic Attributes, Zeta, Platform, CodeChicken Lib (LGPL-2.1, Forge/NeoForge up to 1.21.1 [MR]), CreativeCore, Collective, Kiwi. Add a row once one has been checked for a real request.
