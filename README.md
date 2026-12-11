# skills-minecraft: agent skills for Minecraft mod development

English | [简体中文](README.zh-CN.md)

Skills for working on Minecraft mods and modpacks across projects, loaders and versions: Fabric, NeoForge and Forge, from 1.20.1 to 26.x. They hold what is the same in every project. Each project's own agent file (`AGENTS.md`, `CLAUDE.md`, …) holds its remotes, release steps and rules.

The skills use the open **Agent Skills** format (one folder per skill with a `SKILL.md`: `name` + `description` frontmatter, then plain Markdown), so they work with any model and any agent that reads skills. Pick **one** install route per agent: two routes give every skill twice.

## Install

### Claude Code (plugin, updates itself)

```
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
```

Add `--scope project` (shared settings) or `--scope local` (this checkout only) to turn it on for one project.

### Codex (plugin, updates at startup)

```
codex plugin marketplace add HarrytheCake/skills-minecraft
codex plugin add mc-modding@skills-minecraft
```

### GitHub Copilot (CLI and VS Code)

```
copilot plugin marketplace add HarrytheCake/skills-minecraft
copilot plugin install mc-modding@skills-minecraft
```

In VS Code: **Chat: Install Plugin From Source**, then `https://github.com/HarrytheCake/skills-minecraft`.

### Gemini CLI (re-run to update)

```
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/dev
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/art
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/beta   # optional
```

### DeepSeek Harness (dsh)

dsh reads skill folders from `.agents/skills/` in a project and `~/.agents/skills/` for the user, which is where `npx skills` puts them:

```
npx skills@latest add HarrytheCake/skills-minecraft -a universal       # this project: .agents/skills/
npx skills@latest add HarrytheCake/skills-minecraft -a codex -g        # every project: ~/.agents/skills/
```

### Any other agent (Cursor, OpenCode, Windsurf, Amp, Cline, Goose, …)

```
npx skills@latest add HarrytheCake/skills-minecraft -a <agent>   # omit -a to choose; -g for all projects
npx skills@latest update                                         # later, to update
```

### Agents without skill support

Point the agent at the skill it needs from your project's agent file, e.g. in `AGENTS.md`: "Before porting a mod, read `https://github.com/HarrytheCake/skills-minecraft/blob/main/skills/dev/mc-porting/SKILL.md`." Or paste the `SKILL.md` into the conversation.

## Skills

All skills can be picked up by the agent when the task matches; you can also call them by name (`/<name>` where the agent supports it).

### dev

| Skill | Use it when |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | Starting work in a Minecraft project the agent doesn't know yet, or a request with no version or loader given |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | Moving a mod to another Minecraft version or loader, or code that breaks across versions |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | Checking a mod in a running dev client: smoke test, self-test mode, screenshots |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | A crash, a mixin failure, a mod that won't load, or a mod conflict |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | Reading or changing a Prism Launcher instance: mods, configs, logs |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | Shipping, bundling, porting or borrowing from someone else's mod, code, art or text |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | Choosing libraries and APIs for a mod or pack by scope: loader API only, or config/UI/transfer/multiblock/rendering libraries, Create/AE2/GregTech addons, KubeJS/ProbeJS/packwiz; a catalogue by need with a live-check script |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | Making, porting or fixing a resource pack or a mod's `assets/`: pack formats, models, item definitions, GUI sprites, sounds, lang; missing textures or models; a checker for packs, zips and mod jars |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | Making, porting or fixing a datapack or a mod's `data/`: functions, tags, recipes, loot tables, worldgen, the 1.21 folder renames; with the same checker |

### art

| Skill | Use it when |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | Making or reviewing vanilla-style models and pixel textures, with a texture checker (size, animation, palette, noise, light direction; previews and a 3×3 tiling wall) |

### beta

First drafts and general game-development skills that weren't written for Minecraft. They work, but may change, gain Minecraft-specific parts, or move out.

| Skill | Use it when |
|---|---|
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | Designing or reviewing a mod's screens, menus and HUD: scaled-grid layout, vanilla panel and sprite metrics, text that fits every language, checks at every GUI scale |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | Getting client and server sides right: client code kept off dedicated servers, a mod's side declarations, networking when one side lacks the mod, pack side flags; a checker that compares jars, packwiz/`.mrpack` flags and Modrinth's side fields |
| [`mc-mod-ci`](skills/beta/mc-mod-ci/SKILL.md) | Automating a mod's builds and releases: GitHub Actions, GitHub releases once per version, Modrinth/CurseForge publishing, secrets; a workflow template and a release-setup checker |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | Automating a modpack's releases with packwiz: update channel, `.mrpack` export, GitHub release, Modrinth upload with a token-testing dry run, checking the release after it's out |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | Balancing numbers, difficulty, economies, drop rates or matchups, with a Python toolkit (win rates, Elo, Monte Carlo, exploit search, playtests) |

## Contributing

Read [`AGENTS.md`](AGENTS.md) (how skills here are written) and [`SCOPE.md`](SCOPE.md) (what gets in). `python scripts/check_skills.py` checks the format; CI runs it on every push. Plans: [`docs/PLAN.md`](docs/PLAN.md).

## Licence and credits

Apache-2.0 ([`LICENSE`](LICENSE)). Credits for outside material, including the Blockbench Wiki "Minecraft Style Guide" behind the art skill, are in [`NOTICE`](NOTICE). Minecraft is a trademark of Mojang Synergies AB; this project is not affiliated with Mojang or Microsoft.
