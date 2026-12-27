# Contributing to skills-minecraft

Start with the observed failure: what was requested, what happened and what should have happened. Apply [SCOPE.md](SCOPE.md) before adding a rule or skill. Keep project-specific procedures in the consuming project. Use [GLOSSARY-MAP.md](GLOSSARY-MAP.md) for terminology; update the relevant glossary when a term changes. Record decisions and progress in [the plan](docs/PLAN.md).

## Layout

- **Lite** (`mc-modding`, repository root): playable mods, packs and their releases. **Full** adds `mc-creator` under `creator/` for guides, video and promotion. Keep publisher credentials, optional editor tools and creator integrations out of Lite.
- Each plugin uses `skills/<bucket>/<name>/SKILL.md`. Use `dev` for development, `art` for visual assets and sound, `beta` for general game-development skills or those still settling. Justify new buckets in `SCOPE.md`.
- Beta skills need `metadata.status: beta` in frontmatter and a **Beta** note below the title. On graduation, move to the topic bucket and remove both marks.

## Writing a skill

Apply `writing-for-agents` from mattpocock/skills:

- Write the description for discovery. Lead with the task and cover each distinct trigger once. Put procedures in the body and long references beside it, with a link saying when to read them.
- State the desired action and how to verify completion. Reserve prohibitions for hard constraints and give a safe alternative.
- Point to the authoritative file or API for changing facts. Keep the non-obvious reason or exception. Mark version boundaries and API claims *(unchecked)* until verified in a real build.

## Works in every agent

- Use a unique lowercase hyphenated `name` matching the folder (≤64 characters) and a single-line `description` (≤1024 characters). Add other keys only as needed. Some readers ignore `disable-model-invocation`; the skill must work when selected automatically.
- Installers can flatten both plugins to one directory. Each skill must work alone: keep local links, references and `scripts/` inside its folder. Show commands relative to that folder.
- Use agent-neutral instructions. Give a portable alternative to client-specific tools and slash commands. Support Windows, macOS and Linux with Python 3.9+ standard library or paired POSIX shell and PowerShell scripts.

## Sources and privacy

Check the licence and any AI-use restrictions before using outside material. Verify rights separately for text, code and assets. Without permission to reuse material, write independently from verified facts. Credit is not permission.

Credit every outside source in `NOTICE` (author, title, link) and name it near the start of the skill. For upstream repositories, link them and describe their contribution in every README translation, including the English original.

Use fictional examples. Keep private projects, personal identifiers, machine paths, tokens, raw transcripts, player logs and build output out of the repository.

## Shipping a skill change

1. Keep plugin-relative skill lists and versions identical in the affected plugin's `.claude-plugin/plugin.json` and `.antigravity-plugin/plugin.json`. Bump its version in both and in the root `.claude-plugin/marketplace.json`. Record each shipped change in `CHANGELOG.md`.
2. Link skills in `README.md` and `README.zh-CN.md`. After version or list changes, preview `python scripts/readme_status.py`, then run it with `--write` and review both files.

## Checking a change

1. Before committing, run `python scripts/check_skills.py`, `python scripts/readme_status.py --check` and `python -m unittest discover -s tests`. Report failures and skips.
2. For skill changes, install the local copy in one agent. For a folder install, run `python scripts/export_profile.py lite --out <empty-folder>` (or `full`). In a fresh session in a real Minecraft project, describe the task without naming the skill. For profile changes, verify Lite → Full → Lite in separate fresh sessions.
3. Confirm the skill fired on its own and the agent followed its steps. A manual selection tests the instructions, not discovery. Record the agent, missed steps and unverified checks in the commit message; leave incomplete checks open.
