# Scope

What belongs in this library, and the bar for a new skill or a change.

## The bar

A new skill or a change goes in when it clears all three:

1. **Observed failure.** A real session went wrong or needed the same explanation again: what was asked, what Claude did, what was expected. "It would be nice if…" waits until it happens.
2. **Works in more than one project.** It applies to Minecraft modding in general, or to at least two of the author's projects. One project's procedure belongs in that project's `.claude/skills/`.
3. **Can't be looked up cheaply.** A fact one command or one file shows (a version number, a pack format) is pointed at, not copied.

## Token efficiency and time to completion

**Fewer agent tokens and less time to the same verified result are product goals for both Lite and Full.** A shorter prompt is not a saving if the agent needs more retries, the user does more work, or a required test is skipped.

- Keep always-loaded descriptions short. Load references only for the task at hand. Use repeatable scripts for measurements and checks; return a concise verdict and the location of detailed evidence rather than entire logs.
- Reuse verified artifacts while their inputs are unchanged. Invalidate them when the build, configuration or source changes. Preserve review, permission and publication checks even on retries.
- Compare against the same task without the skills before claiming savings. Report completion, tokens, elapsed time and human intervention together. See the [workflow evaluation criteria](docs/PLAN.md#workflow-readiness-and-efficiency).

## Total toolkit size

**Minimize the total download and disk space needed for the user's task, not just the size of the skills.** Full adds capabilities, not a requirement to install every backend. Count the selected profile, runtimes, build caches, optional tools, model weights and temporary working space. Show the cold setup and what is actually missing on this machine separately. Count shared dependencies once, mark unknowns and ask before substantial downloads.

Reuse suitable installed tools first. For a thumbnail, a real screenshot and local title may suffice. If generation is needed and the user accepts the cost and specific upload, hosted GPT Image can replace a multi-gigabyte local model. Keep local generation available for offline or private work. A disk budget never authorizes a network transfer or spending.

## In scope

- Fabric, NeoForge, Forge (1.20.1 and newer first; older lines only when a project needs them).
- Client and server mods, modpacks (packwiz, `.mrpack`), mod testing and crash diagnosis.
- The launchers players and developers use: Prism Launcher and the rest of the MultiMC family, and the official launcher; others (the CurseForge app, Modrinth App, ATLauncher, …) when a user needs them.
- Vanilla-style art: models, textures, later sounds.
- Resource packs and datapacks, standalone or as a mod's `assets/` and `data/`.
- Mod screens, menus and HUDs.
- Licences and permissions around mods, modpacks and content.
- Any agent that reads Agent Skills (Claude Code, Codex, Copilot, Gemini CLI, DeepSeek Harness, the `npx skills` family). A skill that needs one agent's own features goes in that agent's project files instead.

## Profiles

- **Lite** is the root `mc-modding` plugin. It includes building and publishing the playable mod or pack: in-game art, quests and balance, testing, CI, project READMEs and storefront descriptions, release notes and artifact uploads.
- **Full** adds `creator/` (`mc-creator`). Its work starts with explaining or promoting the release outside the game: player tutorials, editing gameplay footage and preparing or delivering approved social posts. A mod upload never authorizes a social post. Keep provider credentials and project-specific automation outside the skills.
- **MCP is optional.** Add a connector only for a demonstrated gap in the script or CLI workflow. The dev-client bridge is its own repository, [cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp); Lite has only the skill for it (`mc-game-bridge`). Editor and social integrations go in the creator add-on. Document opt-in setup, a capability check, separate preview and write operations and a fallback without MCP. Installation must not start a server or authorize publication.

## Beta

`skills/beta/` holds two kinds: general game-development skills (balancing, design, playtesting) that help mod work although they aren't Minecraft-specific, and Minecraft skills drafted before a real session used them (`mc-gui-design`). Both clear the same bar otherwise. A general skill graduates once it carries Minecraft-specific guidance used in a real mod; a draft graduates once real sessions used it and its fixes are in.

## Out of scope (for now)

- Bukkit/Spigot/Paper plugins.
- Always-on MCP services, bundled social accounts, and project-specific publishing adapters.
- Copies of loader documentation or API references: the skill names where to read them.
