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
- Resource packs and datapacks, standalone or as a mod's `assets/` and `data/`.
- Mod screens, menus and HUDs.
- Licences and permissions around mods, modpacks and content.
- Any agent that reads Agent Skills (Claude Code, Codex, Copilot, Gemini CLI, DeepSeek Harness, the `npx skills` family). A skill that needs one agent's own features goes in that agent's project files instead.

## Profiles

- **Lite** is the root `mc-modding` plugin. It includes building and publishing the playable mod or pack: in-game art, quests and balance, testing, CI, project READMEs and storefront descriptions, release notes and artifact uploads.
- **Full** adds `creator/` (`mc-creator`). Its work starts with explaining or promoting the release outside the game: player tutorials, editing gameplay footage and preparing or delivering approved social posts. A mod upload never authorizes a social post. Keep provider credentials and project-specific automation outside the skills.
- **MCP is optional.** Add a connector only for a demonstrated gap in the script or CLI workflow. Put a dev-client bridge in Lite, editor and social integrations in the creator add-on. Document opt-in setup, a capability check, separate preview and write operations and a fallback without MCP. Installation must not start a server or authorize publication.

## Beta

`skills/beta/` holds two kinds: general game-development skills (balancing, design, playtesting) that help mod work although they aren't Minecraft-specific, and Minecraft skills drafted before a real session used them (`mc-gui-design`). Both clear the same bar otherwise. A general skill graduates once it carries Minecraft-specific guidance used in a real mod; a draft graduates once real sessions used it and its fixes are in.

## Out of scope (for now)

- Bukkit/Spigot/Paper plugins.
- Always-on MCP services, bundled social accounts, and project-specific publishing adapters.
- Copies of loader documentation or API references: the skill names where to read them.
