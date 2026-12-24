---
name: mc-quests
description: "Write or change FTB Quests chapters and quests (1.20.1 and 1.21.1 lines) through a JSON working copy that never overwrites hand or in-game edits: add quests, tasks, rewards, dependencies, lang text, automatic layout, checks for broken dependencies and unknown items. Use when making or editing a modpack's quest book, or designing a quest line from the pack's progression."
---

# FTB Quests books

Covers FTB Quests only (the 2001 line on Minecraft 1.20.1, the 2101 line on 1.21.1), not Better Questing or other quest mods. Writing into a live book that is also edited in game has been used on the 2001 line; on the 2101 line only copies were written *(unchecked in a live book)*.

Quest books are edited by hand in game **and** by tools, often on the same day. The script is built for that **mix**: it changes only the fields the spec changed, refuses when a field was also changed in the files since the import, and leaves every untouched file byte-identical. Keep that guarantee: every edit to the book goes through `write`, and the files are never edited from the spec by other means.

Files:
- [`scripts/quests.py`](scripts/quests.py): `import`, `write` (plan, then `--apply`), `check`, `layout-study`. Its docstring has the merge rules.
- [`scripts/snbt.py`](scripts/snbt.py): FTB's SNBT, read and written byte-identically (same file as in `mc-inspect`).
- [`REFERENCE.md`](REFERENCE.md): the spec format, the 2001/2101 differences, examples of new quests, tasks and rewards.

## Steps

1. **Pack facts first.** Run the `mc-inspect` skill on the instance (its report gives real item IDs and what makes what). Done = a fresh `pack-report.md`; with GregTech or KubeJS-made items, one made after `/kubejs export`.
2. **Import:** `python scripts/quests.py import <instance>/<game folder>/config/ftbquests/quests quests-spec`. Put `quests-spec/` outside the quests folder and out of git (it is a working copy; the SNBT files stay the truth). Done = the import line names the FTB line (2001 or 2101) and counts; any `// comments` warning is passed on to the user.
3. **Design** (for new quest lines; skip for small edits). Follow *Designing a quest line* below. Done = the user agreed to the chapter plan.
4. **Edit the spec:** JSON files in `quests-spec/chapters/` and `quests-spec/lang/`, written in the book's own line (see REFERENCE.md). New objects get readable local IDs (`"id": "steel_casing"`), and new quests may leave out `x`/`y`. Done = every new quest has its tasks, dependencies and text in the book's fallback language.
5. **Check:** `python scripts/quests.py check quests-spec --report mc-inspect-out`. Done = 0 errors, and every warning about an item ID either fixed or explained (runtime-made item, confirmed in game).
6. **Plan:** `python scripts/quests.py write quests-spec <quests folder>`. Show the user the plan. A `CONFLICT` means the files changed under the spec: take the files' value into the spec, or ask the user which wins. Done = 0 conflicts and the user approved the plan.
7. **Apply** with the game closed (FTB saves the book from memory and would overwrite the files): `write ... --apply`, plus `--allow-delete` only when the user asked for the deletions. Done = "Spec and .base re-imported from the files"; backups are in `quests-spec/.backups/`.
8. **Shipping the book in a pack?** The pack must carry the book as it is now, in-game edits included: compare the export with the instance (`mc-pack-ci`, *Compare with the instance*).
9. **In game:** the user opens the book and checks the new quests (positions, icons, text). Their fixes in the game editor are safe: the next `import` (or the next `write`) picks them up.

## Designing a quest line

- **Progression from the recipe tree.** `mc-inspect`'s `query ... item <milestone> --depth 3` shows what a milestone needs; the chapter's quests follow that chain. One quest = one goal the player can act on (craft, reach, kill, find); a checkmark only for reading or a choice.
- **Chapters by stage** (tier, power level, dimension, mod), each ending in a milestone the next chapter starts from. Dependencies follow real recipe needs; side branches are `optional: true` so they don't gate.
- **Rewards and pacing:** small rewards often, bigger at milestones; for costs, counts and reward value use the `game-balancing` skill.
- **Layout:** new quests take the chapter's own spacing and direction. For a new chapter, learn the house style from books the user likes: `layout-study <their quests folders> --out layout.json`, then `write ... --layout layout.json`. Only numbers are taken from other packs: never copy their quests, text or images.
- **Text:** title short, subtitle one line, description says what to do and why it matters. Every locale the book has gets the same keys; the `mc-translation` skill covers checking them.
