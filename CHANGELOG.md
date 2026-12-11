# Changelog

## 0.3.0 (2026-12-11)

- New `beta` bucket: general game-development skills not written for Minecraft.
- `game-balancing` (beta): research-backed balancing rules, a standard-library Python toolkit (`scripts/balance_tools.py`) with a worked example, research findings with DOIs and a playtest template.
- `check_skills.py` flags unquoted frontmatter values with `: ` (strict YAML parsers such as `npx skills` skip such a skill; Claude Code doesn't).

## 0.2.0 (2026-12-11)

- Works beyond Claude Code: install routes for Codex, GitHub Copilot, Gemini CLI, DeepSeek Harness (via `.agents/skills/`) and every agent `npx skills` supports; a note for agents without skill support.
- Agent-neutral wording in the skills (the project's agent file instead of `CLAUDE.md` only).
- `scripts/check_skills.py` + CI: Agent Skills frontmatter, unique names, links inside the skill folder, manifest and README in step.
- AGENTS.md "Works in every agent" rules for new skills.

## 0.1.0 (2026-12-11)

- First version: dev skills `mc-intake`, `mc-porting`, `mc-dev-client-test`, `mc-crash-diagnosis`, `mc-instance`, `mc-licence-check`; art skill `minecraft-style-art` (moved in unchanged from the author's standalone plugin).
- Apache-2.0 licence; outside sources credited in NOTICE.
