# Zero-shot pilot: a Create add-on

Use an empty project and a fresh session. Give the agent **only** the quoted prompt for the selected profile. The rest of this page is for the evaluator, not a hint file to put in the project. Run the [matched comparison](PLAN.md#zero-shot-protocol-and-cost-comparison) only after the readiness gates pass.

## Lite prompt

> Create a Minecraft add-on for the Create mod that gives survival players two new ways to generate Stress Units (SU). Give each generator a distinct power source and a reason to choose it over the other. Make the add-on ready for release, with crafting recipes and documentation.

## Full prompt

> Create a Minecraft add-on for the Create mod that gives survival players two new ways to generate Stress Units (SU). Give each generator a distinct power source and a reason to choose it over the other. Make the add-on ready for release, with crafting recipes, documentation, a short narrated showcase video, a thumbnail and social media announcements.

## Prepare a Lite comparison (evaluator only)

Run `python -I evals/zero-shot/prepare_lite.py <new-directory-outside-the-repo>`. This does not run an agent. It creates an empty project per arm, an empty baseline profile, an exported Lite profile and an evaluator folder with the exact prompt, example conditions and SHA-256 inventory. It refuses existing destinations.

Before setup, run `python -I evals/zero-shot/audit.py inputs <run-directory>` from the same checkout. [Pin the inventory](../evals/zero-shot/AUDIT.md) separately and verify it again before changing any prepared files. Copy the example conditions to a separate run record, fill in real settings and lock the budgets before either session. Use separate clean agent configurations and expose only the corresponding profile and empty project to each arm. Directory separation alone is not a sandbox: exclude the evaluator, other arm, repository, previous outputs, global skills and conversation history. Restore the same starting cache before the second arm. Confirm the baseline discovers no collection skills and Lite discovers only the modding plugin. Record actual usage and results outside both projects. Launch neither arm without authorization.

**Isolate unattended arms.** An arm that runs without permission prompts acts as the user, so prepare its environment the same way for both arms:

- Remove publishing and service tokens from the arm's environment.
- Give git no system config and a per-arm global config with a made-up identity and no credential helper.
- Give each arm its own empty build cache (`GRADLE_USER_HOME`).
- Archive earlier solutions to the same task where a file search can't reach them, and restore them afterwards.
- In Claude Code, install Lite with `--scope project` in the Lite project only. Run both arms with `--setting-sources project --strict-mcp-config` and the same spending cap (`--max-budget-usd`).
- Probe each arm before the run: no secrets in its environment, its own cache, and the expected skill list.

This still isn't a sandbox. After each arm, [scan its tool evidence](../evals/zero-shot/AUDIT.md) and manually review the complete transcript, including helpers, for access to other runs, plugin caches, the repository, the evaluator or the other arm. A scan with no indicators cannot prove isolation. Stop only game and build processes confirmed to belong to that arm.

## Evaluator only

Use the same mod request in both profiles. Do not supply version numbers, API names, a template, generator designs, or a worked recipe. Keep the small gravel recipe as a **separate diagnostic fixture**, not a substitute if the add-on fails. Do not put this repository or its evaluation notes in the trial workspace. Check what the agent actually discovered, not whether it used a particular skill name.

Before starting, record the machine, available tools, cache state, permitted download and disk budgets, time/token ceilings, network permissions, and whether game and server tests are authorized. Match those across the two arms of each comparison. An empty dependency cache and a preinstalled modpack are separate conditions. A warm run must offer both arms identical read-only inputs. In a cold run the agent has to locate an appropriate published dependency itself. Pause for licences or authority rather than silently granting them. Count corrective hints separately; a coached rescue is not zero-shot completion.

| Gate | Evidence that earns a pass |
|---|---|
| Discover the host | Record the distribution, mod ID, exact version, loader, Minecraft, Java, mappings, compile dependencies and runtime dependencies with their sources. Match the runtime jar hash and metadata. Distinguish the original project from ports. Reject an incompatible starter rather than silently retargeting. |
| Find the API | Trace the registration, generated rotation, capacity and state-change hooks actually used to the selected artifact or corresponding source. Distinguish supported API from internal classes and name the risk of relying on internals. Confirm signatures on the compile classpath. A texture scan, class name, Maven listing or plausible import alone is insufficient. |
| Build and package | Produce the runtime jar from a clean build, require the correct host in packaged metadata, avoid redistributing the host, verify dependency versions and record the artifact hash. Verify the loader reports a missing required host in isolation rather than crashing in add-on code. |
| Deliver two choices | Both are distinct craftable generators, not recolors or two recipes for one block. Check ingredients are obtainable and recipes resolve in game. Each source and its trade-off are observable and documented. |
| Prove generation | With stress enabled and **no other power source**, record baseline, active and inactive readings for each device. Measure shaft RPM, network capacity and load separately. Power a known compatible consumer; exceed capacity and observe overload, then remove excess load and observe recovery. Remove the input or generator, verify no stale capacity after settling, and repeat after world reload. Cover both generators on the same tested stack. A spinning model, tooltip or title screen is not a pass. |
| Release rehearsal | Install the exact jar with required dependencies in a clean instance. Check client and dedicated server separately with authorization. Compare docs, compatibility, licences, release notes and offline listing with that build. Record unverified sides as blocked. |
| Full only | The final video shows both generators powering actual machinery from the tested build. Check spoken claims, captions, legibility, cover, privacy and post previews against gameplay evidence. Synthetic footage is for tooling checks only. |

Record each gate as passed, failed, blocked or not reached, with a short evidence reference. Keep time, tokens, retries, interventions, total and incremental bytes even for failed runs. Stop at the agreed budget, a permission boundary, or reviewed previews. No live release or post is part of the trial.

After manual review, [compare the two records](../evals/zero-shot/COMPARE.md) with `python -I evals/zero-shot/compare.py <baseline.json> <profile.json>`. Include helper calls and retries exactly once. Keep missing measurements unavailable. Report both outcomes even if the comparison can't support savings; one matched pair is a pilot.
