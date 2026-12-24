---
name: mc-inspect
description: Inspect a mod jar for host dependencies and Java API signatures before building an add-on. Find item references in local jars or zips. Query pack IDs, recipes, tags, broken quests, textures or multiblocks. Study pixel art style or concept art for a redraw, or prepare a scrubbed inspection brief.
metadata:
  status: beta
---

# Inspecting a mod or pack

**Finding comparable items?** Start with [item reference discovery](ITEM-REFS.md) for local jars or zips, before any texture measurements or contact sheets. Check permission for pixel work and AI use first.

**Host add-on or API question?** Start with [single-jar API inspection](API.md), not a whole-pack scan. It uses JDK `javap` and loader metadata, checked on [Create](https://github.com/Creators-of-Create/Create) and [Create Fabric](https://github.com/Fabricators-of-Create/Create). No game launch or pack required.

**Drawing or critiquing from PNGs?** Use [visual inspection](VISUAL.md): **style** for how selected pixel references build a material, **subject** for what must survive a concept redraw. Run both when you have both. Local files suffice; no instance or outside agent needed.

**Beta:** the pack part was drafted on four real packs (Forge 1.20.1 and NeoForge 1.21.1, 166–238 mods, FTB Quests 2001 and 2101, up to 1,934 quests); the texture and multiblock parts on three (GregTech CEu with 107 KubeJS multiblocks, Immersive Engineering templates, Patchouli books), with one outside-agent run through the Antigravity CLI. Reading the KubeJS export is *(unchecked)*: no export from a real pack has been read yet.

The inspector is **read-only**: it reads jars, data folders, scripts and quest files, and writes only its own report folder. Only `agent_job.py run` sends anything off the machine, and only the scrubbed job folder.

Files:
- [`scripts/inspect_pack.py`](scripts/inspect_pack.py): mods, items, tags, recipes, quests; queries; freshness check. Its docstring lists every source it reads.
- [`scripts/inspect_textures.py`](scripts/inspect_textures.py): a mod's textures measured per folder, with contact sheets.
- [`scripts/inspect_multiblock.py`](scripts/inspect_multiblock.py): multiblocks defined in files (structure templates, Patchouli pages, KubeJS GregTech-style patterns), measured and drawn layer by layer.
- [`scripts/agent_job.py`](scripts/agent_job.py): scrubbed brief → read-only outside-agent run → checked report.
- [`scripts/snbt.py`](scripts/snbt.py), [`scripts/png.py`](scripts/png.py), [`scripts/nbt.py`](scripts/nbt.py): readers (SNBT byte-identical, as in `mc-quests`).

## Pack: IDs, recipes, quests

1. **Find the instance folder.** Use a Prism/MultiMC instance (`mmc-pack.json`) or a plain game folder (`mods/`, version unknown without metadata). For official Java, confirm the selected installation's **game folder** and exact installed version in the launcher UI. Pass that game folder, even if custom, and append `--official-version <launcher-root>/versions/<id>/<id>.json` to report, `check` and texture commands. Never pass a profile file or infer a selection from the newest version. The [reader](scripts/launcher.py) follows local `inheritsFrom` links and checks loader libraries and the base client jar. Missing parents, unknown loaders or shared folders need confirmation; custom layouts and live official inheritance are *(unchecked)*.
2. **Report:** `python scripts/inspect_pack.py <instance> --out mc-inspect-out` (add `--lang en_us,zh_cn` for names in more languages). In a git repo, add `mc-inspect-out/` to `.gitignore`. Done = `pack-report.md` printed, its Sources line naming the vanilla jar and the mod jars.
3. **Fill the runtime gap.** The jars hold what mods ship; items and recipes made at runtime (GregTech materials and machines, KubeJS-added or removed recipes) exist only in the game. When the Notes say the KubeJS export is empty and the task touches such items or recipes, ask the user to open a world with operator rights, run `/kubejs export`, and close the game; then rerun step 2. Done = Sources lists the KubeJS export, or the user declined and the answer says which facts are incomplete.
4. **Answer from queries, not from the JSON.** `pack-report.json` runs to several MB; read `pack-report.md` and ask the rest:
   - `query mc-inspect-out item <id> --depth 2`: names, tags, recipes that make it (and their inputs' recipes), recipes that use it or its tags.
   - `query mc-inspect-out search <text>`: IDs whose ID or name contains the text.
   - `query mc-inspect-out tag <#tag>`: the tag's items, nested tags resolved.
   Done = every ID the work writes (quest task, recipe, script) was found by `item` or `search`.
5. **Before reusing an old report:** close the game and run `python scripts/inspect_pack.py check mc-inspect-out <instance>` with the same launcher selection. Require exit 0 and `FRESH`: the detected versions and local inputs (including the vanilla jar, mod jars, data packs, KubeJS startup scripts and export, and quest chapters) still match. `STALE` or an older report format → rerun step 2. Freshness doesn't establish that an export reflects the running game; repeat step 3 after runtime changes.

## Style: textures and multiblocks

For drawing textures or designing multiblocks that fit a mod (GregTech, Mekanism, AE2, Create, …). Scripts measure; a second agent may describe; the main agent reviews before anything is used.

1. **Check the art rights first.** For each mod, read its *art* licence (often separate from the code licence in the jar: look in the repository's licence file and README) and any AI policy. Opening sheets, showing them to an agent and sending them to an outside service are separate uses. Where the terms don't allow one, leave those images out and work from the numbers or the user's own description. Done = a licence and a source noted per namespace.
2. **Pick the namespaces:** `python scripts/inspect_textures.py list <instance>` lists namespaces with texture counts. Done = the namespaces whose look the task follows.
3. **Measure textures:** `python scripts/inspect_textures.py <instance> --mod <ns>[,<ns>] --out mc-inspect-out` (`--kinds block,item` by default; add `gui` or `entity` when needed). Add `--jars-only` to both commands to exclude `kubejs/assets`. For `minecraft` this also excludes mod replacements: require the base client jar. Done = exit 0 and a new `textures/<ns>.md` per requested namespace. Read it, then open the sheets of the folders the task touches: the numbers say what is typical, the sheets show it. For a redraw, follow up with [style inspection](VISUAL.md) of individual examples.
4. **Measure multiblocks:** `python scripts/inspect_multiblock.py <instance> --out mc-inspect-out`. Done = `multiblocks/summary.md`. Multiblocks a mod builds in Java (GregTech CEu's own, Mekanism's) aren't in files: the summary lists what it couldn't read; for those, ask the user for in-game screenshots (JEI/EMI multiblock previews) instead of guessing. KubeJS-defined machines show as `kubejs/<registry>`: the pack's own designs, a sample of the style, not the mod's.
5. **Describe (optional, outside agent).** For a written style description, build a job:
   `python scripts/agent_job.py brief mc-inspect-out --name <job> --pack <instance> --about "<what to describe>" --input mc-inspect-out/textures/<ns>.md --input <sheet.png> … --input mc-inspect-out/multiblocks/summary.md --image-rights "<mod: art licence, source, why sending is allowed>"`
   It refuses on any path, e-mail, UUID or account name left in the inputs: fix the source or leave the file out, never edit the check. PNG inputs need `--image-rights`; without a clear right to send a sheet, send only the `.md` measurements. Read `brief.md`, then `python scripts/agent_job.py run mc-inspect-out/jobs/<job>` (Antigravity CLI `agy`, read-only plan mode, several minutes; ask the user before the first run in a project, since it sends the job folder to their outside agent). Without `agy`, the script prints the manual route for any other agent. Done = `check` prints PASS.
6. **Review before use.** The main agent checks each rule of `report.md` against the numbers and sheets it cites, drops what they don't show, and keeps the Open questions for the user. Done = every kept rule traced to its source. Only then does it feed art work (`minecraft-style-art`) or a multiblock design.

## Reading the findings

- **Items of mods not in the pack:** quests (or scripts) name items of a mod that isn't installed. Those tasks can't complete; report them to the user with the mod names.
- **Item IDs of installed mods not found:** runtime-made items, or typos. With the export present, what remains is typos or removed items.
- **Dependencies on quests that don't exist:** FTB Quests ignores them silently; the quest may unlock earlier than its author meant.
- **Files with `//` comments:** hand-written SNBT; any tool that rewrites the file drops the comments.
- **`conditional` recipes** load only when their condition holds (a mod present, a config on); check the condition before relying on one.
- Recipe inputs and outputs are found by walking the recipe JSON, so recipe types with unusual shapes can show empty `in`/`out`. Confirm such a recipe with the user or in game (JEI/EMI) before writing a quest around it.
- **Texture numbers** are medians per folder: a folder that mixes kinds (overlays and full faces) shows in its `with clear pixels` share; read the sheet before trusting one median. `ring` applies to solid textures, `edge` to ones with clear pixels.
- **Multiblock roles** come from words in block IDs; `other` means the mod names its parts differently: read the legend in `multiblocks/<mod>.md`.

## Handing it to a subagent

The inspection fits a subagent well: its output is files, so the main agent's context stays small. Brief it with: the instance path, the out folder, the steps above that the task needs, the questions to answer, and the reply format: the report paths, each answer with the query or file that produced it, and every Notes line verbatim. The subagent asks the user nothing and runs no `agent_job.py run`; a needed `/kubejs export` or outside-agent run comes back as a note for the main agent to raise.
