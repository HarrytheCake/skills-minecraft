---
name: mc-inspect
description: "Inspect a Minecraft modpack instance read-only: mods, item and fluid IDs with names, tags, recipes (what makes or uses an item), existing FTB Quests and their broken references. Use before writing quests, recipes or scripts for a pack, when an agent needs a pack's real item IDs, or to hand a pack's facts to a subagent."
metadata:
  status: beta
---

# Inspecting a modpack

**Beta:** drafted on four real packs (Forge 1.20.1 and NeoForge 1.21.1, 166–238 mods, FTB Quests 2001 and 2101, up to 1,934 quests). Reading the KubeJS export is *(unchecked)*: no export from a real pack has been read yet.

The inspector is **read-only**: it reads jars, data folders and quest files, and writes only its own report folder. Nothing leaves the machine.

Files:
- [`scripts/inspect_pack.py`](scripts/inspect_pack.py): builds the report, answers queries, checks freshness. Its docstring lists every source it reads.
- [`scripts/snbt.py`](scripts/snbt.py): reads and writes FTB Quests SNBT byte-identically (same file as in `mc-quests`).

## Steps

1. **Find the instance folder.** A Prism/MultiMC instance holds `instance.cfg` and `minecraft/` or `.minecraft/`; a plain game folder holds `mods/`. Done = a folder the script accepts.
2. **Report:** `python scripts/inspect_pack.py <instance> --out mc-inspect-out` (add `--lang en_us,zh_cn` for names in more languages). In a git repo, add `mc-inspect-out/` to `.gitignore`. Done = `pack-report.md` printed, its Sources line naming the vanilla jar and the mod jars.
3. **Fill the runtime gap.** The jars hold what mods ship; items and recipes made at runtime (GregTech materials and machines, KubeJS-added or removed recipes) exist only in the game. When the Notes say the KubeJS export is empty and the task touches such items or recipes, ask the user to open a world with operator rights, run `/kubejs export`, and close the game; then rerun step 2. Done = Sources lists the KubeJS export, or the user declined and the answer says which facts are incomplete.
4. **Answer from queries, not from the JSON.** `pack-report.json` runs to several MB; read `pack-report.md` and ask the rest:
   - `query mc-inspect-out item <id> --depth 2`: names, tags, recipes that make it (and their inputs' recipes), recipes that use it or its tags.
   - `query mc-inspect-out search <text>`: IDs whose ID or name contains the text.
   - `query mc-inspect-out tag <#tag>`: the tag's items, nested tags resolved.
   Done = every ID the work writes (quest task, recipe, script) was found by `item` or `search`.
5. **Before reusing an old report:** `check mc-inspect-out <instance>` prints FRESH or STALE (the mod list changed). STALE → rerun step 2.

## Reading the findings

- **Items of mods not in the pack:** quests (or scripts) name items of a mod that isn't installed. Those tasks can't complete; report them to the user with the mod names.
- **Item IDs of installed mods not found:** runtime-made items, or typos. With the export present, what remains is typos or removed items.
- **Dependencies on quests that don't exist:** FTB Quests ignores them silently; the quest may unlock earlier than its author meant.
- **Files with `//` comments:** hand-written SNBT; any tool that rewrites the file drops the comments.
- **`conditional` recipes** load only when their condition holds (a mod present, a config on); check the condition before relying on one.
- Recipe inputs and outputs are found by walking the recipe JSON, so recipe types with unusual shapes can show empty `in`/`out`. Confirm such a recipe with the user or in game (JEI/EMI) before writing a quest around it.

## Handing it to a subagent

The inspection fits a subagent well: its output is files, so the main agent's context stays small. Brief it with: the instance path, the out folder, steps 2–4 above, the questions to answer, and the reply format: the `pack-report.md` path, each answer with the query that produced it, and every Notes line verbatim. The subagent asks the user nothing; a needed `/kubejs export` comes back as a note for the main agent to raise.
