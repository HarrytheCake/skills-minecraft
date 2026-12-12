# mc-quests reference: spec format and FTB lines

## Spec folder

| Path | Mirrors | Notes |
|---|---|---|
| `book.json` | `data.snbt` (`"data"`), `chapter_groups.snbt` (`"chapter_groups"`) | book settings, groups |
| `chapters/<name>.json` | `chapters/<name>.snbt` | `"_file"` = the chapter's path in the book; quests, tasks, rewards inline as in the SNBT |
| `lang/<locale>.json` | 2101: `lang/<locale>.snbt` or `lang/<locale>/**.snbt` | flat `key: text`; the writer puts each key back in the file it came from |
| `.base/` | the import snapshot | the merge's common ancestor: never edited |
| `.backups/<time>/` | files as they were before each `--apply` | restore by copying back |

Values are plain JSON. A changed value keeps its old SNBT type and layout (`1.0d`, `4L`, `{ count: 1, id: … }` on one line); a new value gets FTB's usual type: `x`/`y`/`size` doubles, task `count` and kill `value` longs, an item's own `count` a plain int. Keys are written in sorted order, as FTB saves them.

## The two FTB lines

| | 2001 (Minecraft 1.20.1) | 2101 (Minecraft 1.21.1) |
|---|---|---|
| Item in a task, reward or icon | `"minecraft:oak_log"` (a string; NBT items are `{"id", "Count", "tag"}`) | `{"count": 1, "id": "minecraft:oak_log"}` (+ `"components"`) |
| Quest text | in the quest: `"title"`, `"subtitle"`, `"description": [lines]` (a `{key}` value points to a resource-pack lang key) | in `lang/<locale>.json`: `quest.<ID>.title`, `quest.<ID>.quest_subtitle`, `quest.<ID>.quest_desc` (list); chapters `chapter.<ID>.title`, `chapter.<ID>.chapter_subtitle` (list); tasks `task.<ID>.title` |
| Lang files | none (book text is inline) | one file per locale, or one folder per locale with a file per chapter (`lang/en_us/chapters/<chapter>.snbt`); new keys follow the book's layout |

`import` says which line it found. Both lines accept inline text; a 2101 book with lang files should keep using them.

## New objects (2101 examples; for 2001 write items as strings and text inline)

```json
{
 "id": "steel_casing",
 "dependencies": ["5B3D8132C90D790B", "blast_furnace"],
 "shape": "hexagon",
 "tasks": [
  {"type": "item", "item": {"count": 1, "id": "mekanism:steel_casing"}, "count": 2},
  {"type": "checkmark"}
 ],
 "rewards": [
  {"type": "item", "item": {"count": 1, "id": "mekanism:basic_control_circuit"}, "count": 4},
  {"type": "xp", "xp": 100}
 ]
}
```
with, in `lang/en_us.json`: `"quest.steel_casing.title": "Steel Casing"`, `"quest.steel_casing.quest_desc": ["Every Mekanism machine starts here."]`.

- `id` with a local name: becomes a 16-hex ID in the object, in every `dependencies` and `linked_quest` that names it, and in lang keys (`quest.steel_casing.title`). IDs the book already has stay as written, hex or not.
- Leave out `x`/`y` to place a quest automatically: right of (or below) its parents in the chapter's own spacing, on the half-block grid, never on another quest.
- Common task types: `item` (`item`, `count`, `consume_items`), `checkmark`, `advancement` (`advancement`, `criterion`), `kill` (`entity`, `value`), `dimension` (`dimension`), `structure` (`structure`), `biome` (`biome`). Rewards: `item` (`item`, `count`), `xp` (`xp`), `xp_levels` (`xp_levels`), `command` (`command`, `permission_level`), reward tables `random`, `loot`, `choice`, `all_table`. (Counted in four real books: these cover all but a few dozen of ~21,000 tasks and rewards.) For a type not listed, copy an existing object of that type from the same book.
- A new chapter: a new `chapters/<name>.json` with `"id"` (local name allowed), `"filename": "<name>"`, `"group"` (an ID from `book.json`'s groups, or `""`), `"order_index"`, `"quests": [...]`.

## What `write` refuses or leaves alone

- A field changed in the spec **and** in the files since the import (CONFLICT; nothing is written).
- A new object whose ID the files already have; a quest moved to another chapter (move it in game).
- Removing objects, unless `--allow-delete`; their lang keys stay (harmless, remove them in the spec's lang file).
- List order: reordering quests, tasks or rewards in the spec is not written.
- `//` comments in a hand-written chapter: a write that touches that file drops them (warned in the plan).
