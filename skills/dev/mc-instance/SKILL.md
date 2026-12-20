---
name: mc-instance
description: Inspect or change a known Minecraft Java instance safely. Match Prism, MultiMC or official launcher settings to the right game folder, then read logs or configs, swap a mod jar for a test, or gather configs across instances.
---

# Work in one Minecraft Java instance

## Locate the game folder

Use [launcher layouts](LAUNCHERS.md) to confirm the intended instance, game folder, Minecraft version, loader and Java. Stop before edits if the folder is ambiguous or shared without approval. Inside it, check `mods/`, `config/`, `options.txt`, `resourcepacks/`, `saves/`, `logs/latest.log` and `crash-reports/` only as needed. The loaded mod list in the matching run's log beats jar filenames.

## Rules

- **The game is closed before any edit.** Minecraft rewrites `options.txt` and many configs on exit, and holds jars open. Confirm the game is closed in the launcher or ask the user to close it.
- **Instances belong to the user.** Read only the requested files; change one only when asked, and keep every replaced file (old jar, old config) in a dated folder outside the instance, named in the report.
- **One enabled copy per mod** in `mods/`: check every version of it (also `.disabled`) before adding a jar.
- **Live versus shipped config.** A config written by a mod that ran (`config/<mod>.json`, timestamp after the last launch) is live; `config/yosbr/`, ConfiguredDefaults folders, or files in an instance that never launched are shipped copies. Say which one you read.
- **Personal data** sits in instances: `options.txt` (`lastServer`), `servers.dat`, `usercache.json`, screenshots, logs with player names and chat. Copy none of it into a repo, a test or a report.

## Gathering from many instances

Read-only, one instance at a time, recording a neutral label + Minecraft + loader + mod version per file read. Never launch an instance to produce files unless the user says so (one game at a time).
