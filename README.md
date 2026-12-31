# Minecraft Modding Skills

<!-- AUTO:badges:start -->

[![Checks on main](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml)
[![Lite: 30 skills](https://img.shields.io/badge/Lite-30%20skills-216e4e)](#lite)
[![Full: 38 skills](https://img.shields.io/badge/Full-38%20skills-5145a5)](#full)
[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-40536b)](LICENSE)

<!-- AUTO:badges:end -->

**English** · [简体中文](README.zh-CN.md) · [Install](#install) · [Skills](#skills) · [Verification](#verification) · [Changelog](CHANGELOG.md)

Give your coding agent a way to check a Minecraft project before it changes it. Port a Fabric mod, trace a NeoForge crash, check a Forge release, or turn a working build into a player guide and a short showcase.

![Frost sabre, salmon nigiri, watermelon and wrench drawn as 16×16 Minecraft items, each in an inventory slot](docs/images/example-items.png)

![Battery box, crusher and electric furnace drawn as Minecraft blocks, each idle and working](docs/images/example-machines.png)

*Agents made these while we built the [art skill](#art): items drawn pixel by pixel, and machines shown idle and working.*

## New to modding? (beta)

You need no code and no modding knowledge. Open [Claude Code](https://code.claude.com/docs/en/overview) and paste this, with your own idea at the end:

```text
Install the Minecraft skills from https://github.com/HarrytheCake/skills-minecraft as its README says.
Then don't wait for a restart: read the mc-first-mod skill from it and follow it with me.
I have never made a mod. My idea: a magic mod
```

Your agent asks a few simple questions, tells you what it wants to install, and builds a first small version that you try in the game. Already installed? Then “I want to make a magic mod” is enough. To come back later, say “continue my first mod”.

**This is a beta.** We tested how it starts, not yet the whole way to a finished mod with a real beginner. Something went wrong? [Tell us](https://github.com/HarrytheCake/skills-minecraft/issues).

## Choose a profile

<!-- AUTO:profiles:start -->

| Profile | Plugins in this checkout | Skills | Of which beta |
|---|---|---:|---:|
| **Lite** | [`mc-modding` 0.24.1](.claude-plugin/plugin.json) | 30 | 14 |
| **Full** | [`mc-modding` 0.24.1](.claude-plugin/plugin.json) + [`mc-creator` 0.18.0](creator/.claude-plugin/plugin.json) | 38 | 22 |

<!-- AUTO:profiles:end -->

### Lite

**Build and ship a mod or modpack.** Includes code, tests, in-game art, quests, balancing, READMEs and release workflows. If you already use `mc-modding`, you have Lite.

> Try it: “Check the loaders and versions in our README against the published files. Flag anything we claim to support but haven’t tested.”

### Full

**Add a player guide or showcase.** Full includes Lite and the [creator skills](#full-only-creator-beta) for directing camera shots, recording silent previews, editing and narrating footage, making thumbnails, checking the final video and previewing social posts. The add-on starts no servers and connects no accounts on install.

> Try it: “Plan a six-second reveal for this machine. Show the input, activation and result. I don’t have an editor connected.”

**Full doesn't require large model downloads.** From a checkout, `python scripts/export_profile.py full --size` measures the uncompressed folder export (use `lite` for Lite). [Budget external tools and caches separately](skills/beta/mc-environment/FOOTPRINT.md). A thumbnail can use a real screenshot or an explicitly approved hosted edit instead of local model weights.

Choose at install time. **Beta** describes maturity, not the profile. The counts above come from the manifests on this branch; the live check badge tracks pushes to `main`.

## Install

Use **one** route per agent. With Claude Code, install Lite first:

```sh
claude plugin marketplace add HarrytheCake/skills-minecraft
claude plugin install mc-modding@skills-minecraft
```

For Full, add the creator plugin in the same scope:

```sh
claude plugin install mc-creator@skills-minecraft
```

Add `--scope project` (shared settings) or `--scope local` (this checkout only) for one project. Start a new session and try a prompt above. To return to Lite, uninstall only `mc-creator` in the same scope and restart.

<details>
<summary><strong>Codex, GitHub Copilot, Gemini CLI and Antigravity</strong></summary>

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
gemini skills install https://github.com/HarrytheCake/skills-minecraft.git --path skills/beta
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

</details>

<details>
<summary><strong>Folder installs (DeepSeek Harness, npx skills and others)</strong></summary>

From a clone with Python 3.9+, run **one** command. Choose a new or empty output directory outside the checkout:

```sh
python scripts/export_profile.py lite --out ../mc-lite
python scripts/export_profile.py full --out ../mc-full
```

Copy the folders inside the exported `skills/` into your agent's skills directory (`.agents/skills/` for a dsh project), or use `npx skills@latest add ../mc-full -a universal` for Full (replace `../mc-full` with `../mc-lite` for Lite). Keep the exported `LICENSE` and `NOTICE`. Recursive installs from the repository may find both plugins. To update or switch, export to a fresh directory and replace only the skills installed from this collection. Remove the creator skills listed below when switching back to Lite.

### Agents without skill support

Point the agent at the skill it needs from your project's agent file, e.g. in `AGENTS.md`: "Before porting a mod, read `https://github.com/HarrytheCake/skills-minecraft/blob/main/skills/dev/mc-porting/SKILL.md`." Or paste the `SKILL.md` into the conversation.

</details>

### Optional companion skills

For general engineering work on a mod, we recommend [mattpocock/skills](https://github.com/mattpocock/skills) (MIT). Try `diagnosing-bugs` to isolate a regression and `tdd` to write a failing test before fixing it. Use `domain-modeling` for project terminology, `writing-for-agents` for `AGENTS.md` and `pr` for pull request descriptions.

Neither Lite nor Full bundles these skills. Run `npx skills@latest add mattpocock/skills`, select the skills you want plus `setup-matt-pocock-skills`, then run `/setup-matt-pocock-skills` once per repository in your agent.

## Verification

| Area | Checked | Not verified here |
|---|---|---|
| Claude Code | Local marketplace install, automatic triggers and reverting to Lite | Plugin installs in other clients |
| Folder exports | Exact Lite and Full contents, standalone scripts | Automatic selection in every downstream agent |
| Launcher discovery | Windows portable Prism and official launcher markers; fixture checks for custom game folders and inherited versions | Live official version selection, other MultiMC variants and non-Windows defaults |
| Fabric starter and release | Offline Gradle clean build with cached dependencies, jar checks, wrapper pin fixtures and saved GitHub and Modrinth listings | Wrapper generation, cold setup, gameplay and live publication |
| Dev client and porting tools | Synthetic foreground processes, Java test harness, mock Windows calls and invented mappings | Minecraft tick hooks, live [window capture](skills/dev/mc-dev-client-test/WINSHOT.md) and mixin application after a port |
| Add-on release | NeoForge add-on metadata checked against a real Create 6.0.10 jar; Forge and NeoForge fixtures | Live publication |
| Block textures | Builder and checker tests; the author's scores from rendered pictures | How the blocks look in a running game |
| Recording | Live Minecraft [OBS Window Capture](creator/skills/beta/mc-recording/OBS.md) with game audio on Windows | OBS Game Capture, live ImmersiveCinematics preview and in-game native camera export |
| Video | Synthetic capture, editing, caption timing and black, frozen or silent footage detection | Editor preview and manual content review |
| Covers | English and Chinese titles on synthetic frames, full JPEG and small proof | Image generation services and models |
| Narration | Local Windows speech (en-US, zh-TW), WAV timing and audio mixing | Pronunciation review, zh-CN synthesis |
| Social posts | [Offline rehearsal](tests/test_distribution.py) with two destinations: separate approvals, moderation, retry and schedule checks without duplicate submissions | Live accounts, delivery and moderation |

See the [test notes](docs/PLAN.md). To [report an issue](https://github.com/HarrytheCake/skills-minecraft/issues), include the agent, install route, game version and loader. Remove personal details from logs first.

### Cost and results with and without the skills

**In our tests so far, Lite doesn't make a strong model cheaper or more often right.** Six small modding tasks, each done once with Lite 0.22.0 and once without, by Claude Code with Opus 5.6 at high effort, in a fresh virtual machine every time (2026-12-24):

| | With Lite | No skills |
|---|---:|---:|
| Tasks solved | 6 of 6 | 6 of 6 |
| Cost at list prices | $4.29 | $3.83 |
| Time | 36 min | 38.5 min |
| Output tokens | 81,526 | 78,373 |
| All tokens, cache included | 2.80 M | 2.17 M |

The tasks: a server crash caused by two bundled library versions, a mod whose mixins don't work, a single-player mod that crashes a dedicated server, a datapack port from 1.20.4 to 1.21.1, broken translations in five languages, and an optional integration. The rules were fixed before the first run and real servers checked the results, except for the translations, which were checked by script and by reading. About 40% of the extra cost was the skill list that every request carries; 0.22.2 shortens it by a third.

The same six tasks again at medium effort, with Lite 0.22.2: both sides solved 6 of 6, $3.74 with Lite and $3.12 without. Medium effort cost less than high on both sides.

One large task, a Create add-on with two new generators, ready for release (high effort, Lite 0.22.2, 2026-12-25):

| | With Lite | No skills |
|---|---:|---:|
| Checks passed | 6 of 7 | 7 of 7 |
| Cost at list prices | $6.01 | $4.46 |
| Time | 27 min | 21 min |

Both add-ons built and generated SU on a real server, and their documents matched the measurements except for one line in Lite's README: its solar generator stops in a thunderstorm instead of running at half power. Loading the skills was about 4% of Lite's cost; the rest of the difference was extra work, mostly tests and documents. Details in the [test notes](docs/PLAN.md#create-add-on-with-and-without-lite-0222-2026-12-25).

An earlier pair (Opus 5.5, one question about what the machine has for modding) went the other way: $0.42 and 48 s with Lite, $0.51 and 75 s without. One run per side can differ by luck. Details of the small tasks in the [test notes](docs/PLAN.md#six-small-tasks-with-and-without-lite-0220-2026-12-24).

## Skills

Each folder is a standalone **Agent Skill**. Describe the task in plain language, or invoke a skill by name if your agent supports it. Keep project-specific remotes and release rules in your project’s agent file.

### dev

| Skill | Use it when |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | Starting work in a Minecraft project the agent doesn't know yet, or a request with no version or loader given |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | Moving between versions or loaders and [checking mixin strings against local Yarn and Mojang mappings](skills/dev/mc-porting/MIXIN-STRINGS.md) |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | Testing gameplay, [running a dev client](skills/dev/mc-dev-client-test/SMOKE.md), capturing a game window and checking fresh client/server evidence for installed jars |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | A crash, a mixin failure, a mod that won't load, or a mod conflict |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | Checking mods, configs and logs in [Prism, MultiMC and official Java launcher instances](skills/dev/mc-instance/LAUNCHERS.md) |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | Shipping, bundling, porting or borrowing from someone else's mod, code, art or text |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | Choosing loader APIs, shared libraries or pack tools and checking their current availability |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | Fixing missing textures, models, sprites, sounds or language files in a pack or mod jar |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | Checking pack formats, folder names, functions, tags, recipes, loot and world generation |
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | Choosing an injection point, checking side-specific configs or reviewing risky injectors |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | Reproducing lag, profiling with spark or JFR, and comparing frame times against baseline noise |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | Checking translation keys, arguments, fallback text and layouts for longer strings or CJK |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | Checking required hosts, missing dependencies and safe optional integrations such as JEI or Jade |
| [`mc-mod-ci`](skills/dev/mc-mod-ci/SKILL.md) | Building and publishing a mod to GitHub, Modrinth or CurseForge with release checks |
| [`mc-quests`](skills/dev/mc-quests/SKILL.md) | Editing FTB Quests with automatic layout, three-way merges and reference checks |

### art

| Skill | Use it when |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | Creating models and pixel textures in vanilla or mod-specific styles. Design original inventory items from permitted peers, draw [slanted tools, narrow blades and bow stages](skills/art/minecraft-style-art/HELD-ITEMS.md), draw [machines, natural ground and building blocks](skills/art/minecraft-style-art/BLOCKS.md) and preview the whole block, build [a machine from two materials and one opening](skills/art/minecraft-style-art/BLOCKS.md#machines-and-devices), build sprites pixel by pixel from palette rows, and check silhouette, palette, lighting, stray pixels and tiling with generated previews. |

The machines at the top of this page are three of the [example machines](skills/art/minecraft-style-art/examples). Agents drew them with this skill's scripts; each is one small JSON file you can edit.

- **Build a machine from one file.** Pick two body materials and draw the opening. [`machine_block.py`](skills/art/minecraft-style-art/scripts/machine_block.py) makes six matching faces and the working state, with [layers and masks](skills/art/minecraft-style-art/BLOCKS.md#layers-and-masks) for finer control.
- **Recolour a finished block.** [`block_styles.py`](skills/art/minecraft-style-art/scripts/block_styles.py) turns stone, dirt, marble and other included open-licensed blocks, or a block from your own game, into a new colour.
- **It isn't tied to one model.** Three models drew the same battery box from the same guide. The author scored Claude Opus 5.6 8 out of 10, DeepSeek Flash 6.5 and Claude Sonnet 5.6 5. That is one run each, scored by one person who knew which model drew which, so take it as a hint. See the [test notes](docs/PLAN.md#blocks-from-scratch-2026-12-26).

### beta

Included in both profiles. These skills are still evolving or apply beyond Minecraft.

| Skill | Use it when |
|---|---|
| [`mc-workflow`](skills/beta/mc-workflow/SKILL.md) | Coordinating release preparation, resuming interrupted work and checking which artifacts need to be rebuilt |
| [`mc-first-mod`](skills/beta/mc-first-mod/SKILL.md) | Turning a vague idea into a first working mod with someone who never made one |
| [`mc-environment`](skills/beta/mc-environment/SKILL.md) | Finding standard and portable instances, checking Java and Gradle pins, and budgeting downloads and disk space |
| [`mc-scaffold`](skills/beta/mc-scaffold/SKILL.md) | Selecting a compatible add-on host and checking packaged dependencies, or starting a standalone Fabric Java mod |
| [`mc-release`](skills/beta/mc-release/SKILL.md) | Preparing a first release and checking a tested single-target Fabric jar, or a Forge or NeoForge add-on with its tested host, against saved GitHub or Modrinth listings and a separate download |
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | Laying out screens, menus and HUDs across GUI scales and languages |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | Checking client-only code, network assumptions and side declarations in jars and packs |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | Choosing JUnit, headless GameTests or client tests for a loader and wiring them into CI |
| [`mc-game-bridge`](skills/beta/mc-game-bridge/SKILL.md) | Trying a feature, clicking through a screen or testing KubeJS scripts in a running dev client, with the optional [cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp) MCP server |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | Generating models, loot tables, recipes, tags and lang from code, and keeping the output in step with it |
| [`mc-readme`](skills/beta/mc-readme/SKILL.md) | Writing READMEs and mod listings, adding GitHub badges, refreshing compatibility tables and checking local links across translations |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | Exporting a packwiz `.mrpack`, comparing it with the live instance so in-game quest and config edits aren't left out, testing credentials and verifying a published pack |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | Inspecting game and loader versions, host metadata and Java APIs, item references in local jars, pack IDs, recipes, quests, textures and multiblocks. [Compare pixel art or study a concept at sprite size](skills/beta/mc-inspect/VISUAL.md). |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | Simulating progression, drop rates, difficulty and economies before a playtest |

### Full only: creator (beta)

| Skill | Use it when |
|---|---|
| [`mc-guide`](creator/skills/beta/mc-guide/SKILL.md) | Writing a player guide with prerequisites, actions and visible results verified against one release |
| [`mc-cinematics`](creator/skills/beta/mc-cinematics/SKILL.md) | Planning camera moves and editing showcase timelines with the optional ImmersiveCinematics Editor MCP server before recording |
| [`mc-recording`](creator/skills/beta/mc-recording/SKILL.md) | Capturing silent ImmersiveCinematics previews, controlling a dedicated Windows OBS scene with game audio or checking experimental camera exports |
| [`mc-video`](creator/skills/beta/mc-video/SKILL.md) | Cutting a gameplay recording and timing SRT captions; local MP4 rendering requires FFmpeg with libx264 and ffprobe |
| [`mc-narration`](creator/skills/beta/mc-narration/SKILL.md) | Switching TTS models and CLI voices by profile, sampling a single line, timing voiceovers and mixing authorized game audio |
| [`mc-thumbnail`](creator/skills/beta/mc-thumbnail/SKILL.md) | Making a cover and phone-size proof from a screenshot or video frame, with local typography and an optional approved background |
| [`mc-video-review`](creator/skills/beta/mc-video-review/SKILL.md) | Checking the final MP4, audio, SRT, edit timing and cover; flagging suspicious intervals for playback and manual privacy review |
| [`mc-social-publish`](creator/skills/beta/mc-social-publish/SKILL.md) | Drafting YouTube and Bilibili videos, approving each upload, or using AiToEarn MCP and Social-Auto-Upload |

### Optional integrations and credits

Full works without connected accounts. None of the following projects is bundled or started on install. Live editor and publishing connections are unverified.

- **Camera direction:** [SanZiNEO/ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) provides the in-game camera and [SanZiNEO/ImmersiveCinematicsEditor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor) provides the timeline and local MCP server. [Connect the editor](creator/skills/beta/mc-cinematics/MCP.md) for keyframes, not video capture. [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) provides rendering and inspection after recording.
- **Recording and narration:** [FFmpeg](https://github.com/FFmpeg/FFmpeg) saves the game preview without a second encode and mixes narration. [Windows System.Speech](https://learn.microsoft.com/dotnet/api/system.speech.synthesis.speechsynthesizer) is optional; use numbered voice clips on any OS. [OBS Studio](https://github.com/obsproject/obs-studio) supplies optional Windows game capture and [obs-websocket](https://github.com/obsproject/obs-websocket) supplies the local recording protocol. [Fixed-rate camera export](creator/skills/beta/mc-recording/NATIVE.md) needs a separate experimental mod build. The Windows OBS route passed a live Window Capture test with game audio. Native camera export has not been verified in game.
- **Voice profiles:** [Switch models or audition a line](creator/skills/beta/mc-narration/VOICES.md) with FFmpeg Flite or a trusted local CLI. [nazdridoy/kokoro-tts](https://github.com/nazdridoy/kokoro-tts) and [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) informed the example arguments; their models are not bundled or tested here.
- **Covers and review:** [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) draws titles, makes proofs and scans the final export. For optional backgrounds, [compare the candidates](docs/THUMBNAILS.md). [OpenMOSS/MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) documents layout controls; [Comfy-Org workflow templates](https://github.com/Comfy-Org/workflow_templates) and [ComfyUI](https://github.com/Comfy-Org/ComfyUI) show local Krea 2 and MOSS workflows versus hosted GPT Image. No generator is installed.
- **Connected publishing:** [yikart/AiToEarn](https://github.com/yikart/AiToEarn) provides the [regional MCP connection](creator/skills/beta/mc-social-publish/aitoearn.md). The local script reserves the job; the authorized agent checks channel capabilities and submits it.
- **Video uploads:** [Draft separate descriptions and approve each destination](creator/skills/beta/mc-social-publish/VIDEO.md). YouTube uses the Data API. The [native Bilibili uploader](creator/skills/beta/mc-social-publish/BILIBILI.md) uses Open Platform OAuth, supports custom covers and checks moderation. The external [biliup](https://github.com/biliup/biliup) CLI supports private uploads. Private visibility was verified on YouTube and via biliup. Public posts and the native Bilibili route are not yet tested live.
- **Local CLI:** [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) provides [the optional uploader](creator/skills/beta/mc-social-publish/SAU.md) for immediate public MP4 posts to Douyin, Xiaohongshu, Kuaishou and YouTube. Verify the account and final result separately. This route excludes Bilibili.

## Contributing

After a manifest change, preview `python scripts/readme_status.py` and add `--write` to refresh only the marked sections in both languages. CI checks for stale status and broken local links.

```sh
python scripts/check_skills.py
python scripts/readme_status.py --check
python -m unittest discover -s tests
```

Read [`AGENTS.md`](AGENTS.md) (how skills here are written) and [`SCOPE.md`](SCOPE.md) (what gets in). Plans: [`docs/PLAN.md`](docs/PLAN.md).

## Licence and credits

[Create](https://github.com/Creators-of-Create/Create) and [Create Fabric](https://github.com/Fabricators-of-Create/Create) supplied loader metadata and API declarations for the [add-on evaluation](docs/ZERO-SHOT.md). Installed releases of [Create Central Kitchen](https://github.com/DragonsPlusMinecraft/CreateCentralKitchen) and [Create: New Age](https://gitlab.com/antarcticgardens/create-new-age) provided real add-on dependency declarations for read-only checks. No mod binaries or source code are bundled.

The starter targets [FabricMC/fabric-loader](https://github.com/FabricMC/fabric-loader) for its entrypoint, [FabricMC/fabric-loom](https://github.com/FabricMC/fabric-loom) for Minecraft builds and [gradle/gradle](https://github.com/gradle/gradle) for the wrapper. Install tools separately; no binaries are bundled.

Status badges use [GitHub Actions](https://docs.github.com/en/actions/how-tos/monitor-workflows/add-a-status-badge) and [badges/shields](https://github.com/badges/shields). `mc-readme` reads release snapshots using the [Modrinth version schema](https://docs.modrinth.com/api/operations/getprojectversions/).

The plugin layout follows [mattpocock/skills](https://github.com/mattpocock/skills). [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) and [mc-dev](https://github.com/sikadi233-hub/mc-dev) inspired the intake questions and version groupings. [biliup/biliup](https://github.com/biliup/biliup) informed the distinction between submission and publication and is an optional external uploader; it is not bundled.

The inventory item study tested [Pixagram’s Smart Downscaler](https://github.com/pixagram-blockchain/smart-downscaler) against ordinary resizing. The skills don't require or bundle it.

The [block art examples](skills/art/minecraft-style-art/examples/CREDITS.md) show textures from [malcolmriley/unused-textures](https://github.com/malcolmriley/unused-textures) (CC BY 4.0) and [TechReborn](https://github.com/TechReborn/TechReborn) (MIT). The [nine blocks to recolour](skills/art/minecraft-style-art/bases/CREDITS.md) come from malcolmriley/unused-textures and [Tinkers' Construct](https://github.com/SlimeKnights/TinkersConstruct) (MIT). The block guide was also written from studying [Mekanism](https://github.com/mekanism/Mekanism) and [Minetest Game](https://github.com/luanti-org/minetest_game), whose art isn't included.

Apache-2.0 ([`LICENSE`](LICENSE)). Credits for outside material are in [`NOTICE`](NOTICE). Minecraft is a trademark of Mojang Synergies AB; this project is not affiliated with Mojang or Microsoft.
