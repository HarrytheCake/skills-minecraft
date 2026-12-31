# Changelog

## Unreleased

- `mc-creator` 0.18.0: `mc-social-publish` writes separate [YouTube and Bilibili drafts](creator/skills/beta/mc-social-publish/VIDEO.md) for one video and uploads each only after its own approval. Private is the default. YouTube uses the Data API; private Bilibili uploads use the separate, optional biliup CLI. Private uploads were verified on both, public ones were not.
- `mc-creator` 0.18.0: [native Bilibili uploads](creator/skills/beta/mc-social-publish/BILIBILI.md) for public videos need only Python: sign-in, category list, cover check, retries per part and moderation status. Tested offline only; no live sign-in or upload yet.
- `mc-modding` 0.24.1: `mc-game-bridge` and `mc-first-mod` set up the bridge with one command. Its first release, [v0.1.0](https://github.com/HarrytheCake/cake-minecraft-mcp/releases/tag/v0.1.0), needs no clone, no JDK 21 and no build.
- `mc-modding` 0.24.0: new beta skill [`mc-first-mod`](skills/beta/mc-first-mod/SKILL.md) for people who never made a mod: up to five plain questions, one list of everything to install, then a first small mod shown in the game. It says itself that it's a beta: nothing after the first questions was tried with a newcomer yet. The README has one prompt to paste that installs the skills and starts it. `mc-scaffold` now waits for a clear feature, version and loader.
- `mc-modding` 0.23.1: `mc-game-bridge` covers `mc_play`, which plays a list of steps at the game's own speed: when to use it and what to check afterwards. Its setup page has the new limits: Minecraft 1.16 to 26.4.1 besides 1.12, and projects with Yarn's names.
- `mc-modding` 0.23.0: new beta skill [`mc-game-bridge`](skills/beta/mc-game-bridge/SKILL.md) for working in a running dev client through [cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp), a separate, optional MCP server. It says when the bridge fits and when a repeatable test does, how to check what you see, and what to do without it. A [KubeJS page](skills/beta/mc-game-bridge/KUBEJS.md) covers editing scripts and testing them without a restart. Installing the skill sets up no server.
- `mc-modding` 0.22.3: `game-balancing` says how thin the evidence is behind three of its rules, and its command-line example runs from the skill folder. `minecraft-style-art` says what a missing WARN doesn't prove. `mc-inspect` is shorter: the outside-agent steps moved to [their own page](skills/beta/mc-inspect/OUTSIDE-AGENT.md), read only when you want a written style description.
- `minecraft-style-art` has a new [block guide](skills/art/minecraft-style-art/BLOCKS.md) for machines, natural ground and building blocks, with [example sheets](skills/art/minecraft-style-art/examples/CREDITS.md) of open-licensed art. `preview_block.py` shows a block from the front and back, unfolded, in a slot and as a wall, and prints how busy each face is.
- `minecraft-style-art` can build a cube machine from one small file: `machine_block.py` draws six matching faces from two materials and a layout, and you draw only the opening and its working state. Several versions fit in one picture. `preview_block.py` now also points out sides as busy as the front, corners that don't meet and spots that will repeat.
- `machine_block.py` can build a face from layers. Each layer can have a mask, opacity, recolour, gradient and shade, and a mask layer applies them to everything under it. `block_styles.py` recolours any block picture: nine included open-licensed blocks, a block from your own game, or a file. It also draws bricks, stone bricks and planks from a seed. All of them work as a layer too. Files with patches work as before. A crusher and a battery box join the example machines, and the block guide says how to place a machine's parts by following the material through it.
- The READMEs open with four example items and three example machines, and show how three models scored on the same block with the same guide.
- `check_texture.py` reports a missing file as an error and still checks the others, and `draw_grid.py` leaves no `__pycache__` in the skill folder.
- The READMEs show a [Create add-on built with and without Lite](docs/PLAN.md#create-add-on-with-and-without-lite-0222-2026-12-25): Lite passed 6 of 7 checks and cost $6.01, the run without skills passed 7 of 7 for $4.46. The six small tasks were also repeated at medium effort.
- `mc-modding` 0.22.2: the skill descriptions, which every request carries, are a third shorter, and `mc-mixin` is a quarter shorter. No trigger case was dropped.
- The READMEs show [six small tasks with and without Lite](docs/PLAN.md#six-small-tasks-with-and-without-lite-0220-2026-12-24): both sides solved all six, and Lite cost 12% more. This replaces the claim that Lite saves tokens, which rested on one short question.
- `mc-modding` 0.22.1: `mixin_check.py`, `side_check.py`, `lang_check.py`, `pack_check.py` and `ci_check.py` have [tests](tests/test_checkers.py), and no longer report success for something they didn't read: a wrong or empty folder, a jar that can't be opened, a mistyped option, or a project below a folder called `build`.
- `mc-modding` 0.22.1: `mixin_check.py` finds imported client targets and `require = 0` in source, and ignores comments. `lang_check.py` finds a lone `%` beside a placeholder, which makes the game show the raw line. `pack_check.py` skips comments and macro IDs in functions. `ci_check.py` reads a quoted `"on":` and files with non-English names.
- The GitHub check also runs on Windows.
- `mc-modding` 0.22.0: `minecraft-style-art` is rewritten from our own measurements of vanilla and our own drawing sessions. It no longer builds on the Blockbench Wiki guide, for which no licence was found ([NOTICE](NOTICE)). New: [held items](skills/art/minecraft-style-art/HELD-ITEMS.md) covers slanted tools, narrow blades and bow stages, including the model files each version needs.
- `mc-modding` 0.22.0: `draw_grid.py` adds a silhouette sheet, a [mirror option](skills/art/minecraft-style-art/DRAW-GRID.md#mirror) with two diagonals, diagonal symmetry and a list of rim pixels that fade into the slot grey.
- `mc-modding` 0.22.0: art rights come first. Every style file says to draw your own pixels and names the mods' art terms; `mc-inspect` checks the art licence before opening sheets, and `agent_job.py brief` refuses images without an `--image-rights` note. `NOTICE` credits four measured sources it had left out.
- `mc-modding` 0.22.0: `mc-pack-ci` adds [`pack_drift.py`](skills/beta/mc-pack-ci/scripts/pack_drift.py), which lists quest, script and config files that differ between an export and the live instance. A real pack build had left out a quest its author wrote in game.
- `mc-modding` 0.22.0: `mc-mod-ci` explains CurseForge uploads through the official API, from a real 14-file release. `mc-crash-diagnosis` covers Forge 1.20.1 event handlers that share a generated name.
- `mc-modding` 0.22.0: `mc-quests` and `mc-mod-ci` leave beta after use in real projects.
- `mc-modding` 0.22.0, `mc-creator` 0.17.1: `check_readme.py` and the three recording scripts now start under `python -I`.

## 0.21.0 (2026-12-19, mc-modding; mc-creator 0.17.0)

- `mc-modding` 0.21.0: `mc-dev-client-test` adds a [foreground runner](skills/dev/mc-dev-client-test/SMOKE.md) that checks both results and actual exit status, an [opt-in Java test template](skills/dev/mc-dev-client-test/TEMPLATE.md) and an [optional Windows game-window capture](skills/dev/mc-dev-client-test/WINSHOT.md). Launch and capture default to preview. Dev results do not verify the installed jar.
- `mc-modding` 0.21.0: `mc-porting` can [check Java mixin strings](skills/dev/mc-porting/MIXIN-STRINGS.md) against local Tiny v2 mappings. It reports candidates or requests manual review without editing the source.
- Offline evaluators can [verify prepared Lite inputs and flag transcript indicators](evals/zero-shot/AUDIT.md) and [compare two reviewed records](evals/zero-shot/COMPARE.md). The audit checks foreign arm paths and nested Read results. It ignores Gradle `plugins {` headers but flags a `plugins` listing followed by JSON on the next line. Neither command starts a trial.

- `mc-modding` 0.21.0: `mc-environment` finds launcher candidates in selected locations and asks for both build pins before `doctor`. `mc-instance` covers Prism, MultiMC and the official Java launcher. `mc-inspect` follows selected local version metadata to the base client jar, and both pack checkers now point to both jar layouts.

- `mc-modding` 0.21.0: `mc-inspect` now checks the contents of the vanilla jar, mod jars, data packs, KubeJS inputs and quest chapters before reusing a report. Marked Prism instances take precedence over stray `mods/` folders. Unlistable inputs and incomplete reports block reuse. Regenerate older reports. Mixed launcher selections and mod replacements masquerading as a vanilla texture baseline are rejected.
- `mc-modding` 0.21.0: the generated `mc-scaffold` starter passed an offline Gradle clean build and jar check using cached dependencies. Wrapper generation and gameplay are still unverified.
- `scripts/check_skills.py --triggers lite` (or `full`) reports the character count of each name and description, not a token estimate. The local-path check now covers Java, Gradle and properties files.

- `mc-modding` 0.21.0: [visual inspection](skills/beta/mc-inspect/VISUAL.md) compares clusters, edges, shading and colours across selected pixel art and shows which features a concept may lose at sprite size. Art and GUI guidance now uses relevant references and checks the redraw at game size.

- `mc-creator` 0.17.0: `mc-social-publish` blocks edited previews from bypassing an unresolved submission to the same account and requires a readable state listing before reservation. It validates saved receipts, distinguishes acceptance and moderation from publication, rechecks scheduled posts by ID and writes UTF-8 previews on Windows. The [offline rehearsal](tests/test_distribution.py) exercises two fictional destinations without uploading.

- `mc-creator` 0.17.0: `mc-recording` adds an optional local OBS controller for a dedicated Windows game source and a client for experimental fixed-rate camera export. Preview sockets handle ping frames. The OBS controller rejects recordings whose decoded frame count disagrees with the file, even when OBS reports zero drops. Two live takes stopped early on encoder startup. The controller now tolerates buffered frames and checks for sustained stalls against a capture deadline. A live recording passed media review but lacked a completion record. The controller now waits for OBS to finish writing the matching file before verification. The live Windows retest with Minecraft Window Capture and application audio passed verification and produced a completion record. Subsequent local-path guards and deadline-aware scene polling have synthetic tests only; slow calls can still delay stopping. The development mod is not bundled.

- Both READMEs now recommend [mattpocock/skills](https://github.com/mattpocock/skills) as an optional companion and explain how to install selected skills.

## 0.20.0 (2026-12-19, mc-modding)

- [PLAN](docs/PLAN.md#rehearsal-a-create-add-on-end-to-end-mc-modding-0190): the Create add-on rehearsal passed the offline Lite release check, with `mc-release`'s checker run in its documented order on the tested jar. The art comparison is paused.
- [PLAN](docs/PLAN.md#fresh-install-check-and-trial-staging-mc-modding-0190-2026-12-15): a fresh install of Lite from GitHub passed the *fresh install and setup* check; the Lite trial is staged with frozen conditions. [ZERO-SHOT.md](docs/ZERO-SHOT.md) now says how to isolate unattended arms (tokens, git credentials, build cache, earlier solutions, transcript check).
- [PLAN](docs/PLAN.md#multiple-launchers-planned-2026-12-15): support for more launchers than Prism is planned (not built yet); [SCOPE](SCOPE.md) names the launchers in scope; the [inspection glossary](docs/glossary/inspection.md) defines *launcher*, *instance* and *game folder*. PLAN gives the fresh-install check's token counts.
- README (English and Simplified Chinese): a *Tokens and time saved* table from one clean pair, the same setup question with Lite and with no skills (Lite: 9% fewer tokens, 41% less output, 19% cheaper, 36% faster). [PLAN](docs/PLAN.md#fresh-install-check-and-trial-staging-mc-modding-0190-2026-12-15) has the pair, why the first no-skills run was spoiled, and what reading the skills cost (about 9% of the Lite run).
- `minecraft-style-art`: [original inventory items](skills/art/minecraft-style-art/ITEM-DIRECTION.md) now start from a brief and permitted examples, with native-grid construction, alignment checks, optional revisions and blind ratings at equal display size separate from PNG checks.
- `minecraft-style-art`: `draw_grid.py` draws sprites from a palette and one text row per pixel row ([format](skills/art/minecraft-style-art/DRAW-GRID.md)). It lists malformed rows by position, writes the PNG with a 64 px slot preview and a zoomed one, and reports the best vertical mirror axis and stray pixels. The stray test is exact when the file names colour ramps. The [inspection glossary](docs/glossary/inspection.md) defines *palette grid*, *colour ramp* and *stray pixel*.
- `minecraft-style-art`: `check_texture.py` lists stray pixels by (x, y): lone pixels whose hue matches no neighbour, and pixels detached from the sprite. The test is calibrated on vanilla 1.21.1: 97.7% of item textures have none, and 97.2% of block textures have at most one. The skill adds *stray pixel* to its mistakes table and checklist. A small set of blind-rated original sprites showed no link between strays and ratings.
- README (English and Simplified Chinese): the Smart Downscaler credit now names the inventory item study; the `minecraft-style-art` row mentions original items and the drawing tool.
- `mc-inspect`: search local jars and zips by item terms and synonyms, trace models to possible flat references and flag uncertain cases without opening images. Check rights and AI-use terms before pixel work.

- Contributor glossaries: `GLOSSARY-MAP.md` points at `docs/glossary/` (library, evaluation, release and evidence, inspection and style), and `AGENTS.md` asks contributors to use and extend them.

- `evals/zero-shot/prepare_lite.py`: stage empty baseline and Lite projects, separate profiles and an evaluator-only prompt and input inventory without launching paid sessions. Document the Create add-on rehearsal separately from benchmark results.

- `mc-release`: the Forge and NeoForge checker reads quoted keys (`"side"="CLIENT"`, `'modId'`) like bare ones. Before, a quoted `side` was skipped and the dependency counted as `BOTH`, so a one-sided host dependency passed the preview. Dotted keys and metadata lines it can't read are now refused for manual review; `side` defaults to `BOTH` only when it is absent.
- `evals/art/score.py reveal` refuses a ranks file that leaves out a task, names an unknown task, or has a ranking that doesn't name each of its task's columns once, and writes nothing.
- `scripts/check_skills.py` refuses a top-level frontmatter key that appears twice.

- `evals/art/`: an A/B/C comparison of the art skills (no skills, art skills, art skills + style files) on the same model and prompts: 9 item, block and GUI tasks, isolated `claude -p` runs, a style distance measured against the mods' real textures, checker counts, blind ranking sheets and a comparison image. Not part of any skill.

## 0.19.0 (2026-12-15, mc-modding)

- `mc-release`: the checker also takes a common-side Forge or NeoForge add-on with `--host <tested host jar>`. It checks that the host's bytes match the test record, that the add-on requires Minecraft, the loader and the host on both sides with ranges that include the tested versions, and that it bundles no nested jars or host classes. The host and loader versions go into the preview digest. Modrinth listings must name the tested loader. Checked on a NeoForge add-on built against Create 6.0.10.
- `mc-dev-client-test`: after a reload, a self-test asserts only once the measured blocks and their block entities are back. A test that read them too early failed with a NullPointerException in the add-on rehearsal.
- [PLAN](docs/PLAN.md#rehearsal-a-create-add-on-end-to-end-mc-modding-0190): results of an end-to-end Create add-on rehearsal (build, missing-host control, client and dedicated server with a reload).

## 0.18.0 (2026-12-14, mc-modding)

- `mc-inspect`: read a host jar's loader, dependency constraints, embedded jars and selected Java declarations without launching the mod. `mc-scaffold` checks proposed add-on targets and built metadata against inspected jar hashes.
- `mc-environment` and `mc-scaffold` share standalone JDK and Gradle cache discovery. The environment doctor also checks project pins, `javap` availability and saved launcher version output.
- `mc-library-choice`, `mc-mod-compat` and `mc-workflow` distinguish required hosts from optional integrations and record host evidence before scaffolding. `mc-dev-client-test` checks fresh per-side self-test results, named assertions and unchanged artifacts.
- `mc-mod-compat` no longer treats Forge or NeoForge dependency IDs as mods provided by the declaring jar. Shared dependencies could hide missing declarations.
- The [zero-shot pilot](docs/ZERO-SHOT.md) now asks for two survival generators for Create. The agent gets the prompt, not the evaluation rubric. No live trial has run.

## 0.17.0 (2026-12-14, mc-modding)

- `mc-scaffold`: compare wrapper pins with independent Gradle checksums and smoke-test a Loader-only starter in a temporary directory. Neither check replaces a clean build or a gameplay test.
- `mc-release` (beta): prepare a first release and compare a tested single-target Fabric jar, notes and destination offline. Reconcile saved GitHub or Modrinth listings and separately downloaded bytes without uploading.
- `mc-workflow`: keep technical reports and manual review decisions together as media evidence.
- Profile exports and size measurements exclude local Gradle caches and generated build directories from the starter templates.

## 0.16.0 (2026-12-14, mc-creator only)

- `mc-thumbnail` (beta): compose a JPEG cover and small proof locally from a screenshot or MP4 frame with a licensed font and optional approved background. No image model required.
- `mc-video-review` (beta): decode the final MP4, check sound, captions, cut timing and optional JPEG cover, and flag black frames, freezes and silence for review. Includes input hashes and an optional contact sheet, not upload approval.

## 0.16.0 (2026-12-14, mc-modding)

- `mc-workflow` (beta): track release preparation, optional Full handoffs, blockers and per-attempt costs. Recheck evidence on resume and invalidate dependent stages without triggering publication.
- `mc-environment` (beta): locate JDK and Gradle candidates without installing anything and estimate cold and incremental download, installed size and temporary disk needs.
- `scripts/export_profile.py --size` measures the selected uncompressed folder payload. Scope and evaluation now account for the entire toolchain, including optional models.

## 0.15.0 (2026-12-14, mc-creator only)

- `mc-narration`: named CLI and Windows voice profiles, one-run model and speaker overrides, single-cut samples, and starter presets for FFmpeg builds with Flite. Existing `--voice` and `--clips` workflows still work.
- Research only: [thumbnail candidates](docs/THUMBNAILS.md) compares MOSS-Image, Krea 2 and hosted GPT Image in ComfyUI. No image service is enabled.

## 0.14.0 (2026-12-14, mc-creator only)

- `mc-recording` (beta): opt-in, silent ImmersiveCinematics WebUI H.264 preview capture to timestamp-checked MP4. Synthetic stream tested; live game unverified. The roadmap records separate mod and editor forks for possible upstream work.
- `mc-narration` (beta): timed WAV and MP4 voiceovers from installed Windows voices or local numbered WAVs, spoken overrides, a pronunciation glossary and optional game audio mixing. `mc-video` now prints non-ASCII subtitles as UTF-8 on Windows.

## 0.15.0 (2026-12-14, mc-modding)

- `mc-scaffold` (beta, Lite and Full): check local JDK and Gradle files, turn an idea into a feature brief and a pinned Fabric Java starter in an empty directory, and compare jar contents and SHA-256 with the project and tested artifact. Gradle build and gameplay remain unverified. `mc-intake` now targets existing projects.
- Scope and roadmap define token and time goals and separate stage checks from fresh-install acceptance trials.

## 0.14.0 (2026-12-14, mc-modding)

- `mc-readme` (beta, Lite and Full): write or audit project READMEs and mod listings, collect listed Modrinth versions from a snapshot, check local links, and refresh marked status sections without replacing handwritten text.
- English and Chinese READMEs now show main-branch CI, manifest-derived profile counts and versions, agent verification and optional integration requirements. `python scripts/readme_status.py --check` detects drift offline.

## 0.13.0 (2026-12-14, mc-creator only)

- Full adds `mc-cinematics` (beta): opt-in ImmersiveCinematics Editor MCP setup, local bridge diagnostic, shot planning and revision-aware timeline edits. Recording is separate.
- `mc-social-publish` now supports approved single-video handoffs to AiToEarn MCP and immediate public submissions through an installed Social-Auto-Upload CLI. Each destination has its own digest and pending marker. Live services are unverified; no integrations start automatically. Lite stays at 0.12.0.

## 0.12.0 (2026-12-14)

- Lite keeps the existing `mc-modding` plugin. Full adds `mc-creator` with beta player guides, local video cuts and captions, and offline social post previews with approval and receipt handling for a separately supplied platform adapter. No account or MCP server is enabled on install.
- `scripts/export_profile.py` exports one profile for folder-based agents. The checker validates both plugin trees, their manifests and the combined skill list.

## 0.11.0 (2026-12-12)

- `minecraft-style-art`: style files in `styles/` for GregTech (CEu), Mekanism, AE2, Create, generic tech (Thermal, Immersive Engineering, Industrial Foregoing, Powah, PneumaticCraft, Ender IO) and generic magic (Botania, Ars Nouveau, Blood Magic, Nature's Aura, Eidolon, Forbidden Arcanus, Iron's Spells). Each lists the vanilla rules it overrides: palette, outline and shading, shapes, overlays and states, icon layout, multiblock look and layout, don'ts, and what isn't measured yet. Measured on the mods' 1.20.1 jars (about 13,000 textures, vanilla as the baseline) and 270 multiblock definitions, described by an outside agent and reviewed against the numbers and contact sheets (claims resting on a handful of textures dropped; tier colours read from the jar). The description now also triggers on mod styles.
- `check_texture.py` and `mc-inspect`'s `png.py` read interlaced PNGs (Adam7; same pixels as PIL on 76 Mekanism files). Interlacing is no longer reported as an error: mods ship such files and the game reads them.
- `mc-inspect`: `--jars-only` (the mods' own textures, without the pack's `kubejs/assets`; `minecraft` is then pure vanilla), the vanilla jar as a source (`--mod minecraft` for the baseline), and the number of textures behind each outline and frame share. `agent_job.py run` tells the agent not to run commands and names any action plan mode refused.
- `mc-gui-design` points at the style files for screens of mods with their own look.

## 0.10.0 (2026-12-12)

- `mc-inspect` (beta) gets its style parts:
  - `inspect_textures.py`: a mod's textures measured per folder (palette, hue mix, value range, colour count, dark outlines, framed panels, light direction, noise, shading ramp, sizes, animation, words shared by file names) with contact sheets on a checkerboard; `list` shows namespaces. GregTech CEu (3,452 textures) and AE2 measured in about 30 s.
  - `inspect_multiblock.py`: multiblocks defined in files (structure templates such as Immersive Engineering's, inline Patchouli pages, KubeJS GregTech-style `.aisle()` patterns and `'row|row'` arrays) measured: size, fill, hollowness, roles (casing, casing+port, glass, frame, coil, port, controller, Patchouli centre), controller and port placement, symmetry; drawn layer by layer. Code-defined ones (`multiblock_id`, GregTech CEu's own, Mekanism) listed as not readable. Read 108 structures in one pack and 161 in another.
  - `agent_job.py`: brief for an outside agent with scrubbing (own paths made relative; refuses absolute paths, e-mails, UUIDs, the account name and files like `options.txt`), a read-only run through the Antigravity CLI (`agy -p … --mode plan --output-format json`, no model hard-coded), the manual route for any other agent, and `check` (all sections, every rule sourced). First real run: a GregTech style description that passed `check` and cited sheet cells.
  - `png.py` (the reader from `check_texture.py`, taking bytes) and `nbt.py` (binary NBT, structure templates).
- `tests/test_inspect_style.py`: made-up textures, templates, Patchouli pages and scripts.

## 0.9.0 (2026-12-12)

- `mc-inspect` (beta): read-only pack report: mods (nested jars too), item and fluid IDs with names, tags, recipes, existing FTB Quests. Sources: the vanilla client jar, mod jars, KubeJS data folders and startup-script registries, datapack folders, and the `/kubejs export` output (runtime items and recipes; layout read loosely, unchecked). `query` (what makes or uses an item, tag contents, search) and `check` (FRESH/STALE against the mod list). Run on four real packs (166–238 mods, 15–20k recipes, 14–21 s); it found quests naming items of uninstalled mods and dependencies on quests that don't exist.
- `mc-quests` (beta): FTB Quests 2001 (1.20.1) and 2101 (1.21.1) books through a JSON working copy: three-way merge per field (import snapshot, spec, files now) that refuses conflicts and leaves hand and in-game edits alone, local IDs for new objects, automatic layout from the chapter's own spacing and direction or from `layout-study` of other books (8,487 quests measured), plan before `--apply`, backups, verification after writing. `check`: duplicate IDs, dangling dependencies, cycles, overlaps, unknown items against the `mc-inspect` report.
- `snbt.py` (shared by both): FTB's SNBT read and written byte-identically; 431 of 433 real quest files round-trip unchanged (the other two have `//` comments, reported).
- Antigravity CLI: `.antigravity-plugin/plugin.json` (passes `agy plugin validate`), install route in the README; `check_skills.py` keeps it in step with the Claude manifest.
- `tests/`: unit tests on made-up packs and quest books, run in CI.

## 0.8.0 (2026-12-11)

- `mc-mixin` (dev): API first, injector order (accessors, `@Inject`, MixinExtras, then `@Redirect`/`@Overwrite` only with a reason), precise targets, loud failures, mixing into other mods, side-correct configs; points at the Mixin, MixinExtras, Fabric and NeoForge/Forge docs. `scripts/mixin_check.py` reads mixin configs and the annotations in class files or sources (nested jars, lenient configs). Zero errors on 265 published jars; flags their `@Overwrite`/`@Redirect` and client mixins in common lists.
- `mc-performance` (dev): scene, baseline ×3, spark/JFR/vanilla profiling (`--save-to-file` keeps profiles private), fixes, comparison against noise, pack candidate method. `REFERENCE.md` with the usual render, tick, waiting and memory causes. `scripts/frametimes.py`: PresentMon CSV, JSON or plain lists; avg, 1% low, P99, worst, frames over 50/100 ms; verdict against the baseline's spread.
- `mc-translation` (dev): keys through `Component.translatable`, vanilla key patterns (incl. the 1.21.9 key-category change, Mod Menu and NeoForge mod-list keys), arguments (only `%s`, `%n$s`, `%%`; checked in 26.1.2 code), layouts, server-only text, translators. `scripts/lang_check.py`: invalid files, capitals, duplicates, unsupported conversions, argument differences, stale keys, keys used in code but missing, coverage.
- `mc-mod-compat` (dev): declare, compile-only, isolate behind is-loaded checks, plugin entrypoints (verified in published jars), surviving updates. `scripts/compat_check.py`: other mods' classes used but undeclared, optional mods named in always-loaded classes.
- `mc-gametest` and `mc-datagen` (beta): which API each loader and version uses (read from the published jars), setup through the official docs, writing, running in CI, keeping generated files in step.

## 0.7.0 (2026-12-11)

- `mc-sides` (beta): name a mod's side, declare it (Fabric `environment`, NeoForge `dist`/`displayTest`/dependency `side`, Modrinth fields), keep client code off servers, networking with one side missing, a real server boot, pack side flags. `REFERENCE.md` with loader messages and metadata values read from the loader jars and real mods.
- `scripts/side_check.py` (standard library): reads each jar's side (Fabric/Quilt environment; NeoForge/Forge displayTest and an unguarded-client-code hint), compares packwiz `side` or `.mrpack` `env` with the jars and, with `--online`, with Modrinth's `client_side`/`server_side`; `--sides client` for packs that never install server-side.
- `mc-dev-client-test`: a dedicated-server smoke run for mods that load on servers.
- `mc-crash-diagnosis`: the server-only crash lines (`invalid dist`, `Cannot load class … in environment type`, client `NoClassDefFoundError`) and the harmless Fabric `environment disabled` line.
- `mc-pack-ci`: a server-pack route (side flags, server install, boot, join).

## 0.6.0 (2026-12-11)

- `mc-mod-ci` (beta): release model, reproducible build, workflow, tokens as secrets, check, first release with the user's go; `templates/build-release.yml` (build every push, GitHub release once per version, optional Modrinth/CurseForge via mc-publish).
- `mc-pack-ci` (beta): packwiz update channel, byte-exact pack, `.mrpack` export, release, Modrinth upload, install test and post-release check; `templates/pack-release.yml`; `scripts/modrinth_upload.py` (once per version, dry run that tests the token without creating anything).
- `scripts/ci_check.py` (shared by both): tracked jars, committed tokens, inline tokens, echoed secrets, pull_request_target, unpinned actions, missing permissions, unguarded publish steps, unquoted `: ` in workflow YAML, packwiz index/hash freshness, .mrpack download hosts, `.gitattributes`. 0 errors on a real modpack repo and its mod workflows; catches every planted fault.
- Both skills ask the user before anything that publishes for real.

## 0.5.0 (2026-12-11)

- `mc-resource-pack` and `mc-datapack` (dev): steps from target version to in-game check, a layout and version-boundary file each with every boundary read from the vanilla jars 1.19.3-26.1.2, and `scripts/pack_check.py` (one script, a copy in each skill): pack.mcmeta formats against the target jar's `version.json`, JSON (strict, then lenient like the game), lowercase names, model/texture/blockstate/item-definition/sound references (atlas-generated textures included), nine-slice borders, untranslated lang keys, the 1.21 plural→singular folder rename, recipe `item`/`id`, function syntax and calls, function tags. Zero errors on the vanilla jars 1.20.1-26.1.2 checked against themselves.
- `mc-gui-design` (beta): screens, menus and HUDs: purpose list, screen kind, scaled-grid layout, style states, building with nine-slice sprites, checks across GUI scales, languages and HUD clutter; `REFERENCE.md` with vanilla measurements read from the jars and 26.1.2 bytecode.
- `minecraft-style-art`: `scripts/check_texture.py` (standard library PNG reader): size and animation strips, semi-transparency, palette size, near-duplicate colours, noise, light direction, palette listing, x8 and 3x3 tiling previews. Warning thresholds set so 95% of vanilla 1.21.1 textures of each kind pass.
- `check_skills.py`: scripts with the same name in several skills must be identical copies.
- The beta bucket also holds Minecraft skills drafted before real use.

## 0.4.1 (2026-12-11)

- Simplified Chinese README (`README.zh-CN.md`), linked from the English one; `check_skills.py` checks that every README translation lists every skill.

## 0.4.0 (2026-12-11)

- `mc-library-choice` (dev): pick libraries by scope tier (loader API only → one library per need → systems → addon to a big mod → pack tools), answered as one recommendation from the request plus a table of options with their costs.
- Its `CATALOGUE.md` lists about 70 libraries by need (built-in APIs, transfer incl. NeoForge's 1.21.9 transfer rework, multiloader, config, UI, rendering, entities, worldgen, slots, guides, machines and multiblocks, Create/AE2/GTM/Mekanism addons, KubeJS/ProbeJS/CraftTweaker/packwiz) with targets for Forge 1.20.1, NeoForge 1.21.1, Fabric 1.20.1/1.21.1 and 26.x, licences, name traps and a source on every fact (checked 2026-12-11).
- `scripts/lib_facts.py` (standard library): live Modrinth facts per loader and version with dependencies, an all-targets matrix, Maven metadata and GitHub licence checks.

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
