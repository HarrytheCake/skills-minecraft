# Changelog

## 0.2.0 (2026-12-11)

- Works beyond Claude Code: install routes for Codex, GitHub Copilot, Gemini CLI, DeepSeek Harness (via `.agents/skills/`) and every agent `npx skills` supports; a note for agents without skill support.
- Agent-neutral wording in the skills (the project's agent file instead of `CLAUDE.md` only).
- `scripts/check_skills.py` + CI: Agent Skills frontmatter, unique names, links inside the skill folder, manifest and README in step.
- AGENTS.md "Works in every agent" rules for new skills.

## 0.1.0 (2026-12-11)

- First version: dev skills `mc-intake`, `mc-porting`, `mc-dev-client-test`, `mc-crash-diagnosis`, `mc-instance`, `mc-licence-check`; art skill `minecraft-style-art` (moved in unchanged from the author's standalone plugin).
- Apache-2.0 licence; outside sources credited in NOTICE.
