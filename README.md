# skills-minecraft: agent skills for Minecraft mod development

English | [简体中文](README.zh-CN.md)

Skills for working on Minecraft mods and modpacks across projects, loaders and versions: Fabric, NeoForge and Forge, from 1.20.1 to 26.x. They hold what is the same in every project. Each project's own agent file (`AGENTS.md`, `CLAUDE.md`, …) holds its remotes, release steps and rules.

The skills use the open **Agent Skills** format (one folder per skill with a `SKILL.md`: `name` + `description` frontmatter, then plain Markdown), so they work with any model and any agent that reads skills. Pick **one** install route per agent: two routes give every skill twice.

## Choose a profile

- **Lite** (`mc-modding`) builds, tests and publishes mods and modpacks. It includes in-game art, quests, balancing and release automation. Existing plugin users already have Lite.
- **Full** adds `mc-creator` for [player guides, cinematic shots, video editing and social announcements](#full-only-creator-beta). Install both plugins, once each. To return to Lite, uninstall only `mc-creator` in the same scope and restart the agent. Neither profile starts an MCP server or connects a social account.

These are install choices, not modes you switch in a prompt. A clone contains both. Beta means a skill is still settling, not that it requires Full.

## Install

The commands below start with Lite. For Full, add the creator plugin in the same scope. Both plugin inventories were checked with a local Claude Code marketplace. The other client-specific Full routes are unverified; use the filtered export for an exact selection.

### Claude Code (plugin, updates itself)

```
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
# Full only:
claude plugin install mc-creator@skills-minecraft
```

Add `--scope project` (shared settings) or `--scope local` (this checkout only) to turn it on for one project.

### Codex (plugin, updates at startup)

```
codex plugin marketplace add HarrytheCake/skills-minecraft
codex plugin add mc-modding@skills-minecraft
# Full only:
codex plugin add mc-creator@skills-minecraft
```

### GitHub Copilot (CLI and VS Code)

```
copilot plugin marketplace add HarrytheCake/skills-minecraft
copilot plugin install mc-modding@skills-minecraft
# Full only:
copilot plugin install mc-creator@skills-minecraft
```

In VS Code: **Chat: Install Plugin From Source**, then `https://github.com/HarrytheCake/skills-minecraft`.

### Gemini CLI (re-run to update)

```
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/dev
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/art
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/beta   # optional
# Full only:
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path creator/skills/beta
```

### Antigravity CLI (`agy`)

The repo is an Antigravity plugin (`.antigravity-plugin/plugin.json`); install it from a clone:

```
git clone https://github.com/HarrytheCake/skills-minecraft.git
agy plugin install ./skills-minecraft      # to update: git -C skills-minecraft pull, then install again
# Full only:
agy plugin install ./skills-minecraft/creator
```

Already using the Claude Code plugin? `agy plugin import claude` copies it over instead.

### Folder installs (DeepSeek Harness, npx skills and others)

From a clone with Python 3.9+, run **one** command. Choose a new or empty output directory outside the checkout:

```sh
python scripts/export_profile.py lite --out ../mc-lite
python scripts/export_profile.py full --out ../mc-full
```

Copy the folders inside the exported `skills/` into your agent's skills directory (`.agents/skills/` for a dsh project), or use `npx skills@latest add ../mc-full -a universal` for Full (replace `../mc-full` with `../mc-lite` for Lite). Keep the exported `LICENSE` and `NOTICE`. Recursive installs from the repository may find both plugins. To update or switch, export to a fresh directory and replace only the skills installed from this collection. Remove the creator skills listed below when switching back to Lite.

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
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | Writing or reviewing mixins: API first, the lightest injector (MixinExtras before `@Redirect`/`@Overwrite`), loud failures, mixing into other mods, side-correct configs; links to the official docs and a checker for configs and risky injectors |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | Lag, stutter, low FPS or TPS: a repeatable scene, baseline runs, spark/JFR profiling, the usual fixes in render and tick code, and a frame-time comparison that knows the noise |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | Player-visible text and its languages: key naming, `Component.translatable` arguments, en_us fallback, layouts for long and CJK text, translators; a checker for every lang file |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | Working with other mods without requiring them: declaring them, compile-only dependencies, isolated compat code, plugin entrypoints (Mod Menu, JEI, REI, EMI, Jade); a checker for undeclared and unsafe references |

### art

| Skill | Use it when |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | Making or reviewing vanilla-style models and pixel textures, with a texture checker (size, animation, palette, noise, light direction; previews and a 3×3 tiling wall); style files for GregTech, Mekanism, AE2, Create, generic tech and magic, measured from the mods themselves, multiblocks included |

### beta

First drafts and general game-development skills that weren't written for Minecraft. They work, but may change, gain Minecraft-specific parts, or move out.

| Skill | Use it when |
|---|---|
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | Designing or reviewing a mod's screens, menus and HUD: scaled-grid layout, vanilla panel and sprite metrics, text that fits every language, checks at every GUI scale |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | Getting client and server sides right: client code kept off dedicated servers, a mod's side declarations, networking when one side lacks the mod, pack side flags; a checker that compares jars, packwiz/`.mrpack` flags and Modrinth's side fields |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | Automated tests: JUnit for logic, GameTests in a headless world, Fabric client game tests, CI; which API each loader and version uses |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | Generating models, loot tables, recipes, tags and lang from code, and keeping the output in step with it |
| [`mc-mod-ci`](skills/beta/mc-mod-ci/SKILL.md) | Automating a mod's builds and releases: GitHub Actions, GitHub releases once per version, Modrinth/CurseForge publishing, secrets; a workflow template and a release-setup checker |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | Automating a modpack's releases with packwiz: update channel, `.mrpack` export, GitHub release, Modrinth upload with a token-testing dry run, checking the release after it's out |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | Getting a modpack's facts before writing for it: mods, real item and fluid IDs with names, tags, recipes (what makes or uses an item), existing FTB Quests and their broken references; a mod's texture style and file-defined multiblocks measured, with a scrubbed hand-off to an outside agent; read-only, with queries and a freshness check |
| [`mc-quests`](skills/beta/mc-quests/SKILL.md) | Writing or changing FTB Quests books (1.20.1 and 1.21.1 lines) through a JSON working copy: three-way merge that never overwrites hand or in-game edits, new quests with automatic layout learned from the chapter or from other packs, checks for broken dependencies and unknown items |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | Balancing numbers, difficulty, economies, drop rates or matchups, with a Python toolkit (win rates, Elo, Monte Carlo, exploit search, playtests) |

### Full only: creator (beta)

| Skill | Use it when |
|---|---|
| [`mc-guide`](creator/skills/beta/mc-guide/SKILL.md) | Writing a player guide with prerequisites, actions and visible results verified against one release |
| [`mc-cinematics`](creator/skills/beta/mc-cinematics/SKILL.md) | Planning camera moves and editing showcase timelines with the optional ImmersiveCinematics Editor MCP server before recording |
| [`mc-video`](creator/skills/beta/mc-video/SKILL.md) | Cutting a gameplay recording and timing SRT captions; local MP4 rendering requires FFmpeg with libx264 and ffprobe |
| [`mc-social-publish`](creator/skills/beta/mc-social-publish/SKILL.md) | Reviewing one post per destination offline, then handing approved videos to AiToEarn MCP or submitting through Social-Auto-Upload |

### Optional integrations and credits

Full works without connected accounts. None of the following projects is bundled or started on install. Live editor and publishing connections are unverified.

- **Camera direction:** [SanZiNEO/ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) provides the in-game camera and [SanZiNEO/ImmersiveCinematicsEditor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor) provides the timeline and local MCP server. [Connect the editor](creator/skills/beta/mc-cinematics/MCP.md) for keyframes, not video capture. [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) provides rendering and inspection after recording.
- **Connected publishing:** [yikart/AiToEarn](https://github.com/yikart/AiToEarn) provides the [regional MCP connection](creator/skills/beta/mc-social-publish/aitoearn.md). The local script reserves the job; the authorized agent checks channel capabilities and submits it.
- **Local CLI:** [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) provides [the optional uploader](creator/skills/beta/mc-social-publish/SAU.md) for immediate public MP4 posts to Douyin, Xiaohongshu, Kuaishou and YouTube. Verify the account and final result separately. No Bilibili uploader is included.

## Contributing

Read [`AGENTS.md`](AGENTS.md) (how skills here are written) and [`SCOPE.md`](SCOPE.md) (what gets in). `python scripts/check_skills.py` checks the format; CI runs it on every push. Plans: [`docs/PLAN.md`](docs/PLAN.md).

## Licence and credits

The plugin layout follows [mattpocock/skills](https://github.com/mattpocock/skills). [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) and [mc-dev](https://github.com/sikadi233-hub/mc-dev) inspired the intake questions and version groupings. [biliup/biliup](https://github.com/biliup/biliup) informed the distinction between submission and publication; it is not a bundled provider.

Apache-2.0 ([`LICENSE`](LICENSE)). Credits for outside material, including the Blockbench Wiki "Minecraft Style Guide" behind the art skill, are in [`NOTICE`](NOTICE). Minecraft is a trademark of Mojang Synergies AB; this project is not affiliated with Mojang or Microsoft.
