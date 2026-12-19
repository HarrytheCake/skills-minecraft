# Minecraft Modding Skills

<!-- AUTO:badges:start -->

[![Checks on main](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml/badge.svg?branch=main&event=push)](https://github.com/HarrytheCake/skills-minecraft/actions/workflows/check.yml)
[![Lite: 28 skills](https://img.shields.io/badge/Lite-28%20skills-216e4e)](#lite)
[![Full: 36 skills](https://img.shields.io/badge/Full-36%20skills-5145a5)](#full)
[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-40536b)](LICENSE)

<!-- AUTO:badges:end -->

**English** · [简体中文](README.zh-CN.md) · [Install](#install) · [Skills](#skills) · [Verification](#verification) · [Changelog](CHANGELOG.md)

Give your coding agent a way to check a Minecraft project before it changes it. Port a Fabric mod, trace a NeoForge crash, check a Forge release, or turn a working build into a player guide and a short showcase.

## Choose a profile

<!-- AUTO:profiles:start -->

| Profile | Plugins in this checkout | Skills | Of which beta |
|---|---|---:|---:|
| **Lite** | [`mc-modding` 0.20.0](.claude-plugin/plugin.json) | 28 | 14 |
| **Full** | [`mc-modding` 0.20.0](.claude-plugin/plugin.json) + [`mc-creator` 0.16.0](creator/.claude-plugin/plugin.json) | 36 | 22 |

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

## Verification

| Area | Checked | Not verified here |
|---|---|---|
| Claude Code | Local marketplace install, automatic triggers and reverting to Lite | Plugin installs in other clients |
| Folder exports | Exact Lite and Full contents, standalone scripts | Automatic selection in every downstream agent |
| Fabric release | Loader-only starter compile, wrapper pin fixtures, saved GitHub and Modrinth listings | Clean Gradle build, gameplay and live publication |
| Add-on release | NeoForge add-on metadata checked against a real Create 6.0.10 jar; Forge and NeoForge fixtures | Live publication |
| Video | Synthetic capture, editing, caption timing and black, frozen or silent footage detection | Live game capture, editor preview and manual content review |
| Covers | English and Chinese titles on synthetic frames, full JPEG and small proof | Image generation services and models |
| Narration | Local Windows speech (en-US, zh-TW), WAV timing and audio mixing | Pronunciation review, zh-CN synthesis |
| Social posts | Offline previews, simulated submissions, timeout and duplicate handling | Live accounts, delivery and moderation |

See the [test notes](docs/PLAN.md). To [report an issue](https://github.com/HarrytheCake/skills-minecraft/issues), include the agent, install route, game version and loader. Remove personal details from logs first.

### Tokens and time saved

One measured pair so far. Two fresh Claude Code sessions (Opus 5.5) got the same question, what the machine has for Minecraft modding, what is missing and what the user must decide; one project had Lite installed, the other no skills. Neither session could see the other's files.

| | With Lite | No skills | Lite saves |
|---|---:|---:|---:|
| Tokens (input + output) | 416,043 | 459,228 | 9% |
| Output tokens | 5,077 | 8,572 | 41% |
| Cost at list prices | $0.42 | $0.51 | 19% |
| Time | 48 s | 75 s | 36% |
| Turns | 23 | 51 | 55% |
| Tool calls | 21 | 50 | 58% |

Both answers were about as good. Reading the skills cost about 9% of the Lite run (the skill list, about 110 tokens per skill on every call, plus the one skill it used); the search that the skill saved was worth more. This is one short setup question, not a build: a longer trial is staged. Details in the [test notes](docs/PLAN.md#fresh-install-check-and-trial-staging-mc-modding-0190-2026-12-15).

## Skills

Each folder is a standalone **Agent Skill**. Describe the task in plain language, or invoke a skill by name if your agent supports it. Keep project-specific remotes and release rules in your project’s agent file.

### dev

| Skill | Use it when |
|---|---|
| [`mc-intake`](skills/dev/mc-intake/SKILL.md) | Starting work in a Minecraft project the agent doesn't know yet, or a request with no version or loader given |
| [`mc-porting`](skills/dev/mc-porting/SKILL.md) | Moving a mod to another Minecraft version or loader, or code that breaks across versions |
| [`mc-dev-client-test`](skills/dev/mc-dev-client-test/SKILL.md) | Verifying in-game behavior and fresh client/server self-test results against the installed artifacts |
| [`mc-crash-diagnosis`](skills/dev/mc-crash-diagnosis/SKILL.md) | A crash, a mixin failure, a mod that won't load, or a mod conflict |
| [`mc-instance`](skills/dev/mc-instance/SKILL.md) | Reading or changing a Prism Launcher instance: mods, configs, logs |
| [`mc-licence-check`](skills/dev/mc-licence-check/SKILL.md) | Shipping, bundling, porting or borrowing from someone else's mod, code, art or text |
| [`mc-library-choice`](skills/dev/mc-library-choice/SKILL.md) | Choosing loader APIs, shared libraries or pack tools and checking their current availability |
| [`mc-resource-pack`](skills/dev/mc-resource-pack/SKILL.md) | Fixing missing textures, models, sprites, sounds or language files in a pack or mod jar |
| [`mc-datapack`](skills/dev/mc-datapack/SKILL.md) | Checking pack formats, folder names, functions, tags, recipes, loot and world generation |
| [`mc-mixin`](skills/dev/mc-mixin/SKILL.md) | Choosing an injection point, checking side-specific configs or reviewing risky injectors |
| [`mc-performance`](skills/dev/mc-performance/SKILL.md) | Reproducing lag, profiling with spark or JFR, and comparing frame times against baseline noise |
| [`mc-translation`](skills/dev/mc-translation/SKILL.md) | Checking translation keys, arguments, fallback text and layouts for longer strings or CJK |
| [`mc-mod-compat`](skills/dev/mc-mod-compat/SKILL.md) | Checking required hosts, missing dependencies and safe optional integrations such as JEI or Jade |

### art

| Skill | Use it when |
|---|---|
| [`minecraft-style-art`](skills/art/minecraft-style-art/SKILL.md) | Creating models and pixel textures in vanilla or mod-specific styles. Design original inventory items from permitted peers, draw sprites pixel by pixel from palette rows, and check palette, lighting, stray pixels and tiling with generated previews. |

### beta

Included in both profiles. These skills are still evolving or apply beyond Minecraft.

| Skill | Use it when |
|---|---|
| [`mc-workflow`](skills/beta/mc-workflow/SKILL.md) | Coordinating release preparation, resuming interrupted work and checking which artifacts need to be rebuilt |
| [`mc-environment`](skills/beta/mc-environment/SKILL.md) | Checking project pins, installed JDKs, Gradle and launcher reports, and budgeting downloads and disk space |
| [`mc-scaffold`](skills/beta/mc-scaffold/SKILL.md) | Selecting a compatible add-on host and checking packaged dependencies, or starting a standalone Fabric Java mod |
| [`mc-release`](skills/beta/mc-release/SKILL.md) | Preparing a first release and checking a tested single-target Fabric jar, or a Forge or NeoForge add-on with its tested host, against saved GitHub or Modrinth listings and a separate download |
| [`mc-gui-design`](skills/beta/mc-gui-design/SKILL.md) | Laying out screens, menus and HUDs across GUI scales and languages |
| [`mc-sides`](skills/beta/mc-sides/SKILL.md) | Checking client-only code, network assumptions and side declarations in jars and packs |
| [`mc-gametest`](skills/beta/mc-gametest/SKILL.md) | Choosing JUnit, headless GameTests or client tests for a loader and wiring them into CI |
| [`mc-datagen`](skills/beta/mc-datagen/SKILL.md) | Generating models, loot tables, recipes, tags and lang from code, and keeping the output in step with it |
| [`mc-readme`](skills/beta/mc-readme/SKILL.md) | Writing READMEs and mod listings, adding GitHub badges, refreshing compatibility tables and checking local links across translations |
| [`mc-mod-ci`](skills/beta/mc-mod-ci/SKILL.md) | Building and publishing a mod to GitHub, Modrinth or CurseForge with release checks |
| [`mc-pack-ci`](skills/beta/mc-pack-ci/SKILL.md) | Exporting a packwiz `.mrpack`, testing credentials and verifying a published pack |
| [`mc-inspect`](skills/beta/mc-inspect/SKILL.md) | Inspecting host mod metadata and Java API signatures, item references in local jars, pack IDs, recipes, quests, textures and multiblocks |
| [`mc-quests`](skills/beta/mc-quests/SKILL.md) | Editing FTB Quests with automatic layout, three-way merges and reference checks |
| [`game-balancing`](skills/beta/game-balancing/SKILL.md) | Simulating progression, drop rates, difficulty and economies before a playtest |

### Full only: creator (beta)

| Skill | Use it when |
|---|---|
| [`mc-guide`](creator/skills/beta/mc-guide/SKILL.md) | Writing a player guide with prerequisites, actions and visible results verified against one release |
| [`mc-cinematics`](creator/skills/beta/mc-cinematics/SKILL.md) | Planning camera moves and editing showcase timelines with the optional ImmersiveCinematics Editor MCP server before recording |
| [`mc-recording`](creator/skills/beta/mc-recording/SKILL.md) | Capturing a silent ImmersiveCinematics H.264 game preview to MP4 or planning a game-window recording with audio |
| [`mc-video`](creator/skills/beta/mc-video/SKILL.md) | Cutting a gameplay recording and timing SRT captions; local MP4 rendering requires FFmpeg with libx264 and ffprobe |
| [`mc-narration`](creator/skills/beta/mc-narration/SKILL.md) | Switching TTS models and CLI voices by profile, sampling a single line, timing voiceovers and mixing authorized game audio |
| [`mc-thumbnail`](creator/skills/beta/mc-thumbnail/SKILL.md) | Making a cover and phone-size proof from a screenshot or video frame, with local typography and an optional approved background |
| [`mc-video-review`](creator/skills/beta/mc-video-review/SKILL.md) | Checking the final MP4, audio, SRT, edit timing and cover; flagging suspicious intervals for playback and manual privacy review |
| [`mc-social-publish`](creator/skills/beta/mc-social-publish/SKILL.md) | Reviewing one post per destination offline, then handing approved videos to AiToEarn MCP or submitting through Social-Auto-Upload |

### Optional integrations and credits

Full works without connected accounts. None of the following projects is bundled or started on install. Live editor and publishing connections are unverified.

- **Camera direction:** [SanZiNEO/ImmersiveCinematics](https://github.com/SanZiNEO/ImmersiveCinematics) provides the in-game camera and [SanZiNEO/ImmersiveCinematicsEditor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor) provides the timeline and local MCP server. [Connect the editor](creator/skills/beta/mc-cinematics/MCP.md) for keyframes, not video capture. [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) provides rendering and inspection after recording.
- **Recording and narration:** [FFmpeg](https://github.com/FFmpeg/FFmpeg) saves the game preview without a second encode and mixes narration. [Windows System.Speech](https://learn.microsoft.com/dotnet/api/system.speech.synthesis.speechsynthesizer) is optional; use numbered voice clips on any OS. [Native export and editor controls](docs/PLAN.md#gameplay-recording-immersivecinematics-fork-full-proposed) are proposals. Neither development fork is required.
- **Voice profiles:** [Switch models or audition a line](creator/skills/beta/mc-narration/VOICES.md) with FFmpeg Flite or a trusted local CLI. [nazdridoy/kokoro-tts](https://github.com/nazdridoy/kokoro-tts) and [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) informed the example arguments; their models are not bundled or tested here.
- **Covers and review:** [FFmpeg/FFmpeg](https://github.com/FFmpeg/FFmpeg) draws titles, makes proofs and scans the final export. For optional backgrounds, [compare the candidates](docs/THUMBNAILS.md). [OpenMOSS/MOSS-Image](https://github.com/OpenMOSS/MOSS-Image) documents layout controls; [Comfy-Org workflow templates](https://github.com/Comfy-Org/workflow_templates) and [ComfyUI](https://github.com/Comfy-Org/ComfyUI) show local Krea 2 and MOSS workflows versus hosted GPT Image. No generator is installed.
- **Connected publishing:** [yikart/AiToEarn](https://github.com/yikart/AiToEarn) provides the [regional MCP connection](creator/skills/beta/mc-social-publish/aitoearn.md). The local script reserves the job; the authorized agent checks channel capabilities and submits it.
- **Local CLI:** [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) provides [the optional uploader](creator/skills/beta/mc-social-publish/SAU.md) for immediate public MP4 posts to Douyin, Xiaohongshu, Kuaishou and YouTube. Verify the account and final result separately. No Bilibili uploader is included.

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

The plugin layout follows [mattpocock/skills](https://github.com/mattpocock/skills). [sikadi233-hub/minecraft-dev](https://github.com/sikadi233-hub/minecraft-dev) and [mc-dev](https://github.com/sikadi233-hub/mc-dev) inspired the intake questions and version groupings. [biliup/biliup](https://github.com/biliup/biliup) informed the distinction between submission and publication; it is not a bundled provider.

The inventory item study tested [Pixagram’s Smart Downscaler](https://github.com/pixagram-blockchain/smart-downscaler) against ordinary resizing. The skills don't require or bundle it.

Apache-2.0 ([`LICENSE`](LICENSE)). Credits for outside material, including the Blockbench Wiki "Minecraft Style Guide" behind the art skill, are in [`NOTICE`](NOTICE). Minecraft is a trademark of Mojang Synergies AB; this project is not affiliated with Mojang or Microsoft.
