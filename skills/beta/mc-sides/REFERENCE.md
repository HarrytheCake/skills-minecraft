# Sides: declarations, loader behaviour, messages

**(checked)** = read on 2026-12-11 from loader jars (Fabric Loader 0.18.6, NeoForge FML loader 4.0.45, Forge fmlloader 1.20.1-47.4.6), real mod jars (a Fabric 1.20.4 pack, a NeoForge 1.21.1 instance), a real `.mrpack` and packwiz pack, and Modrinth's API. *(unchecked)* = from docs, not yet seen here.

## Mod metadata

| Loader | Where | Values | Source |
|---|---|---|---|
| Fabric | `fabric.mod.json` `"environment"` | `"*"` (default), `"client"`, `"server"` | (checked: 41 client, 26 `*`, 3 unset in a 70-mod pack) |
| Fabric | `@Environment(EnvType.CLIENT)` on a class or member | stripped on the other side; touching it there fails with `Cannot load class … in environment type …` | message (checked: `FabricTransformer`) |
| Quilt | `quilt.mod.json` `minecraft.environment` | `"*"`, `"client"`, `"dedicated_server"` *(unchecked)* | |
| NeoForge 1.21+ | `@Mod(value = ID, dist = Dist.CLIENT)` | the mod class loads only on that dist | (checked, mc-porting) |
| NeoForge / Forge | mods.toml `displayTest` | `MATCH_VERSION` (default: the server must have the same version), `IGNORE_SERVER_VERSION`, `IGNORE_ALL_VERSION`, `NONE` | values (checked: 1.21.1 jars); meanings *(unchecked)* |
| NeoForge | `[[dependencies.<id>]]` `side` | `BOTH`, `CLIENT`, `SERVER` | (checked: 510 / 58 / 4 in 192 jars) |
| NeoForge | `[[dependencies.<id>]]` `type` | `required`, `optional`, `incompatible`, `discouraged` (some jars still write Forge's `mandatory = true`) | (checked) |

## Loader behaviour and messages

- **Fabric** skips mods whose environment doesn't match and logs `<side> environment disabled: <mods>` (checked: `ModResolver` format string `"%s environment disabled: %s"`).
- **NeoForge and Forge** strip `@OnlyIn`/dist-marked code. Loading it on the wrong side fails with **`Attempted to load class <class> for invalid dist <DIST>`** (checked: `RuntimeDistCleaner` in both).
- Unmarked common code that touches a client class on a dedicated server fails with `NoClassDefFoundError` / `ClassNotFoundException` naming `net/minecraft/client/...` (Mojang names) or an intermediary `class_NNN` (Fabric 1.20.x production jars) *(unchecked here)*.

## Pack side flags

| Format | Field | Values | Source |
|---|---|---|---|
| packwiz `*.pw.toml` | `side` | `client`, `server`, `both` | (checked: 47 client, 31 both in a real pack) |
| packwiz-installer | `-s client` / `-s server` | installs the entries for that side | `-s client` (checked in use); `-s server` *(unchecked here)* |
| `.mrpack` `files[].env` | `{"client": …, "server": …}` | `required`, `optional`, `unsupported` | (checked: a real `.mrpack`) |
| Modrinth project | `client_side`, `server_side` | `required`, `optional`, `unsupported`, `unknown` | first three (checked: sodium, lithium, create, spark); `unknown` *(unchecked)* |

Modrinth examples (checked): Sodium client required / server unsupported; Lithium optional / optional; Create optional / required; spark optional / optional.

## What `side_check.py` found on real files

- Fabric pack: nine metafiles marked `both` whose jars declare themselves client-only (harmless: Fabric skips them, but `client` is right); one library whose Modrinth page says "server required" while the pack marks it client (a library page overstating its side).
- NeoForge 1.21.1: 2 of 192 jars have an `@Mod` class naming client classes with no dist guard (renderer registration, client-only mod without `dist = CLIENT`). The dist-guarded classes and the usual config-screen factory lambda are recognised and not flagged.
