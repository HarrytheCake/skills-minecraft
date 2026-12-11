# Writing skills in this repo

For anyone (person or agent) adding or changing a skill.

## Layout

- One skill = one folder `skills/<bucket>/<name>/` with a `SKILL.md`; long reference goes in a sibling file the `SKILL.md` points at (e.g. `mc-porting/BOUNDARIES.md`), scripts in `scripts/` inside the skill folder.
- Buckets: `dev` (code, builds, tests, instances), `art` (models, textures, sounds). A new bucket needs a reason in `SCOPE.md`.
- Every skill folder is listed in `.claude-plugin/plugin.json` `skills`, and in the README table. Bump `version` in `plugin.json` and add a `CHANGELOG.md` line for every change that ships.

## How a skill is written

Follow the `writing-for-agents` skill (mattpocock-skills). In short:

- **Description = the trigger.** Front-load the leading word; one trigger per distinct case; it's loaded every turn, so every word earns its place.
- **Steps end on a completion criterion** the agent can check ("exit 0 and the PASS line", not "until it works").
- **Point at the environment instead of copying it.** Version numbers, Loom/NeoForge/Fabric API versions and pack formats go stale: name the file or page that has them (`gradle.properties`, `version.properties`, the loader's meta API), and keep only what no file says (the gotcha, the reason).
- **State the target behaviour.** A prohibition only as a hard guardrail, paired with what to do instead.
- **Facts are checked.** A version boundary or API claim that hasn't been confirmed in a real build is marked *(unchecked)*.

## What stays out

- Anything about one project: its remotes, release steps, instance names, players, tokens, private paths. That lives in the project's own `CLAUDE.md` or `.claude/skills/`.
- Personal data of any kind: names, UUIDs, e-mail addresses, Windows user names, server logs with players in them. Examples use made-up names (`Mock_Pl4yer`).
- Text copied from other people's docs or repos, unless their licence allows it. Ideas are fine; wording is rewritten.

**Every outside source gets a credit** in `NOTICE` (author, title, link), and the skill names its source in its first lines, like `minecraft-style-art` does.

## Checking a change

1. Install the local copy (`claude plugin marketplace add <this folder>`, `claude plugin install mc-modding@harrythecake`), start a new session in a real Minecraft project, and give it a task that should trigger the skill.
2. Done = the skill fired on its own and the session followed its steps. Note anything it skipped or got wrong in the commit message.
