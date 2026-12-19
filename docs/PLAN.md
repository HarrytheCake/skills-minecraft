# Plan

Goal: one place for the Minecraft modding know-how that the author's projects share (Monumenta Cakedition and the Cake series first, other Fabric / NeoForge / Forge projects later), loaded by Claude Code as a plugin instead of being re-explained in each project.

## Decisions (2026-12-11)

- Repo: `HarrytheCake/skills-minecraft`, public. Licence Apache-2.0.
- Outside material is credited in `NOTICE` (the art skill's style guide included); no further permission check needed for the art skill.
- Installed in Monumenta Cakedition only for now; other projects later.
- Cakedition's own `dev-client-selftest` skill keeps only its project-specific parts and points at `mc-dev-client-test`.

## Phase 1: draft → in use (now)

1. ✅ Repo skeleton in the mattpocock/skills layout: marketplace + plugin manifests, README, AGENTS.md, SCOPE.md, LICENSE, NOTICE, CHANGELOG.
2. ✅ Draft skills: `mc-intake`, `mc-porting` (+ `BOUNDARIES.md`), `mc-dev-client-test`, `mc-crash-diagnosis`, `mc-instance`, `mc-licence-check`; `minecraft-style-art` moved in.
3. ✅ Author's answers to the draft questions (above).
4. ✅ Installed in Cakedition (`--scope local`). The author's standalone `minecraft-style-art` plugin is disabled there (`claude plugin disable minecraft-style-art@synced --scope local`) and stays on in their other projects until they install this plugin there.
5. ⬜ Try each skill on real Cakedition tasks (AGENTS.md "Checking a change"); fix what misfires. Mark the *(unchecked)* lines of `BOUNDARIES.md` as they get confirmed.
6. ⬜ Other projects (a NeoForge 1.21.1 project, a Forge 1.20.1 project) when the author says.

## Every agent (0.2.0, 2026-12-11; author: "not limited to Claude: GPT, DSH and general agents")

- One source, the Agent Skills format; no per-agent copies. `.claude-plugin/` serves Claude Code, Codex and Copilot; Gemini CLI installs by folder path; dsh and the rest through `npx skills` into `.agents/skills/` / `~/.agents/skills/` (dsh's project and user roots).
- Tested here: Claude Code (plugin install), `npx skills` (discovery + install into `.agents/skills/`). Not tested (not installed on the author's PC): Codex, Copilot, Gemini CLI and dsh themselves; their routes follow their documentation and the mattpocock/skills README.
- Later, if needed: a dsh npm plugin (`package.json` with `dsh.plugin` + a skills provider, like sikadi233-hub/minecraft-dev) so dsh users get updates through `dsh plugin`; only if `npx skills` proves awkward for them.

## Beta bucket (0.3.0, 2026-12-11)

- `game-balancing` added as beta (author: not designed for Minecraft). Graduates to a topic bucket once it has Minecraft-specific guidance used in a real mod (e.g. drop rates, mob stats, server economies like Monumenta's).

## Library choice (0.4.0, 2026-12-11)

- `mc-library-choice` in `dev` (author's format choices: tiers in SKILL.md, catalogue by need, cached facts with a checked date + a live-check script, recommendation from the user's request plus an options list, pack tools included, focus Forge 1.20.1 / NeoForge 1.21.1 / Fabric 1.20.x–1.21.x / 26.x, Create and AE2 addon APIs).
- Research pass done: Modrinth library rankings per loader/version, CurseForge "API and Library" by popularity (its web filters were ignored when fetched, so per-version CurseForge lists are still open), GitHub/Maven code-only libraries, loader docs and community lists, cross-check of every row. The "Not checked yet" list in the catalogue is the backlog; add a row when a real request needs one.
- Later: a CurseForge check in `lib_facts.py` once a CurseForge API key is available (needs the user's key; never stored in the repo).

## Packs, GUI and texture checks (0.5.0, 2026-12-11)

- Author: `mc-gui-design` as beta; a texture checker; resource-pack and datapack skills. Checked against existing public skills first (Jahrome907/minecraft-agent-skills covers resource packs broadly; ours adds the version boundaries read from real jars and a checker); README could point there too.
- Facts come from the vanilla jars on this PC, not memory: Prism `libraries/com/mojang/minecraft/<v>/`, and 26.1.2's unobfuscated bytecode for code constants. Re-read them when a new version is added.
- Next: try each on a real task (a Cake mod's screen for `mc-gui-design`; a pack port for the pack skills), then drop beta.

## Mod and pack CI (0.6.0, 2026-12-11)

- Author: both as beta. Drafted from Cakedition's real release tooling, made project-neutral. Untested routes are named in each skill's Beta note (mods to Modrinth/CurseForge via mc-publish; `packwiz modrinth export`).
- Both stop and ask before anything that publishes for real; dry runs and checks run freely.
- Graduate after a second project uses them (e.g. a Cake mod's first Modrinth release, or another pack).

## Client and server sides (0.7.0, 2026-12-11)

- Author asked whether the skills cover client/server differences; they only did in passing. `mc-sides` added as beta, plus small server steps in mc-dev-client-test, mc-crash-diagnosis and mc-pack-ci.
- Drafted from client-only mods and a client-only pack; server-side mod work and the server-pack route are unchecked here.
- Graduate after a mod that runs on a dedicated server (or a pack with a server install) has used it.

## Mixins, performance, translation, compat; game tests and datagen (0.8.0, 2026-12-11)

- Author picked all six; asked that mixin guidance lean on the official Fabric/NeoForge/Forge/Mixin docs. Each skill now links the docs for API facts and keeps only choices, habits and checks.
- Four as dev (drafted from the author's mods' real mixins, benchmarks, lang files and integrations); `mc-gametest` and `mc-datagen` as beta (no real project uses them yet).
- Followed by a whole-repo review for project-specific wording and private data.

## Inspector, quests and style files (0.9.0–0.10.0, 2026-12-12)

- Author: questing, the inspector and mod-specific art styles, all as beta; each graduates after a real session in a GregTech or Mekanism pack has used it.
- Build order: (1) ✅ `mc-inspect` pack part + `mc-quests` (0.9.0) → (2) ✅ `mc-inspect` texture and multiblock parts + outside-agent jobs (0.10.0) → (3) ✅ style files (0.11.0) `minecraft-style-art/styles/<style>.md` (GregTech, Mekanism, AE2, Create, generic tech, magic first; realistic, modern, Thaumcraft on request), each overriding the vanilla rules: palette, outline and shading, shape language, overlays, icon layout, multiblock look and layout, don'ts → (4) ✅ `mc-gui-design` points at the style files. Next: try the style files on a real art task; realistic, modern and Thaumcraft looks when one is asked for. Writing multiblock structure definitions is a separate later skill (code or KubeJS, not art).
- Scripts measure, an outside agent describes (Antigravity CLI, read-only, scrubbed brief, no model in the skill), the main agent reviews. No copied textures; sources credited in `NOTICE`.
- Quest books mix hand, in-game and script edits: `mc-quests` never overwrites them (three-way merge, plan before `--apply`, backups, refuse on conflict). Keep that guarantee in any change.
- Packs used for testing are other people's work: findings in them stay out of reports and fixtures; only numbers are measured from them.

## Companion skills in the README (decided 2026-12-15)

- Author: the README recommends [mattpocock/skills](https://github.com/mattpocock/skills) alongside this collection, for the general engineering work around a mod (test-first development, diagnosing bugs, domain modelling, writing for agents, PR bodies). This collection stays Minecraft-specific and doesn't copy those skills. The README so far only credits that repository's layout.
- ⬜ Write it in both READMEs: which of its skills to name, where (the install section or a short "Works well with" section), and its install command; check its current skill names and licence when writing.

## Multiple launchers (planned 2026-12-15)

- **Observed failure:** the fresh-install session didn't find a portable Prism Launcher on another drive; it searched only the standard install locations.
- **Prism assumptions today:**
  - `mc-instance` describes only Prism.
  - `mc-inspect` reads Prism/MultiMC instances or a plain game folder, and finds the vanilla client jar only in Prism's `libraries/` layout.
  - The resource-pack and datapack checkers point at Prism for that jar.
  - `mc-environment` doesn't look for launchers at all.
- **Plan** (each launcher's layout is read from a real install before it's written down, else marked *(unchecked)*; checkable here: Prism, installed and portable, and the official launcher):
  - ⬜ A *find the instances* step: ask the user where their launchers and instances live, or search the known locations, portable folders on other drives included. Report what was searched and what wasn't.
  - ⬜ `mc-instance` becomes launcher-neutral. Its game-folder rules stay; a `LAUNCHERS.md` reference gives, per launcher, where instances live, which file holds the game version, loader and Java, mod metadata, and logs. First the MultiMC family (Prism, MultiMC) and the official launcher (`launcher_profiles.json`, per-profile game folder, `versions/`). The CurseForge app, Modrinth App, ATLauncher and others follow when a user needs them.
  - ⬜ `mc-inspect` reads the game version and loader from each covered launcher's instance file, and takes the vanilla client jar from the official launcher's `versions/` folder as well.
  - ⬜ The checkers' `--jar` hints name both places to find the vanilla client jar.

## Review fixes, drawing tool and stray pixels (0.20.0, 2026-12-19)

- ✅ An outside review of `48d62cc` found three bugs, all confirmed and fixed with regression tests: `mc-release` skipped quoted TOML keys (`"side"="CLIENT"` passed as `BOTH`); `evals/art/score.py reveal` scored invalid rankings (`XXZ` gave one condition 3 points); `check_skills.py` let a repeated frontmatter key overwrite the first. The release check now refuses dotted keys and `mods.toml` lines it can't read, for manual review (author: strict everywhere). Rankings must name every task and each column once (author: no separators, no missing tasks).
- ✅ `draw_grid.py` (minecraft-style-art): palette plus one text row per pixel row, PNG plus a 64 px slot preview, best vertical mirror axis, and stray pixels. With named colour ramps the stray test is exact. Author's rule: a lone pixel is fine when it's a lighter or darker step of its neighbours' ramp; a stray is a foreign colour or detached from the silhouette (corner contact counts as attached).
- ✅ `check_texture.py` estimates strays from hue, calibrated on vanilla 1.21.1: 97.7% of items have none (WARN from 1), 97.2% of blocks have at most one (WARN from 2). On 79 blind-rated original sprites, strays didn't track the ratings, so the skill calls it a pointer to look *(unchecked)*.
- First real use (2026-12-19): three wrenches and three electric furnaces drawn with `draw_grid.py`, furnace peers studied from mods' electric furnaces (author: mods, not vanilla). The tool caught a ramp listed in the wrong order; its stray test flagged only deliberate 1-pixel LEDs. Waiting on the author's blind ratings.
- ⬜ A fresh agent session in which `minecraft-style-art`, `mc-inspect` and `mc-release` fire on their own and use the new tools (AGENTS.md "Checking a change", steps 2–3).
- ⬜ Later, only on a real need: a diagonal mirror axis for tools, animation strips and non-square GUI sprites in `draw_grid.py` (author 2026-12-19: not now).

## Item reference discovery (0.20.0)

- Folder medians mix overlays and complete icons. For a specific item, `mc-inspect` now searches explicit archives by name and traces metadata before any pixel work. Synthetic checks plus a local metadata smoke test: four known item IDs returned two flat candidates, an animation and a custom model. Next: in a permitted session, check whether flat candidates match the inventory view. Keep runtime gaps and rights decisions separate from metadata.

## Art comparison (`evals/art/`, pilot 2026-12-12)

**Paused (author, 2026-12-15),** blind ranking included. Resume from the backlog in the "Human review" line below.

- Author: show users what the skills add, mainly for GUI, block and item art: same model (Opus 5.5), same prompt, A = no skills, B = art skills without style files, C = with style files; scripts score + a blind ranking; one comparison image for the README.
- Pilot ✅: 9 tasks × A/B/C × 3 = 81 runs, all produced a PNG. The traces show 53 runs invoking a skill, 42 using the checker and 18 reading style files. Of 75 runs that previewed the result, only 9 did further shell or file work. None inspected real textures or mod jars. This tested access to written guidance, not reference discovery. Median style distance (lower = closer): Mekanism front 2.04/2.08/**0.84**, GT casing 0.52/0.94/0.59, GT circuit 0.59/0.71/0.59, AE2 cell 0.43/0.48/0.51, Create stone 0.82/0.69/0.67, wrench 0.99/0.94/0.88, tin ore **0.94**/1.29/1.40.
- Found: (a) the skills make block textures noisier than vanilla ores (lone pixels at the cap in most B/C tin ores): check the block advice; (b) the GregTech GUI looks vanilla in every condition: style files have no GUI rules (GUI textures never measured); (c) B applies vanilla top-left light to GT casings, C fixes it.
- Claude's blind ranking (2 points for first, 1 for second): A 11, B 9, C 7. C won tin ore, GT casing and the GT GUI; A won wrench, AE2 cell, Mekanism front and Create stone. On the Mekanism front, taste and the measured style disagree: C's dark front is closest by numbers but ranked last.
- Human review: all nine Create cut-stone attempts and all nine vanilla tin ores looked good; the other seven tasks did not. This was a judgment by subject, not an A/B/C ranking. Hold the README comparison and reruns. Backlog: review ore noise and GUI guidance before rerunning those tasks. A possible fourth condition would test guide-derived techniques separately, with source permissions and credits checked first.

## Original inventory items (separate from A/B/C)

Prioritize [drawing on the native grid](../skills/art/minecraft-style-art/ITEM-DIRECTION.md) after studying permitted item peers. Keep concepts for exploring shapes and automatic reductions for comparison. These are working choices, not proven advantages: one returning reviewer, small batches, different designs and effort, no in-game or fresh-install test. Below, accepted includes favorites. The sprites were 16×16, shown in equal 64 px slots before zoom.

- **Peer study:** the reviewer accepted 4/4 new wrenches vs 0/4 older controls. Across staffs, leaves and power cells, 6/12 first drafts vs 2/12 controls were accepted. Of 12 matched revisions, 8 ratings stayed the same, 4 fell and none rose. The favorite linden leaf dropped to acceptable. Keep the original in contention.
- **Wrench concepts:** the early painted-prop prompts omitted Minecraft. A second test compared generic inventory, Minecraft pixel art and Minecraft plus shape cues across three matched seeds. All nine illustrations were rejected. These were resized previews, not finished sprites. The test changed whole phrases, not just one word.
- **Five production routes from those nine concepts:** area reduction 1/9 accepted, cluster reconstruction 0/9, cluster plus manual edits 2/9, independent redraw from the concept 0/9. A separate paired ballot gave Pixagram 0/9 and the same area controls 2/9. One control changed rating. No favorites despite valid PNGs. The concept redraws were not the peer-study wrenches.
- **Power cells:** all ten favorite mod references had left-right symmetric silhouettes, as did five of twelve rejected originals. In three new casing pairs, only the symmetric spool was accepted, with the wider cyan window preferred. Symmetry varied between casings, not within pairs. For the first 36 wrenches, median diagonal silhouette overlap was 69.6% in both accepted and rejected groups.

**Proposed, not run:** vary only silhouette symmetry or contact alignment within the same casing. Hold palette, lighting, charge area and display fixed. Judge blind, allow all rejects and record recognition, fit and preference separately. No universal symmetry threshold or color rule.

## Lite and Full (0.12.0)

- Lite = `mc-modding`. Full adds `mc-creator` without replacing or duplicating development skills. Use the plugin manifests for discovery and `scripts/export_profile.py` for filtered folder installs. The add-on is optional even for release automation.
- A release has two separate audiences: players need reproducible steps, and an announcement needs matching footage and a verified public link. The beta creator skills take a local release brief or independent inputs. Reuse the version and sources, not private project files. Test the guide against a released build, the edit on approved footage, and the social flow on a user-selected platform before graduating them. The custom adapter contract remains available alongside the opt-in routes below.
- Local checks: in separate Claude Code sessions with invented release details, `mc-guide` marked a missing replay, the trailer and social requests selected `mc-video` and `mc-social-publish`, and `mc-mod-ci` remained available before and after removing the add-on. The text-only announcement didn't have enough inputs for a digest and wasn't sent. Real-project replay, platform delivery and non-Claude client discovery still need verification.
- Gate future MCP work on a demonstrated gap. Phase 3 belongs to Lite; optional editor or social connectors belong in `creator/`. Each needs explicit setup, a capability check, a workflow without MCP and a separate authorization step for publication.

### Full integrations (mc-creator 0.13.0)

- Before recording, FFmpeg cannot reposition a Minecraft camera. `mc-cinematics` uses the upstream ImmersiveCinematics Editor MCP tools to direct shots. A saved timeline is not a captured video. Verify a real editor session, script validation and framing before graduating the skill.
- The original generic publishing adapter had no channel implementation. The first two routes are AiToEarn through an authorized regional MCP client and Social-Auto-Upload through an installed CLI. No services are installed by the skills. An authenticated session does not identify the intended channel, and a successful CLI exit does not prove publication. Require independent account and status checks. Test only with explicit permission for the precise audience; never use a public-only route for a private trial.

- Claude Code local marketplace check: in a fresh session against an isolated datapack validated against a vanilla jar, `mc-cinematics` triggered but initially guessed the function path. After requiring cue lookup and enabling file discovery, it read the correct function and delivered the offline shot list. `mc-social-publish` triggered and rejected a private scheduled CLI job, explaining the missing MCP capabilities and approval. No live editor, login or submission was tested.

### Gameplay recording: ImmersiveCinematics fork (Full, proposed)

Keep the upstream projects as installation references. Neither development fork is a Full dependency:

- [HarrytheCake/ImmersiveCinematics](https://github.com/HarrytheCake/ImmersiveCinematics) → [upstream mod](https://github.com/SanZiNEO/ImmersiveCinematics): game-side capture, timing and native video export.
- [HarrytheCake/ImmersiveCinematicsEditor](https://github.com/HarrytheCake/ImmersiveCinematicsEditor) → [upstream editor](https://github.com/SanZiNEO/ImmersiveCinematicsEditor): timeline controls, progress and MCP integration. Use a separate feature branch and PR against the editor for those changes; link any dependent mod PR and specify the required protocol version.

1. **Check upstream first.** Look for a shipped exporter or work in progress before starting a branch. The [preview stream](https://github.com/SanZiNEO/ImmersiveCinematics/blob/main/plans/complete/0.3.6/J-media/preview-stream.md) can drop frames and carries no game audio. Test a short local recording against the timeline and check frame timing, duration and audio sync. Keep external recording available for ordinary gameplay.
2. **If native export is still missing**, consider a dedicated recording consumer for the mod's [capture layer](https://github.com/SanZiNEO/ImmersiveCinematics/blob/main/plans/complete/0.3.6/J-media/capture.md). In a checkout of the mod, branch from the current upstream base, keep the change focused, and test both exported footage and existing preview playback. Editor or MCP controls are a separate change.
3. **Contribute upstream if approved.** Push each feature branch to its corresponding fork and open a pull request against the matching upstream project following its contribution rules. Include the tested game, loader and mod versions, reproduction steps, recording results and known limits. Distinguish fork-only features from released upstream support.

### Recording and narration checks (mc-creator 0.14.0)

- [mc-recording](../creator/skills/beta/mc-recording/SKILL.md) uses the existing game socket, not an editor command or fork. A simulated WebUI session supplied real H.264 with irregular timestamps. The MP4 decoded to 24 matching frames over 1.002 seconds. The preview has no game sound. Still open: a live take in a compatible game, timing under load, visual review, and recording game audio via a separate capture route.
- [mc-narration](../creator/skills/beta/mc-narration/SKILL.md) used two reordered cuts from synthetic footage. Installed Windows voices produced eight-second English (en-US) and Taiwanese Mandarin (zh-TW) WAVs and MP4s, with and without mixed source audio. The Windows subtitle preview initially failed on Chinese text; UTF-8 output fixed it. Still open: listening review, zh-CN synthesis and higher-quality local model evaluation. Numbered WAVs are the portable handoff.
- Fresh read-only Claude Code sessions with the Full export in a Fabric fixture selected both skills independently. The recording session chose game-window capture when sound was required. The narration session kept zh-CN distinct from zh-TW. These were discovery checks, not live sessions with the game or a full workflow trial.

### Voice profiles and thumbnail research (mc-creator 0.15.0)

- [Voice profiles](../creator/skills/beta/mc-narration/VOICES.md) separate the model and speaker from the edit. The exported Full skill rendered the same four-second cut with two local FFmpeg Flite voices. The audio differed; quality was not rated. Kokoro and Piper profiles are examples, not tested model integrations. A fresh Claude Code session selected `mc-narration` and suggested using isolated Python to compare one cue, exposing a sibling import failure now covered by the CLI tests.
- [Thumbnail research](THUMBNAILS.md) compares local MOSS-Image and Krea 2 workflows with hosted GPT Image. Test against the same real screenshot with a separately typeset title before adding a generator.

### Deferred Bilibili candidate: BiliUp (Full only, unchecked locally)

Consider the external [BiliUp CLI](https://github.com/biliup/biliup) for an operator-selected Bilibili adapter, not its recording service. It is not bundled or enabled. The [MIT licence](https://github.com/biliup/biliup/blob/master/LICENSE) and [README](https://github.com/biliup/biliup/blob/master/README.md) commercial-use warning conflict. Clarify that discrepancy before recommending commercial use.

- Check the installed CLI's help and independently confirm the authenticated account. Keep the cookie file outside the repository, staging directory and logs. Use only footage the user is authorized to publish.
- Before implementing delivery, extend the approved preview to cover Bilibili-specific metadata (title, category, tags, rights/source, cover and parts). Reject an unsupported audience or schedule instead of substituting a default.
- The [uploader source](https://github.com/biliup/biliup/blob/master/crates/biliup-cli/src/uploader.rs) distinguishes transfer checkpoints from archive status. Submission isn't publication. Reconcile against the correct account's submissions, save a stable AV/BV identifier and query status until the target state is confirmed. Pending moderation, missing ID or an ambiguous match must block a second upload. Verify this on an authorized test account before shipping an adapter.

## Workflow readiness and efficiency

**Complete one working path before paying for a full zero-shot run.** Test stages now with small fixtures and saved outputs. These checks expose gaps without rebuilding a mod to test a video edit. They are not zero-shot results. Fix observed failures in the simplest place that works: a step, script, template or existing skill before a new skill.

### Toolchain footprint and delivery order

Track the [total toolkit size](../SCOPE.md#total-toolkit-size) alongside time and tokens. Measure the uncompressed skills with `python scripts/export_profile.py lite --size` or `full --size`, then [budget external components](../skills/beta/mc-environment/FOOTPRINT.md) separately. Include the runtime, build downloads, caches, codecs, optional models and peak temporary space. Compare cold setup with an existing installation. A user who declines a 10 GB image model can keep a real screenshot or approve a hosted GPT Image edit; neither route requires a local image model. Record service costs and transferred data separately.

1. **Coordination:** [mc-workflow](../skills/beta/mc-workflow/SKILL.md) records local evidence and blockers, not proof of execution or approval. Verify resumption and selective invalidation before adding more stages.
2. **Environment:** [mc-environment](../skills/beta/mc-environment/SKILL.md) checks local JDK and Gradle candidates and size budgets before setup. A discovered executable still needs a trusted launch check.
3. **Starter:** use the [compile probe and wrapper checks](../skills/beta/mc-scaffold/SKILL.md). Close the clean build and gameplay gaps before expanding loader coverage.
4. **Release:** [prepare and reconcile](../skills/beta/mc-release/SKILL.md) one tested artifact at a time, independently of social jobs.
5. **Thumbnail:** start with [local composition](../creator/skills/beta/mc-thumbnail/SKILL.md). Compare [optional generation routes](THUMBNAILS.md) only if a real frame needs additional artwork.
6. **Media review:** [scan the final delivery files](../creator/skills/beta/mc-video-review/SKILL.md), then review content and privacy against the intended destination. Keep the full acceptance run behind the readiness gates below.

### Readiness gates

Use one add-on, one loader and one Minecraft version first. Each stage must produce evidence the next stage can use without a human rewriting it.

| Stage | Evidence required before the full trial |
|---|---|
| Fresh install and setup | A newly installed agent discovers the selected profile, checks prerequisites and identifies any user-only setup. |
| Idea to playable mod | From an empty folder, turn the idea into testable behavior, scaffold the project, build a distributable jar and demonstrate the behavior in game. Check a dedicated server when applicable. |
| Lite release | Install the jar in a clean instance. Confirm the README and listing describe the tested version and dependencies. Identify the repository and release destination, verify the staged jar against the tested hash, and simulate a retry without duplicating a release. |
| Full media | Use the same build for a replayable player guide, a shot plan, actual gameplay capture and a reviewed video. Include narration, localization and a thumbnail when required by the task. A camera timeline alone is not footage. |
| Full distribution | Preview the exact media, account, audience and time per destination. Simulate acceptance, moderation, failure and retry. Reconcile an uncertain submission without reposting. |

Across stages, test resuming after interruption: record the build identity, completed checks, artifact locations and pending decisions locally. Reuse only matching evidence. A changed artifact needs fresh checks and approval. Never store credentials in the handoff.

Lite can enter its own trial once the first three gates pass. Full needs all five. One proven route is enough to begin; additional loaders, agents, editors and publishing providers can follow. A live release and each social post require separate explicit authorization. A dry run proves preparation only; claim live delivery only after verifying the remote artifact or post.

### Rehearsal: a Create add-on end to end (mc-modding 0.19.0)

A coached, agent-led run of the Lite task on one route: Minecraft 1.21.1, NeoForge 21.1.265, Create 6.0.10, Java 21, Gradle 8.14.3. Two survival-craftable generators, one powered by daylight and one by a magma block. Not a zero-shot trial and not a matched pair.

- **Passed with the final jar:**
  - A clean build that pins the host jar's checksum and keeps the host's libraries compile-only.
  - The missing-host control: without Create, the loader refused the add-on, naming the required version.
  - A dedicated server and a client, two runs each. Every run went through baseline, active, overload, recovery, inactive, removed and pre-save stages, and the second run also through a world reload. Shaft speed was 16 and 8 RPM, capacity 160 and 96 SU, and there was no second power source. Every log names the hashes of the jars that were loaded. The client captured about 420 frames.
- **Failures on the way:**
  - An earlier jar failed its first active-speed check; the cause wasn't recorded, and the jar was rebuilt.
  - After a reload, the probe read Create's shaft block entity before it was back. The resulting NullPointerException failed both second runs until the probe checked the block first (now in [the self-test protocol](../skills/dev/mc-dev-client-test/SELFTEST.md)).
  - The frame-capture helper called itself and crashed the client with a stack overflow after the probe had passed; it was fixed before the final takes.
  - All of these failures were in the test tooling or earlier builds; none is a finding about Create.
- **Offline release (2026-12-15):** the rehearsal's release check passed. The jar installed on the clean dedicated server and client is the tested jar; every run passed; the README and notes state the tested Minecraft, NeoForge, Create and Java versions, both generators' numbers and the licence. Five unsafe retries were refused (duplicate listing, draft, changed notes, wrong file, changed digest). [mc-release](../skills/beta/mc-release/SKILL.md)'s checker, with the add-on and its tested host, then went through the documented order on the same jar against a simulated GitHub release: preview, *not found* in an empty snapshot, *already listed, do not upload* once listed, *listing and download match* for the copy installed on the clean server, and a refusal after the notes changed. The destination was a placeholder; nothing was uploaded.
- **Not reached:** edited video, narration, thumbnail and guide.
- **Gates:** *idea to playable mod* and *Lite release* have evidence on this one route (NeoForge 1.21.1 + Create). *Fresh install and setup* passed afterwards (next section).

### Fresh install check and trial staging (mc-modding 0.19.0, 2026-12-15)

- **Fresh install and setup: passed on Claude Code.**
  - Lite was installed from the GitHub marketplace with `--scope project` into an empty project.
  - A new session loaded only that project's settings: no user plugins, memory or MCP servers.
  - Asked what the machine has, what is missing and what the user must decide, it:
    - fired `mc-environment` on its own and ran its `doctor`;
    - read the add-on route in `mc-scaffold`;
    - found the installed JDKs, cached Gradle distributions, cached loaders and free disk space;
    - listed the user's decisions: game version and loader, the first feature, IDs, permission to download, and the server EULA.
  - One Opus 5.5 session of 45 turns: $0.88 at list prices, 86 seconds.
  - Tokens: 939,965 input (40 uncached, 66,235 written to cache, 873,690 read from cache) and 8,512 output (1,546 of them thinking), plus 1,274 on a Haiku helper call.
- **Same question with and without Lite (one pair, 2026-12-15).**
  - The first no-skills run was spoiled: its prompt mentioned installed skills, so the session found the plugin cache, read our `SKILL.md` files and ran `doctor`. A prompt that names the skills leaks them into the no-skills arm.
  - Rerun with a neutral prompt (what the machine has for Minecraft modding, what is missing, what the user must decide), the same model (Opus 5.5) and two empty projects, one with Lite installed. Neither transcript touched the plugin cache or our files.

    | | Lite | No skills | Lite saves |
    |---|---:|---:|---:|
    | Tokens (input + output) | 416,043 | 459,228 | 9% |
    | of them read from cache | 381,159 | 418,443 | |
    | Output tokens | 5,077 | 8,572 | 41% |
    | Cost at list prices | $0.42 | $0.51 | 19% |
    | Time | 48 s | 75 s | 36% |
    | Turns | 23 | 51 | 55% |
    | Tool calls | 21 | 50 | 58% |

  - Answers were about equal. Both missed the portable launcher. The no-skills arm noticed Git's ownership check on the project drive and the editor in use; Lite named the `gradlew --version` check to run after setup.
  - **What the skills cost in tokens (Lite arm, 9 Opus calls):**
    - The skill list sits in every call: 3,083 tokens (first-call context 38,039 against 34,956), about 110 per skill, so 27,747 over the run.
    - `mc-environment`'s `SKILL.md` (about 1,250 tokens) stayed in the context for the 8 calls after it was read: about 10,000.
    - Together about 37,750 tokens, 9.1% of the run. The `doctor` output (about 340 tokens per call) is counted as work, not skill reading.
    - The rest of the Lite run took about 378,000 tokens against the no-skills run's 459,228: the skills paid for themselves by cutting the searching.
  - ⬜ Watch the per-skill list cost as skills are added, and repeat the pair on a build task (the staged trial) before quoting the saving as general.
- **Misses to fix:**
  - ⬜ A portable launcher on another drive wasn't found; only the standard install locations were searched. `mc-environment` should ask where launchers live, or search them.
  - ⬜ The first `doctor` call left out the Java and Gradle pins it requires.
- **All three Lite gates now have evidence on one route.** The Lite trial is staged with its [conditions](ZERO-SHOT.md) frozen before either arm ran:
  - $40 and 3 hours per arm, Opus 5.5 in both;
  - web on, permission checks skipped (the author's choice);
  - client and server allowed;
  - a cold, separate Gradle cache per arm;
  - baseline first.
  - Not run yet.

### Stage checks: host add-ons (mc-modding 0.18.0)

- The standalone starter doctor originally missed a JDK behind a launcher shim and a cached Gradle distribution. Both doctors now find the same local candidates. The disposable Fabric starter still passed a temporary compile without executing the mod. Project pin and launcher mismatch tests use saved fixtures, not a Gradle build.
- Read-only inspection found stress and rotation declarations in Create 6.0.10 (NeoForge), 6.0.8 (Forge) and Create Fabric 6.0.8.1. All three rejected the standalone starter's game version. Jar metadata matched two installed pairs: Create Central Kitchen on NeoForge and Create: New Age on Forge. These observations are not version recommendations, proof of API stability or gameplay results.
- Fresh Claude Code sessions in a disposable Minecraft project selected the add-on route before the Fabric generator, distinguished public Java declarations from supported APIs, rejected old PASS lines and separated cache discovery from launcher checks. Tests reject stale or incomplete simulated self-test results. Still open: clean add-on build, real client and server results, and full media rehearsal. No zero-shot trial yet.

### Stage checks: starter, release and media (mc-modding 0.17.0, mc-creator 0.16.0)

- The Loader-only probe compiled and checked the disposable Fabric starter in a temporary jar. Wrapper fixtures caught duplicate properties, missing checksums and changed bytes. This did not run the mod. Wrapper generation and the clean Gradle build were blocked; no client or dedicated-server gameplay was verified. A local export also picked up Gradle caches and a generated report under the template. Both size measurement and export now omit those directories.
- Offline GitHub and Modrinth fixtures covered matching listings and separate downloads, rejected changed notes or bytes, and stopped on incomplete side checks, drafts and ambiguous versions. No live listing, ownership, visibility or publication was tested.
- Local FFmpeg produced English and Simplified Chinese covers from a synthetic video, including an inset with an imported background. Both small proofs were legible. No model or hosted generation was used. The six-second motion clip decoded 144 frames and yielded a nine-frame sheet; the three-second black, frozen and silent control flagged all three problems at zero. A separate test ran a cut, SRT and synthetic WAV mix through final MP4 review. Privacy, pronunciation, gameplay accuracy and real capture still need human review on actual footage.
- Fresh read-only Claude Code sessions using folder exports in the disposable Fabric project selected `mc-release` in Lite, `mc-thumbnail` and `mc-video-review` in Full, then `mc-scaffold` after returning to Lite without creator skills. The first release answer incorrectly inferred loading from a smoke test. After clarifying the compile-only scope, a fresh session distinguished compilation, loading and gameplay and withheld release. These were discovery checks, not a zero-shot trial.

### Stage checks: coordination and setup (mc-modding 0.16.0)

- Fresh Claude Code sessions in a disposable Fabric project selected `mc-environment` with the Lite export and `mc-workflow` with Full. The Lite session used the exact Java and Gradle pins; the Full session kept the build and release preview when only the voiceover changed. Neither session executed the workflow or published anything.
- Separate local checks found the matching JDK and cached Gradle distribution without explicit paths. Simulated runs resumed across processes, invalidated dependent checks on source changes and kept unaffected branches. Footprint tests covered reuse under a zero-download limit and an unknown component size. These checks do not establish a fresh-machine build or a full installation size.

### Stage check: first Fabric jar (mc-modding 0.15.0)

- Observed: the installed Java launcher worked but did not identify a JDK home, and Gradle was absent from PATH despite a cached distribution. [mc-scaffold](../skills/beta/mc-scaffold/SKILL.md) confirmed both with explicit homes. An isolated Claude Code session using the Lite export found the starter pins for a new mod and proposed separate-slot crafting and a single-stack negative control. This was a read-only discovery check, not a fresh-install trial.
- Generated a project from an empty directory. Compiled its initializer directly with `javac` against the pinned Loader. Manually packaged a fixture with a two-gravel recipe; the starter jar comparison and Minecraft data checker passed. This bypassed Gradle resource processing. Still open: wrapper generation, clean Gradle build, actual crafting and dedicated-server behavior. Gates 1–2 remain open.

### Zero-shot protocol and cost comparison

Use the [Create add-on prompts and evaluator rubric](ZERO-SHOT.md). Both profiles must discover the host's stack and API and prove two distinct survival generators work. The gravel starter remains a toolchain diagnostic, not the acceptance task. A host-led template replaces the standalone Fabric starter when their targets differ. Keep release comparisons manual for unsupported provider or loader combinations.

1. **Define success before the run.** Keep the prompt, expected behavior, required artifacts, quality checks, budget and stop conditions fixed. Keep the rubric and skill names out of the prompt. Start from a clean agent profile and empty project with one idea, no prior conversations, prepared outputs or coaching. Log setup decisions and approvals separately from corrective help.
2. **Measure a matched pair.** Run once without the collection and once with the selected profile. Match agent, model, settings, machine, available tools, permissions and cache state. Record cold setup separately from repeat runs. Start timing at the same point in each run and stop at verified completion, failure or budget exhaustion.
3. **Record costs by stage and overall.** Use reported input and output tokens, with cache reads/writes broken out where available and counted only once. Include retries and subagents. Record wall-clock time, setup and build waits, time waiting for people, human interventions, failed attempts and any skipped checks. Use “unavailable” for missing telemetry, not zero.
4. **Report like-for-like results.** Show completion rate and failures alongside totals. For pairs meeting the same quality bar, calculate token and time savings separately as `(baseline - with skills) / baseline × 100` for a nonzero baseline. Report negative results too. An incomplete baseline is a completion comparison, not a percentage saving. Repeat matched runs before making general claims; label a single pair a pilot.

## Phase 2: tools inside the skills (after phase 1 has been used for a while)

Only for things a skill keeps having to rebuild by hand:
- Generic `smoke.py` (dev client runner with self-test verdict and a two-client limit) and `winshot.py` (PrintWindow capture) as `scripts/` in `mc-dev-client-test`, from the Cake multiloader kit's tools.
- `yarn2moj.py` (Yarn names left in mixin strings) as a script in `mc-porting`.
- A self-test mode template (small Java class per loader) for projects that don't have one.
- Candidate skills, each waiting for an observed need (SCOPE.md): `mc-multiloader-kit`, `mc-mixin` (writing and debugging mixins, MixinExtras), `mc-modpack` (packwiz / `.mrpack` / Prism pre-launch updates), `mc-major-mods` (hooking into JEI/REI/EMI, Create, AE2, Mekanism: Maven coordinates, optional-dependency pattern), art follow-ups (`mc-sound`, item/block model JSON).

## Phase 3: MCP game bridge (only if the dev-client loop is the slow part)

A dev-only mod + local MCP server: `start_client`, `run_command`, `screenshot`, `read_chat`, `wait_for_log`, `open_screen`, `stop_client` against one running dev client. Decide after phase 2, from how much time restart-per-check self-tests cost. Fabric 1.20.4 first.
