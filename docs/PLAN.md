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

## Art comparison (`evals/art/`, pilot 2026-12-12)

- Author: show users what the skills add, mainly for GUI, block and item art: same model (Opus 5.5), same prompt, A = no skills, B = art skills without style files, C = with style files; scripts score + a blind ranking; one comparison image for the README.
- Pilot ✅: 9 tasks × A/B/C × 3 = 81 runs, all produced a PNG; every B/C run loaded the skill, every C run on a mod task read its style file. Median style distance (lower = closer): Mekanism front 2.04/2.08/**0.84**, GT casing 0.52/0.94/0.59, GT circuit 0.59/0.71/0.59, AE2 cell 0.43/0.48/0.51, Create stone 0.82/0.69/0.67, wrench 0.99/0.94/0.88, tin ore **0.94**/1.29/1.40.
- Found: (a) the skills make block textures noisier than vanilla ores (lone pixels at the cap in most B/C tin ores): check the block advice; (b) the GregTech GUI looks vanilla in every condition: style files have no GUI rules (GUI textures never measured); (c) B applies vanilla top-left light to GT casings, C fixes it.
- Claude's blind ranking (2 points for first, 1 for second): A 11, B 9, C 7. C won tin ore, GT casing and the GT GUI; A won wrench, AE2 cell, Mekanism front and Create stone. On the Mekanism front, taste and the measured style disagree: C's dark front is closest by numbers but ranked last. The author's own ranking is still to come.
- Next: the author's blind ranking → `score.py reveal` → `score.py figure` → README image; then fix (a) and (b) and rerun those tasks; then guide-derived rules (Derek Yu, Slynyrd, saint11, Lospec; techniques only, in our own words, each checked against vanilla's numbers, credited in `NOTICE`) as condition D on the same tasks, kept only if they help.

## Lite and Full (0.12.0)

- Lite = `mc-modding`. Full adds `mc-creator` without replacing or duplicating development skills. Use the plugin manifests for discovery and `scripts/export_profile.py` for filtered folder installs. The add-on is optional even for release automation.
- A release has two separate audiences: players need reproducible steps, and an announcement needs matching footage and a verified public link. The beta creator skills take a local release brief or independent inputs. Reuse the version and sources, not private project files. Test the guide against a released build, the edit on approved footage, and the social flow on a user-selected platform before graduating them. The custom adapter contract remains available alongside the opt-in routes below.
- Local checks: in separate Claude Code sessions with invented release details, `mc-guide` marked a missing replay, the trailer and social requests selected `mc-video` and `mc-social-publish`, and `mc-mod-ci` remained available before and after removing the add-on. The text-only announcement didn't have enough inputs for a digest and wasn't sent. Real-project replay, platform delivery and non-Claude client discovery still need verification.
- Gate future MCP work on a demonstrated gap. Phase 3 belongs to Lite; optional editor or social connectors belong in `creator/`. Each needs explicit setup, a capability check, a workflow without MCP and a separate authorization step for publication.

### Full integrations (mc-creator 0.13.0)

- Before recording, FFmpeg cannot reposition a Minecraft camera. `mc-cinematics` uses the upstream ImmersiveCinematics Editor MCP tools to direct shots. A saved timeline is not a captured video. Verify a real editor session, script validation and framing before graduating the skill.
- The original generic publishing adapter had no channel implementation. The first two routes are AiToEarn through an authorized regional MCP client and Social-Auto-Upload through an installed CLI. No services are installed by the skills. An authenticated session does not identify the intended channel, and a successful CLI exit does not prove publication. Require independent account and status checks. Test only with explicit permission for the precise audience; never use a public-only route for a private trial.

- Claude Code local marketplace check: in a fresh session against an isolated datapack validated against a vanilla jar, `mc-cinematics` triggered but initially guessed the function path. After requiring cue lookup and enabling file discovery, it read the correct function and delivered the offline shot list. `mc-social-publish` triggered and rejected a private scheduled CLI job, explaining the missing MCP capabilities and approval. No live editor, login or submission was tested.

### Deferred Bilibili candidate: BiliUp (Full only, unchecked locally)

Consider the external [BiliUp CLI](https://github.com/biliup/biliup) for an operator-selected Bilibili adapter, not its recording service. It is not bundled or enabled. The [MIT licence](https://github.com/biliup/biliup/blob/master/LICENSE) and [README](https://github.com/biliup/biliup/blob/master/README.md) commercial-use warning conflict. Clarify that discrepancy before recommending commercial use.

- Check the installed CLI's help and independently confirm the authenticated account. Keep the cookie file outside the repository, staging directory and logs. Use only footage the user is authorized to publish.
- Before implementing delivery, extend the approved preview to cover Bilibili-specific metadata (title, category, tags, rights/source, cover and parts). Reject an unsupported audience or schedule instead of substituting a default.
- The [uploader source](https://github.com/biliup/biliup/blob/master/crates/biliup-cli/src/uploader.rs) distinguishes transfer checkpoints from archive status. Submission isn't publication. Reconcile against the correct account's submissions, save a stable AV/BV identifier and query status until the target state is confirmed. Pending moderation, missing ID or an ambiguous match must block a second upload. Verify this on an authorized test account before shipping an adapter.

## Phase 2: tools inside the skills (after phase 1 has been used for a while)

Only for things a skill keeps having to rebuild by hand:
- Generic `smoke.py` (dev client runner with self-test verdict and a two-client limit) and `winshot.py` (PrintWindow capture) as `scripts/` in `mc-dev-client-test`, from the Cake multiloader kit's tools.
- `yarn2moj.py` (Yarn names left in mixin strings) as a script in `mc-porting`.
- A self-test mode template (small Java class per loader) for projects that don't have one.
- Candidate skills, each waiting for an observed need (SCOPE.md): `mc-multiloader-kit`, `mc-mixin` (writing and debugging mixins, MixinExtras), `mc-modpack` (packwiz / `.mrpack` / Prism pre-launch updates), `mc-major-mods` (hooking into JEI/REI/EMI, Create, AE2, Mekanism: Maven coordinates, optional-dependency pattern), art follow-ups (`mc-sound`, item/block model JSON).

## Phase 3: MCP game bridge (only if the dev-client loop is the slow part)

A dev-only mod + local MCP server: `start_client`, `run_command`, `screenshot`, `read_chat`, `wait_for_log`, `open_screen`, `stop_client` against one running dev client. Decide after phase 2, from how much time restart-per-check self-tests cost. Fabric 1.20.4 first.
