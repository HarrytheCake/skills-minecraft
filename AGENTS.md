# Writing skills in this repo

For anyone (person or agent) adding or changing a skill.

## Layout

- Choose the plugin root by the deliverable: `.` (`mc-modding`, Lite) for the playable mod/pack and its release; `creator/` (`mc-creator`, added in Full) for external guides, video and promotion. Full is the union. Keep publisher credentials, optional editor tools and creator MCP integrations out of Lite.
- Within that root, one skill = one folder `skills/<bucket>/<name>/` with a `SKILL.md`; long reference goes in a sibling file the `SKILL.md` points at (e.g. `mc-porting/BOUNDARIES.md`), scripts in `scripts/` inside the skill folder.
- Buckets: `dev` (code, builds, tests, instances), `art` (models, textures, sounds), `beta` (general game-development skills not written for Minecraft, or skills still settling; frontmatter `metadata:` → `status: beta` and a **Beta** note under the title). A skill leaves `beta` by moving to its topic bucket and dropping both marks. A new bucket needs a reason in `SCOPE.md`.
- List each skill in its own plugin's `.claude-plugin/plugin.json` and matching `.antigravity-plugin/plugin.json` using plugin-relative paths. Link it from the repository's `README.md` and every translation (`README.zh-CN.md`). Bump both copies of the affected plugin version and its entry in the root `.claude-plugin/marketplace.json`; add a `CHANGELOG.md` line for every change that ships.
- After changing a plugin version or skill list, preview `python scripts/readme_status.py`, then use `--write` to refresh the marked sections in both READMEs. `python scripts/readme_status.py --check` and `python scripts/check_skills.py` must pass before a commit; CI checks both.

## How a skill is written

Follow the `writing-for-agents` skill (mattpocock-skills). In short:

- **Description = the trigger.** Front-load the leading word; one trigger per distinct case; it's loaded every turn, so every word earns its place.
- **Steps end on a completion criterion** the agent can check ("exit 0 and the PASS line", not "until it works").
- **Point at the environment instead of copying it.** Version numbers, Loom/NeoForge/Fabric API versions and pack formats go stale: name the file or page that has them (`gradle.properties`, `version.properties`, the loader's meta API), and keep only what no file says (the gotcha, the reason).
- **State the target behaviour.** A prohibition only as a hard guardrail, paired with what to do instead.
- **Facts are checked.** A version boundary or API claim that hasn't been confirmed in a real build is marked *(unchecked)*.
- **Use the project's words.** Terms are defined in `GLOSSARY-MAP.md` → `docs/glossary/` (library, evaluation, release and evidence, inspection and style). A new term, or a changed meaning, is written there in the same change.

## Works in every agent

The repo serves Claude Code, Codex, Copilot, Gemini CLI, Antigravity, DeepSeek Harness and every agent `npx skills` installs for. They share the Agent Skills format and little else, so:

- **Frontmatter:** `name` (= folder name, lowercase-hyphen, ≤ 64 characters) and `description` (one line, ≤ 1024 characters). Add other keys only when needed; `disable-model-invocation` is read by Claude Code and dsh and ignored elsewhere, so a skill must still make sense when the agent loads it on its own.
- **Names are unique across buckets.** Installers copy skills flat into one folder (dsh reads only `<root>/<name>/SKILL.md`).
- **A skill folder stands alone.** Links and scripts point only inside their own folder; installers copy one folder at a time.
- **Agent-neutral wording.** Say "the agent", "the project's agent file (`AGENTS.md`, `CLAUDE.md`, …)", "ask the user"; never one agent's tool names (`AskUserQuestion`, `Bash`, `Task`) or slash-command syntax as the only way.
- **Scripts** run on Windows, macOS and Linux with nothing beyond Python 3 standard library or a POSIX shell + PowerShell pair, and are called with their path relative to the skill folder.

## What stays out

- Anything about one project: its remotes, release steps, instance names, players, tokens, private paths. That lives in the project's own agent file or project skills.
- Personal data of any kind: names, UUIDs, e-mail addresses, Windows user names, server logs with players in them. Examples use made-up names (`Mock_Pl4yer`).
- Text copied from other people's docs or repos, unless their licence allows it. Ideas are fine; wording is rewritten.

**Every outside source gets a credit** in `NOTICE` (author, title, link), and the skill names its source in its first lines, like `minecraft-style-art` does. When using another repository's work, also link the upstream repository in the GitHub README and every translation, and say what it contributed.

## Checking a change

1. `python scripts/check_skills.py` and `python -m unittest discover -s tests` pass.
2. Install the local copy in one agent (Claude Code: `claude plugin marketplace add <this folder>` + `claude plugin install mc-modding@skills-minecraft`, plus `claude plugin install mc-creator@skills-minecraft` for Full; folder installs: `python scripts/export_profile.py lite --out <empty folder>` or replace `lite` with `full`). Start a new session in a real Minecraft project and give it a task that should trigger the skill. For profile changes, verify Lite, Full and the return to Lite in fresh sessions.
3. Done = the skill fired on its own and the session followed its steps. Note the agent used and anything it skipped or got wrong in the commit message.
