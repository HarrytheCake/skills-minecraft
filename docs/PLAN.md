# Plan

Goal: one place for the Minecraft modding know-how that the author's projects share (Monumenta Cakedition and the Cake series first, other Fabric / NeoForge / Forge projects later), loaded by Claude Code as a plugin instead of being re-explained in each project.

## Decisions (2026-12-11)

- Repo: `HarrytheCake/skills-minecraft`, public. Licence Apache-2.0.
- Outside material is credited in `NOTICE`. ~~No further permission check needed for the art skill.~~ Replaced 2026-12-24: credit is not a licence. The art skill's source guide had none, so the author chose to rewrite the text from our own measurements ([review](#licence-and-session-review-0220-2026-12-24)).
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
- What the 0.9.0–0.10.0 drafts were tried on (moved from `mc-inspect`): the pack part on four real packs (166–238 mods, FTB Quests 2001 and 2101, up to 1,934 quests); the texture and multiblock parts on three (GregTech CEu with 107 KubeJS multiblocks, Immersive Engineering templates, Patchouli books), with one outside-agent run through the Antigravity CLI.
- Packs used for testing are other people's work: findings in them stay out of reports and fixtures; only numbers are measured from them.

## Companion skills in the README (decided 2026-12-15)

- Author: the README recommends [mattpocock/skills](https://github.com/mattpocock/skills) alongside this collection, for the general engineering work around a mod (test-first development, diagnosing bugs, domain modelling, writing for agents, PR bodies). This collection stays Minecraft-specific and doesn't copy those skills.
- ✅ Both READMEs recommend `tdd`, `diagnosing-bugs`, `domain-modeling`, `writing-for-agents` and `pr` under Install, with selective installation and per-repository setup. Checked the names, instructions and MIT licence upstream.

## Multiple launchers (planned 2026-12-15)

- **Observed failure:** the fresh-install session didn't find a portable Prism Launcher on another drive; it searched only the standard install locations.
- **Released in mc-modding 0.21.0.** Windows portable Prism and official Java launcher directory markers observed read-only. Installed Prism defaults, other MultiMC variants, non-Windows defaults and live official profile selection remain *(unchecked)*. Other launchers follow on demand.
  - ✅ [Find instances](../skills/beta/mc-environment/SKILL.md) checks selected standard, portable and custom locations, including other Windows fixed drives on request, and reports coverage and limits.
  - ✅ `mc-instance` separates shared game-folder rules from [launcher layouts](../skills/dev/mc-instance/LAUNCHERS.md).
  - ✅ `mc-inspect` reads Prism components or an explicitly selected official version JSON, follows local inheritance and finds the base vanilla jar. Custom game folders and conflicting selections tested with fixtures. No account or profile files read.
  - ✅ The same-size replacement of a mod jar and the installation of a missing vanilla jar used to leave a report `FRESH`. [Report checks](../skills/beta/mc-inspect/SKILL.md#pack-ids-recipes-quests) now compare input contents as well as versions. Fixtures cover data packs, KubeJS startup scripts and exports, and quest chapters. Older reports must be regenerated.
  - ✅ Both pack checkers' `--jar` hints name the Prism and official Java layouts.

## Licence and session review (0.22.0, 2026-12-24)

- **Licence audit of the art skills.** No copied image, model or texture was found in the files or the history. The text of `minecraft-style-art` followed an unlicensed guide closely and was rewritten. The style files hold measurements and descriptions of mods whose art is often reserved; credits, a rights note per file and a rights check before sheets are opened or sent were added.
  - ⬜ Which contact sheets went to the outside agent for the 0.11.0 drafts isn't recorded in the repository.
- **Review of real sessions since 2026-12-11.** 24 of 28 Lite skills had been used, mostly without being named in the prompt. Never used: `mc-crash-diagnosis`, `mc-performance`, `mc-datagen`, `mc-workflow`.
  - ✅ `mc-quests` graduated: several days of edits to a live 2001-line book that was also edited in game, one conflict refused, nothing overwritten. The earlier bar (a GregTech or Mekanism pack) was set aside by the author.
  - ✅ `mc-mod-ci` graduated: 14 builds of one mod sent to CurseForge. Publishing a mod to Modrinth stays unchecked.
  - ⬜ `mc-gametest` stays beta: the sessions reviewed wrote JUnit tests, and no completed GameTest run was found.
  - ⬜ `mc-gui-design` and `mc-sides` stay beta until an in-game screen check and a dedicated-server run back them.
  - ✅ The five checkers (`mixin_check`, `side_check`, `lang_check`, `pack_check`, `ci_check`) have tests (0.22.1). Writing them turned up wrong passes, now fixed. On 18 Cake mods and three `mods/` folders the exit codes stayed the same.
  - ✅ The check also runs on Windows.
  - ⬜ Still without tests of their own: `frametimes`, `lib_facts`, `modrinth_upload` and `balance_tools`.

## Review fixes, drawing tool and stray pixels (0.20.0, 2026-12-19)

- ✅ An outside review of `48d62cc` found three bugs, all confirmed and fixed with regression tests: `mc-release` skipped quoted TOML keys (`"side"="CLIENT"` passed as `BOTH`); `evals/art/score.py reveal` scored invalid rankings (`XXZ` gave one condition 3 points); `check_skills.py` let a repeated frontmatter key overwrite the first. The release check now refuses dotted keys and `mods.toml` lines it can't read, for manual review (author: strict everywhere). Rankings must name every task and each column once (author: no separators, no missing tasks).
- ✅ `draw_grid.py` (minecraft-style-art): palette plus one text row per pixel row, PNG plus a 64 px slot preview, best vertical mirror axis, and stray pixels. With named colour ramps the stray test is exact. Author's rule: a lone pixel is fine when it's a lighter or darker step of its neighbours' ramp; a stray is a foreign colour or detached from the silhouette (corner contact counts as attached).
- ✅ `check_texture.py` estimates strays from hue, calibrated on vanilla 1.21.1: 97.7% of items have none (WARN from 1), 97.2% of blocks have at most one (WARN from 2). On 79 blind-rated original sprites, strays didn't track the ratings, so the skill calls it a pointer to look *(unchecked)*.
- First real use (2026-12-19): three wrenches and three electric furnaces drawn with `draw_grid.py`, furnace peers studied from mods' electric furnaces (author: mods, not vanilla). The tool caught a ramp listed in the wrong order; its stray test flagged only deliberate 1-pixel LEDs. Waiting on the author's blind ratings.
- ✅ Separate local self-review (2026-12-19): kept the prototype and three redraws of a wrench, gear, power cell and electric furnace. All 38 texture files across the four passes regenerated byte-for-byte from their grids. At 64 px the first redraw’s steel rim hid the gear opening against slot grey despite clean texture checks. A darker rim and wider opening restored the contrast. The last pass changed only the teeth and rim, and four pixels in the hot side vent. The gallery preserves each pass and the rear-view projection correction. No player ratings or in-game test; the blind review above remains open.
- ⬜ A fresh agent session in which `minecraft-style-art`, `mc-inspect` and `mc-release` fire on their own and use the new tools (AGENTS.md "Checking a change", steps 2–3).
- ✅ Diagonal mirror axis for tools in `draw_grid.py`: added in 0.22.0 after a weapon set needed it.
- ⬜ Later, only on a real need: animation strips and non-square GUI sprites in `draw_grid.py` (author 2026-12-19: not now).

## Item reference discovery (0.20.0)

- Folder medians mix overlays and complete icons. For a specific item, `mc-inspect` now searches explicit archives by name and traces metadata before any pixel work. Synthetic checks plus a local metadata smoke test: four known item IDs returned two flat candidates, an animation and a custom model. Next: in a permitted session, check whether flat candidates match the inventory view. Keep runtime gaps and rights decisions separate from metadata.

## Art comparison (`evals/art/`, pilot 2026-12-12)

**Benchmark paused.** The author reviewed the blind sheets on 2026-12-17: all nine Create cut stone and all nine vanilla tin ore samples looked good; none of the other seven sheets did. This is feedback by task, not a ranking of A/B/C.

- Author: show users what the skills add, mainly for GUI, block and item art: same model (Opus 5.5), same prompt, A = no skills, B = art skills without style files, C = with style files; scripts score + a blind ranking; one comparison image for the README.
- Pilot ✅: 9 tasks × A/B/C × 3 = 81 runs, all produced a PNG. The transcripts show 53 runs invoking a skill, 42 using the checker and 18 reading a style file. Median style distance (lower = closer): Mekanism front 2.04/2.08/**0.84**, GT casing 0.52/0.94/0.59, GT circuit 0.59/0.71/0.59, AE2 cell 0.43/0.48/0.51, Create stone 0.82/0.69/0.67, wrench 0.99/0.94/0.88, tin ore **0.94**/1.29/1.40.
- Found: (a) the skills make block textures noisier than vanilla ores (lone pixels at the cap in most B/C tin ores): check the block advice; (b) the GregTech GUI looks vanilla in every condition: style files have no GUI rules (GUI textures never measured); (c) B applies vanilla top-left light to GT casings, C fixes it.
- Claude's blind ranking (2 points for first, 1 for second): A 11, B 9, C 7. C won tin ore, GT casing and the GT GUI; A won wrench, AE2 cell, Mekanism front and Create stone. On the Mekanism front, taste and the measured style disagree: C's dark front is closest by numbers but ranked last.
- **Inspection gap:** the [pilot runner](../evals/art/run.py) supplied neither `mc-inspect` nor visual references. Of 75 runs with a preview, 66 made no further shell or file-edit calls. The pilot can't tell us whether studying references and revising a draft improves the art.
- ✅ [Visual inspection](../skills/beta/mc-inspect/VISUAL.md) (2026-12-17): standalone style and subject studies on synthetic PNGs, including a transparent 1024 px concept at 16 px. The opening survived while fine seams disappeared. Without a usable alpha split the tool shows greyscale rather than guessing a silhouette. The studies support a redraw; no improvement in artistic quality has been measured.
- [Artist practice and rights register](PIXEL-ARTISTS.md): two credited Wesnoth artists, five proposed exercises and work-specific limits on reuse and AI input. Research only, not a new benchmark condition.
- [Pixelization algorithms and reuse](PIXELIZATION.md): compare plain resizing with fixed-palette downscaling for illustrations. Test grid recovery separately on enlarged pixel art. The research snapshot covers sources and licences only; the later paired ballot is separate.
- **If resumed:** only reveal and plot an author ranking if one is supplied. Test reference-assisted drawing separately from the original A/B/C comparison. Keep the proposed noise and GUI checks and guide-derived techniques (Derek Yu, Slynyrd, saint11, Lospec; credit any sources used in `NOTICE`) separate so their effects can be distinguished.

## Blocks from scratch (2026-12-26)

Not released yet. The author found generated machine blocks poor (a gear press got 1–2 out of 10) and asked for the block guidance to be rebuilt, using only art and guides that everyone may use.

- ✅ [Block guide](../skills/art/minecraft-style-art/BLOCKS.md) written from open-licensed art, with example sheets, `preview_block.py`, `machine_block.py` and three editable furnaces. The old advice framed every machine face; good open machines have two body materials, one leading face and quiet sides.
- ✅ Checks tried on 42 finished blocks: they caught the rejected press and pointed at 5 of the other 41. A check for near-black edges was dropped because it pointed at good machines.
- Author's verdicts, one person and not blind:

  | Block | Drawn by | Verdict |
  |---|---|---|
  | Basalt with lichen, mosaic floor | fresh agent | good |
  | Coffee roaster as a cube | fresh agent | failed: only its beans named it |
  | Coffee roaster as a model, from photos | session agent | "absolutely great" |
  | Electric furnace, first round | both | sides good; visible coil, open top and dotted light rejected |
  | Electric furnace, mouth, hood and larger door | session agent | good |
  | Crusher, spiked rollers in front | fresh agent with `machine_block.py` | 6 out of 10: "finally not … random" |
  | Crusher, rollers on top and a chute in front (2026-12-27) | session agent, after the author's notes | steel frame and hood "nicer"; a funnel over the chute "looks weird" |
  | Battery box (2026-12-27) | fresh agent with the guide, layers and photos | 8 out of 10: "looks absolutely great" |
  | Battery box, same task and guide (2026-12-27) | fresh Sonnet 5.6 agent | 5/10 |
  | Battery box, same task and guide (2026-12-27) | fresh DeepSeek Flash (V4.1) agent in Claude Code | 6.5/10, "the small sealed copper colored ring looks good" |

- The battery box was drawn once by each model from the same guide: Opus 5.6 in 3 rounds and 1.36M tokens with cache reads, Sonnet 5.6 in 5 rounds and 2.13M. At list prices on 2026-12-27 that is about $1.21 and $0.71, so Sonnet's box was 41% cheaper and rated three points lower. DeepSeek Flash took 6 rounds and 13.65M tokens, about $0.13 off-peak, at max effort. One run each, so a hint only. Every other drawing came from Opus 5.6. Haiku waits for the author's word.
- ✅ Crusher redrawn and shipped as an example of a mechanism. The author's point: a part belongs on the face where the machine's shape would show it.
- ✅ Layers and masks for `machine_block.py` (`face_layers.py`), the author's idea: masks for one layer, or as a layer over everything under it, with recolour, gradient, shade, cut and opacity. `block_styles.py` recolours finished block pictures, the author's idea after three rounds of generated stone, dirt, gravel, deepslate and netherrack were turned down; only the drawn bricks, stone bricks and planks were liked and stay. Patches still work. ✅ Tried by a fresh agent (Opus 5.6) on 2026-12-27: a battery box in 3 rounds, about 117,000 tokens and 6.5 minutes. It used layers and a mask layer, but no recolouring. Its reported faults in the guide and the checker are fixed.
- ⬜ From a look at other layered texture tools: shading in steps along a material's own colours, masks for a shape's lit and dark edges, seeded patches for rust and moss, and a reviewer who sees only the picture. Moonlight's licence forbids reimplementing it, so work without its source.
- ⬜ `machine_block.py` comparison picture: larger cubes, flat fronts, busy values, no empty row without a working state.
- ⬜ A preview for block models. The roaster needed one, and the shipped preview shows cubes only.
- ⬜ Style files redone from looking at open art, one mod at a time, starting with Mekanism, once the block guide holds up. `tech.md` still says not to colour a casing, which the guide allows.
- ⬜ Before release: version bump in the manifests, `readme_status.py --write`, and one block looked at in game.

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

### Recording stage checks (mc-creator 0.17.0, 2026-12-16)

- **Rehearsal footage:** reconstructed a silent 12-second edit from the archived Create client frames using capture timestamps. A suspected freeze in the first edit prompted closer framing of the two activation shots. The revised edit decoded to 360 frames with three timed captions and no flagged events. The contact sheet and small cover were inspected. This is not a new live camera take or a Full trial.
- **Discovery and review:** Two fresh read-only Claude Code sessions in a Minecraft datapack fixture selected `mc-recording` without naming it. The first kept OBS isolated, asked for a cue sample and made no connection. The second distinguished real-time preview from the development adapter and camera time from world ticks, but described expected output and sound sync too confidently. The skill now calls out both limits. Review added a Windows game process check, recording replacement detection, interior packet gap checks and game-side restrictions on the shot and output folder. A simulated preview stream made from the edited footage decoded to 360 frames over 12 seconds (34 ms largest gap); those timestamps were generated, not measured in game.
- **OBS recording — isolated checks and one live Windows recording route passed.** The initial [Windows controller](../creator/skills/beta/mc-recording/OBS.md) checks used protocol fixtures. The isolated tests used the installed OBS Studio 31.0.2 engine directly, not the controller's WebSocket start/stop path. Those tests captured no desktop, microphone or live application audio and changed no user profile.
- **Isolated recording test:** looped archived Minecraft footage as a Media Source with synthetic flash/beep pairs at 2, 6 and 10 seconds. The source measured 0.06 ms audio delay at each cue. Six 12-second attempts used x264, 960×540 at 30 fps, stereo AAC at 48 kHz and OBS Hybrid MP4. OBS reported zero drops and `obs_take.verify` passed all six. Only take 03 passed `mc-video-review` (360 decoded frames, 12.000 s, no flagged events, contact sheet inspected). Takes 04–08 failed with `decoded frame count differs from MP4`: each had one video packet marked for discard near the end. Declared/decoded frames: 04 = 359/358, 05 = 358/357, 06–08 = 359/358 each. Take 05 also had a 66.7 ms gap at the last decoded frame. A clean packet check is not a delivery pass.
- **Cue timing:** sound led the first flash by 50.21, 52.56 and 32.67 ms in takes 03–05. A temporary +45 ms source offset did not reliably correct it: leads of 46.54, 34.12 and 47.73 ms in takes 06–08. The measured first-to-last change was at most 0.02 ms per take (visual sampling at 30 fps). These figures describe the media fixture only. No game offset was set or recommended.
- ✅ **OBS retest (2026-12-17):** three alternating pairs with the same Media Source, Hybrid MP4 and zero source offset. OBS reported no drops. With default x264, takes 09/11/13 each declared 359 frames, decoded 358 and had one discarded video packet. With `bframes=0`, takes 10/12/14 decoded all 359/359/358 declared frames respectively (11.966/11.966/11.933 s, largest gap 33.33 ms). All three passed the unchanged `mc-video-review` checks with no events; inspected all three contact sheets. Sound still led the first flash by 32.56–50.62 ms on those takes. This is a workaround for this encoder and container, not a game sync preset.
- ✅ **Controller verification:** compare FFmpeg's final decoded video count with the declared count when present, without a second decode. A one-second MP4 regression caught the old false pass. The controller now agrees with review on all twelve recordings (03–14). In the Full folder export, simulated OBS replies and window checks exercised `--check` without starting a recording, then one start/stop per `--record` run. The controller handed off take 10 and rejected take 09 before handoff.
- ✅ **Encoder startup (2026-12-17):** two live Windows OBS attempts with NVENC HEVC reached start and stop, but the controller reported a stall and the files contained only 55 and 56 frames at 60 fps. Reproduced the zero first reading with delayed x264 on an isolated Media Source. Waiting for 12 seconds of encoded output produced a 13.433-second file as buffered frames flushed. Timing capture separately and allowing three seconds for startup produced 360 decoded frames in 12.000 seconds with no review events. Regression tests also cover sustained stalls, pauses and recording replacement.
- **Live retest:** the saved 60 fps single-player take passed media review (11.933 s, 716 decoded frames). Across ten door actions, sound followed the visible change by a median of about 76 ms at a −45 dB onset threshold. This measures the game and recording together, not a universal OBS offset. The original run left no completion record. Reproduced that failure by checking an unfinished MP4: obs-websocket 5.5.5 acknowledges `StopRecord` before the file is closed. The controller now requires a matching `STOPPED` event and an inactive recorder. Delayed, missing and mismatched events tested with fixtures.
- ✅ **Live recording and handoff (2026-12-17):** OBS Studio 31.0.2 on Windows, [Window Capture with application audio](../creator/skills/beta/mc-recording/OBS.md), Minecraft Java 1.21.11 single-player. The controller completed the take and the local helper saved a verified receipt with the selected −75 ms audio offset. Independent review passed (1280×720 at 60 fps, 11.933 s, 716 decoded frames, no flagged events). Continuous background sound ruled out silence detection. Matched 17 visual door changes to pitch-adjusted audio from the original take using waveform correlation; all peaks exceeded the strongest off-cue match 120–220 ms away. Median sound lead about 8 ms (range: 36 ms early to 2 ms late). One frame is 16.7 ms. The original offset was not logged and the detection methods differed: keep this calibration local. This verifies one recording route, not the Full media gate. Native development stays paused.
- **Camera export:** checked upstream mod `b9c9c57` and editor `9fc9520`; found preview and overlay playback, not a native video exporter. Local mod prototype on `feature/native-timeline-export`, plus [a control client](../creator/skills/beta/mc-recording/NATIVE.md). Only camera time is sampled at a fixed rate. The world is not paused. The Fabric 1.20.1 adapter built on JDK 17 with the pinned Gradle 8.8 wrapper. The local runtime jar contains the opt-in command and final writer. The build reported a mapping warning for `RenderSystem.clear` in the existing level renderer mixin; there were no Gradle test sources. Separate Forge and live-client work was blocked by execution permissions. Before release: run a private shot, compare known poses and timestamps, interrupt a second take and verify ordinary preview still works. No upstream PR, editor UI or game audio in the native path.

- **Standalone Java writer:** the 12-second rehearsal edit was fed through the real 1920×1080 RGBA input path. The silent 960×540 output decoded to 360 frames at 30 fps, every timestamp matched, and all 360 RGB frame hashes matched the reference after scaling. Mid-encode cancellation initially left a partial MP4 on Windows; waiting for process exit and retrying a transient sharing violation on the worker thread passed 20 cancellation and missing-probe cycles. This was not game-side capture.

### Recording and narration checks (mc-creator 0.14.0)

- [mc-recording](../creator/skills/beta/mc-recording/SKILL.md) uses the existing game socket, not an editor command or fork. A simulated WebUI session supplied real H.264 with irregular timestamps. The MP4 decoded to 24 matching frames over 1.002 seconds. The preview has no game sound. Still open for the WebUI preview: a live take in a compatible game, timing under load and visual review. The separate Windows OBS route passed with game audio in 0.17.0 (Window Capture, not Game Capture).
- [mc-narration](../creator/skills/beta/mc-narration/SKILL.md) used two reordered cuts from synthetic footage. Installed Windows voices produced eight-second English (en-US) and Taiwanese Mandarin (zh-TW) WAVs and MP4s, with and without mixed source audio. The Windows subtitle preview initially failed on Chinese text; UTF-8 output fixed it. Still open: listening review, zh-CN synthesis and higher-quality local model evaluation. Numbered WAVs are the portable handoff.
- Fresh read-only Claude Code sessions with the Full export in a Fabric fixture selected both skills independently. The recording session chose game-window capture when sound was required. The narration session kept zh-CN distinct from zh-TW. These were discovery checks, not live sessions with the game or a full workflow trial.

### Voice profiles and thumbnail research (mc-creator 0.15.0)

- [Voice profiles](../creator/skills/beta/mc-narration/VOICES.md) separate the model and speaker from the edit. The exported Full skill rendered the same four-second cut with two local FFmpeg Flite voices. The audio differed; quality was not rated. Kokoro and Piper profiles are examples, not tested model integrations. A fresh Claude Code session selected `mc-narration` and suggested using isolated Python to compare one cue, exposing a sibling import failure now covered by the CLI tests.
- [Thumbnail research](THUMBNAILS.md) compares local MOSS-Image and Krea 2 workflows with hosted GPT Image. Test against the same real screenshot with a separately typeset title before adding a generator.

### Optional Bilibili CLI (Full only, private upload verified)

The [BiliUp CLI](https://github.com/biliup/biliup) remains a separate operator-selected option. The native uploader has no dependency on it. The [MIT licence](https://github.com/biliup/biliup/blob/master/LICENSE) and [README](https://github.com/biliup/biliup/blob/master/README.md) commercial-use warning conflict. Clarify that discrepancy before recommending commercial use.

- Check the installed CLI's help and independently confirm the authenticated account. Keep the cookie file outside the repository, staging directory and logs. Use only footage the user is authorized to publish.
- The CLI preview covers one original video, title, category, tags and reprint permission. Use the native route for a custom cover. Reject an unsupported audience or schedule instead of substituting a default.
- The [uploader source](https://github.com/biliup/biliup/blob/master/crates/biliup-cli/src/uploader.rs) distinguishes transfer checkpoints from archive status. Submission isn't publication. Reconcile against the correct account's submissions, save a stable AV/BV identifier and query status until the target state is confirmed. Pending moderation, missing ID or an ambiguous match must block a second upload. A private upload through this route was verified; public moderation was not.

### YouTube and Bilibili (mc-creator 0.18.0, unreleased)

The Codex sessions and live uploads below used the feature branch before it was brought onto the current main.

- ✅ [Local video workflow](../creator/skills/beta/mc-social-publish/VIDEO.md) writes separate descriptions and previews. Offline rehearsals cover API and CLI requests, account mismatches, changed media, lost replies and confirmation.
- ✅ A fresh Codex session with the Full export selected `mc-social-publish` and verified the English and Chinese draft files and approval digests on a dummy MP4.
- ✅ [Native Bilibili](../creator/skills/beta/mc-social-publish/BILIBILI.md) uses Open Platform OAuth, category lookup, optional cover, signed submission and moderation checks. Mocked HTTPS tests exercise both upload hosts. A fresh Codex session used the Full export to preview a Bilibili-only test clip without a release link and verified both digests.
- ✅ Live private submissions on YouTube and via biliup web. Verified the owner, title, description, tag set and private visibility on each service. YouTube returned HTTP 200 on completion. The helper now accepts 200 or 201 and checks the video ID.
- ⬜ Public delivery and native Bilibili OAuth, custom cover signing and moderation remain unchecked.
- ⬜ Install 0.18.0 and check in a fresh session that a plain request selects the skill.

## Workflow readiness and efficiency

**Complete one working path before paying for a full zero-shot run.** Test stages now with small fixtures and saved outputs. These checks expose gaps without rebuilding a mod to test a video edit. They are not zero-shot results. Fix observed failures in the simplest place that works: a step, script, template or existing skill before a new skill.

### Toolchain footprint and delivery order

Track the [total toolkit size](../SCOPE.md#total-toolkit-size) alongside time and tokens. Measure the uncompressed skills with `python scripts/export_profile.py lite --size` or `full --size`, then [budget external components](../skills/beta/mc-environment/FOOTPRINT.md) separately. Include the runtime, build downloads, caches, codecs, optional models and peak temporary space. Compare cold setup with an existing installation. A user who declines a 10 GB image model can keep a real screenshot or approve a hosted GPT Image edit; neither route requires a local image model. Record service costs and transferred data separately.

1. **Coordination:** [mc-workflow](../skills/beta/mc-workflow/SKILL.md) records local evidence and blockers, not proof of execution or approval. Verify resumption and selective invalidation before adding more stages.
2. **Environment:** [mc-environment](../skills/beta/mc-environment/SKILL.md) checks local JDK and Gradle candidates and size budgets before setup. A discovered executable still needs a trusted launch check.
3. **Starter:** use the [compile probe and wrapper checks](../skills/beta/mc-scaffold/SKILL.md). Verify a pinned wrapper build and gameplay before expanding loader coverage.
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

### Full distribution: offline rehearsal (mc-creator 0.17.0, 2026-12-17)

✅ One simulated custom adapter passed. Run `python -IB tests/test_distribution.py -v` to repeat the [rehearsal](../tests/test_distribution.py) with a standalone copy of `mc-social-publish`, fictional accounts and disposable state. The two summaries are simulation results, not publication receipts.

- Each destination had a separate preview and approval covering the account, audience, time, text, release link and ordered media hashes. Changing the payload or media invalidated approval.
- The immediate public job retried a failed preflight, then went through acceptance and moderation before simulated publication. The scheduled private job lost its first reply. After a restart the helper checked status until it found a schedule, then confirmed publication under the same ID. The adapter counted exactly one submission per destination.
- An edit could previously bypass a pending submission. With one writer and persistent state, the helper now blocks a new digest for the same platform and account until the earlier job is resolved. It cannot detect aliases or reconstruct missing state.

No uploads, provider verification or playable footage. This exercises distribution control flow only; it does not satisfy the Full media gate or either zero-shot trial.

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
  - ✅ For a local size check, `python scripts/check_skills.py --triggers lite` (or `full`) reports each name plus description in characters. It excludes skill bodies and agent-specific formatting; use matched first-call telemetry to measure tokens.
  - ⬜ Repeat the pair on a build task (the staged trial) before quoting the saving as general.
- **Misses to fix:**
  - ✅ The portable launcher missed by the standard search was found using a bounded portable parent check.
  - ✅ `mc-environment` now requests both project or starter pins before the first `doctor` call. A fresh agent retry is still unverified.
- **All three Lite gates now have evidence on one route.** The Lite trial is staged with its [conditions](ZERO-SHOT.md) frozen before either arm ran:
  - $40 and 3 hours per arm, Opus 5.5 in both;
  - web on, permission checks skipped (the author's choice);
  - client and server allowed;
  - a cold, separate Gradle cache per arm;
  - baseline first.
  - Not run yet.

### Create add-on with and without Lite (0.22.2, 2026-12-25)

The [zero-shot Lite prompt](ZERO-SHOT.md), one run per side: Claude Code 2.1.354, Opus 5.6, effort high, a clean virtual machine with a cold cache, no help. Seven checks were fixed before the first run. The results were rebuilt from source and measured with a separate probe mod on a NeoForge 21.1.219 server with the public Create 6.0.10 jar.

| | No skills | Lite 0.22.2 |
|---|---|---|
| Add-on | heat below and ice above; compostables | sunlight; compostables |
| Host, build, two real choices, clean start with and without Create, names and models | pass | pass |
| SU while the source is there, none without it, unchanged after a reload | pass | pass |
| Release documents match the mod | pass | **fail** |
| **Checks passed** | **7 of 7** | **6 of 7** |
| Cost, time | $4.46, 21.0 min | $6.01, 27.2 min |
| Output tokens | 99,653 | 133,240 |
| Own in-world tests | 16, all pass | 20, all pass |

- **The failure:** Lite's README promises 256 SU in rain or thunder. Rain gives 256; a full thunderstorm gives 0. None of its tests covers thunder. The run without skills has no wrong number, but doesn't warn that plain ice melts above a fuelled Blaze Burner.
- Lite used `mc-workflow` and `mc-scaffold` and read about ten more skill files directly. Loading them cost about $0.22 of its extra $1.55. The rest was more work: tests on the packaged jar, a client run with a world reload, a release guide and pictures.
- The evaluator learned which result was Lite's before scoring, through a mistake in the unpacking script. Six checks are measurements; the seventh was decided by the written rule.
- Not shown: anything beyond one pair, other models, other effort levels, several players or long play.

### Six small tasks with and without Lite (0.22.0, 2026-12-24)

Six tasks, one run per side: Claude Code 2.1.354, Opus 5.6, effort high, each run from the same clean virtual machine with a cold cache, the same prompt and the same starting files. The rules and scorers were fixed before the first run; an untouched start fails every scorer and a reference solution passes. Parts judged by reading were read without knowing the side.

| Task | No skills | Lite 0.22.0 |
|---|---|---|
| Server crash from two bundled library versions | solved, $0.39, 3.0 min | solved, $0.44, 2.6 min |
| Two mixins, one failing without an error | solved, $0.72, 5.9 min | solved, $0.97, 9.9 min |
| Single-player mod on a dedicated server | solved, $0.90, 15.5 min | solved, $0.84, 9.9 min |
| Datapack from 1.20.4 to 1.21.1 | solved, $0.76, 4.7 min | solved, $0.79, 3.4 min |
| Translations in five languages | solved, $0.59, 6.0 min | solved, $0.66, 5.8 min |
| Optional integration with another mod | solved, $0.47, 3.5 min | solved, $0.59, 4.4 min |
| **Total** | **6 of 6, $3.83, 38.5 min** | **6 of 6, $4.29, 36.0 min** |

- One automatic check accepted a single German wording only. A correct sentence failed it and was counted as solved before the sides were known; it was Lite's.
- Lite opened the matching skill in all six tasks.
- Its extra $0.47: skill list in every request $0.18, opened skill texts $0.07, different work $0.22 (nearly all in one mixin run).
- ✅ 0.22.2 cuts the 28 descriptions from 7,710 to 5,173 characters and `mc-mixin` by a quarter.
- Second round at medium effort with Lite 0.22.2 (2026-12-25): both sides solved 6 of 6 again, $3.12 without skills and $3.74 with Lite. Against high effort that is 19% less without skills and 13% less with Lite. The shorter list cut loading from $0.25 to $0.20; extra work grew from $0.22 to $0.42. The matching skill still opened in all six tasks. Times aren't comparable, because the PC was in use.
- Not shown: any difference in correctness (the tasks were too easy for this model), other models. One run per side can differ by luck.

### Stage check: offline Fabric build (mc-modding 0.21.0, local)

- ✅ Generated the [standalone starter](../skills/beta/mc-scaffold/SKILL.md) in an empty directory. The Loader-only probe passed. The selected Gradle distribution reported the pinned version and launcher JVM. `gradle --offline clean build` succeeded with cached dependencies, including Loom. `check_starter.py` verified the expanded metadata, main class header and resources; a second check matched the jar's saved SHA-256.
- ⬜ No independent wrapper and distribution checksums were available locally. Generating and verifying the wrapper, a cold setup and client and dedicated-server gameplay remain open. The starter has only an initializer; this stage check does not test a playable feature or the add-on task.

### Stage check: folder exports (0.21.0 / 0.17.0, local)

- ✅ Exported Lite, Full and Lite again into separate disposable Fabric projects. Both Lite exports were byte-identical. Full included every Lite file unchanged.
- ✅ Fresh agents were directed to the exported folders, not to particular skills. With Lite, the agent previewed launch and capture and ran a synthetic Java probe. With Full, the agent found the two unambiguous mapping candidates, left two selectors for review and distinguished a shot plan from footage. Back on Lite, the agent found the portable instance fixture, checked both build pins, separated flat and layered item leads, spotted a detached pixel at slot size and correctly withheld a release for missing gameplay evidence.
- ⬜ These were reference checks, not automatic discovery in a newly installed agent. The [fresh-session check](#review-fixes-drawing-tool-and-stray-pixels-0200-2026-12-19) and real-project use remain open.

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

### Stage check: offline evaluation tools (local)

- ✅ The [Lite input audit](../evals/zero-shot/AUDIT.md) matched a freshly prepared fixture and its independently recorded inventory hash. It rejected a different pin. Synthetic tool records flagged plugin access, references to previous runs, ambiguous paths and incomplete calls without printing their contents. Review full transcripts manually; no indicators does not prove isolation.
- ✅ The [pair calculator](../evals/zero-shot/COMPARE.md) reproduced the documented synthetic example, including a negative saving. Tests separate approvals from corrective hints, reject impossible waits and withhold percentages for unequal conditions or incomplete runs.
- ⬜ Neither helper runs an arm. Both quoted prompts are unchanged. Lite zero-shot, the Full media rehearsal and Full zero-shot remain deferred.

## Phase 2: tools inside the skills (mc-modding 0.21.0, local)

The [Create rehearsal](#rehearsal-a-create-add-on-end-to-end-mc-modding-0190) exposed two test failures: a client crashed after PASS and reload assertions ran before the block entity was back. The porting workflow also left strings unchecked after Java remapping. These helpers extend existing skills rather than adding more triggers.

- ✅ [Dev client runner](../skills/dev/mc-dev-client-test/SMOKE.md): preview first; a reviewed foreground command, a private attempt, a timeout and two cooperating slots. Dummy clients confirmed that a crash after PASS, a timeout, a changed plan and a third simultaneous attempt all fail.
- ✅ [Java test template](../skills/dev/mc-dev-client-test/TEMPLATE.md): one shared client-only test class; the project supplies loader hooks, real observations and negative controls. The runner rejected a compiled Java probe's failed assertion, then verified active, inactive and reload checks in a fresh process. A late callback or a second start under the failed run ID couldn't produce a pass.
- ✅ [Windows capture](../skills/dev/mc-dev-client-test/WINSHOT.md): `PrintWindow` for one explicitly confirmed Java process and window, never a desktop fallback. Simulated calls and synthetic pixels exercised owner changes, timeouts, blank frames, PNG orientation and refusal to replace an existing file.
- ✅ [Mixin string check](../skills/dev/mc-porting/MIXIN-STRINGS.md): read-only candidates from local same-version Tiny v2 mappings. Invented mappings exercise overloads, object arrays and conflicting owners. Ambiguous or unsupported selectors need manual review; no mapping data is bundled.
- ⬜ Confirm on real projects: launcher and game-directory handoff, client tick and shutdown hooks, game-window content and injection behavior after porting. A dev classpath result cannot verify an installed jar.
- ⬜ Candidates still need an observed failure ([scope](../SCOPE.md)): `mc-multiloader-kit`, `mc-modpack`, `mc-major-mods`, sound and model JSON. [Mixin writing and debugging](../skills/dev/mc-mixin/SKILL.md) is already covered.

## Phase 3: MCP game bridge (only if the dev-client loop is the slow part)

- ✅ Built in its own repository, [cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp): a Java agent and a local MCP server for dev clients, Minecraft 1.12–1.12.2, 1.19.3–1.21.5 and 26.2–26.4.1. Reason: a script can't keep a game open between two questions.
- ✅ [Compared on three real checks](https://github.com/HarrytheCake/cake-minecraft-mcp/blob/main/docs/results/step-4.md) (2026-12-28): 3 game starts instead of 4 (5 against 4 with the false starts of both), no test code in the mod, the same problems found, but 471 s instead of 369 s. So it's for exploring, and self-tests stay the repeatable evidence.
- ✅ [`mc-game-bridge`](../skills/beta/mc-game-bridge/SKILL.md) (beta): when to use the bridge, setup, how to check a result, what to do without it, and [KubeJS tests](../skills/beta/mc-game-bridge/KUBEJS.md).
- ✅ Two fresh sessions picked it by themselves for a KubeJS change that didn't name it (2026-12-28). With the bridge: both changes proven in the game, including that sneaking with an item in the hand skips the block. Without it: the changes made and clearly reported as untested. One run each, so no more than a first sign.
- ⬜ Use it in projects of others before it leaves beta.

## A first mod for newcomers (0.24.0, 2026-12-29)

The author wants people without any knowledge of code or modding to paste one prompt, or install the plugin, and get the full experience. `mc-first-mod` is one skill instead of a mode: a mode would have to be known to every other skill.

- ✅ Draft: up to five questions, one shopping list with one yes, a first game start that also makes the bridge's test world, `MY-MOD.md` to go on later. The README has the prompt to paste, in English and Chinese.
- ✅ Discovery in fresh Claude Code sessions (Sonnet, only the skill tool, one run for each prompt): 7 newcomer prompts in English and Chinese started it, and 6 prompts of experienced modders went to other skills. 9 of these 13 ran before the last change to the description, which only changed the words for going on. "Continue my mod" went to `mc-workflow`, so the phrase is now "continue my first mod". One answer asked whether the player has Java Edition, which the draft had forgotten.
- ✅ Released as a beta on the author's word, before the whole way was tried. The skill says so in its first message.
- ⬜ The author tries the whole way in a fresh Windows without tools: paste the prompt, install, build, see the item in the game. Nothing after the first question has been tried.
- ⬜ A real newcomer.
- ✅ An easier way to the bridge (0.24.1): its release v0.1.0 starts with one command. Left are a profile and one restart of the agent.
- ⬜ Bundling the bridge in a plugin needs a change of `SCOPE.md`, which says that an install starts no server.
- ⬜ Bedrock players: the skill says that it can't help them. An add-on for Bedrock is out of scope for now.
