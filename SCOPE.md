# Scope

What belongs in this library, and the bar for a new skill or a change.

## The bar

A new skill or a change goes in when it clears all three:

1. **Observed failure.** A real session went wrong or needed the same explanation again: what was asked, what Claude did, what was expected. "It would be nice if…" waits until it happens.
2. **Works in more than one project.** It applies to Minecraft modding in general, or to at least two of the author's projects. One project's procedure belongs in that project's `.claude/skills/`.
3. **Can't be looked up cheaply.** A fact one command or one file shows (a version number, a pack format) is pointed at, not copied.

## In scope

- Fabric, NeoForge, Forge (1.20.1 and newer first; older lines only when a project needs them).
- Client and server mods, modpacks (Prism Launcher, packwiz, `.mrpack`), mod testing and crash diagnosis.
- Vanilla-style art: models, textures, later sounds.
- Licences and permissions around mods, modpacks and content.
- Any agent that reads Agent Skills (Claude Code, Codex, Copilot, Gemini CLI, DeepSeek Harness, the `npx skills` family). A skill that needs one agent's own features goes in that agent's project files instead.

## Beta

General game-development skills (balancing, design, playtesting) are welcome in `skills/beta/` when they help mod work, even though they aren't Minecraft-specific. They clear the same bar, and graduate to a topic bucket once they carry Minecraft-specific guidance that was used in a real mod.

## Out of scope (for now)

- Bukkit/Spigot/Paper plugins.
- MCP servers. One is planned only if the dev-client test loop proves slow (`docs/PLAN.md`, phase 3).
- Copies of loader documentation or API references: the skill names where to read them.
