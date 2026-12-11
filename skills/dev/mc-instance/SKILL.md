---
name: mc-instance
description: Read or change a Prism Launcher Minecraft instance (mods, configs, logs, options) safely. Use when inspecting an instance's mods or settings, swapping a jar in for a test, or gathering config files from instances.
---

# Working in a Prism Launcher instance

## Layout

- `<Prism>/instances/<name>/instance.cfg` (Java path, memory, pre-launch command) and `mmc-pack.json` (Minecraft + loader components and versions).
- `.minecraft/` (sometimes `minecraft/`): `mods/` (`*.jar`, disabled ones as `*.jar.disabled`), `mods/.index/*.pw.toml` (packwiz/Modrinth metafiles Prism keeps for mods it installed), `config/`, `options.txt`, `logs/latest.log`, `crash-reports/`, `resourcepacks/`, `saves/`.
- The mod list with versions actually loaded is in `logs/latest.log` (Fabric: the "Loading N mods" list), which beats jar file names.

## Rules

- **The game is closed before any edit.** Minecraft rewrites `options.txt` and many configs on exit, and holds jars open. Check for a running `javaw.exe` with that instance's folder; if one runs, ask the author to close it.
- **Instances belong to the author.** Read freely; change one only when asked, and keep every replaced file (old jar, old config) in a dated folder outside the instance, named in the report.
- **One enabled copy per mod** in `mods/`: check every version of it (also `.disabled`) before adding a jar.
- **Live versus shipped config.** A config written by a mod that ran (`config/<mod>.json`, timestamp after the last launch) is live; `config/yosbr/`, ConfiguredDefaults folders, or files in an instance that never launched are shipped copies. Say which one you read.
- **Personal data** sits in instances: `options.txt` (`lastServer`), `servers.dat`, `usercache.json`, screenshots, logs with player names and chat. Copy none of it into a repo, a test or a report.

## Gathering from many instances

Read-only, one instance at a time, recording instance name + Minecraft + loader + mod version per file read. Never launch an instance to produce files unless the author says so (one game at a time).
