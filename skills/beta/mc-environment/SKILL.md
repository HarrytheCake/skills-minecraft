---
name: mc-environment
description: Check Minecraft build prerequisites (installed JDKs, cached Gradle), estimate toolchain downloads and disk space, or search unknown locations for launcher instance folders.
metadata:
  status: beta
---

# Check the build environment and footprint

**Beta:** local file discovery and size estimates only. Uses [OpenJDK](https://jdk.java.net/archive/) release metadata and the [Gradle Wrapper](https://docs.gradle.org/current/userguide/gradle_wrapper.html) distribution layout. The [helper](scripts/environment.py) never runs a project, installs software, reads credentials or connects to a service.

## Find instances (only when needed)

Ask where the launcher stores instances. From this skill folder run `python -I scripts/environment.py find-instances --root <launcher-or-instance>`; repeat `--root` for more locations. Use `--instances-dir <custom-list>` for a relocated MultiMC instance list. If unknown, use `--standard` and, on Windows, `--fixed-drives` for portable launchers at other fixed drive roots. On any OS add `--portable-root <parent>` for a chosen folder or mounted volume. No recursive drive scans.

Review `coverage` and `limits` from the [marker check](scripts/instances.py). Exit 0 means the request ran, not that every instance was found. Report scopes searched, inaccessible, skipped or truncated, and remaining custom locations. Use `--show-paths` only in private. Confirm the intended instance with the user; official launcher roots can serve many installations with different game folders. Stop here for discovery alone.

## Build tools

1. **Identify the actual target.** Read the project's agent file, Java toolchain, `gradle.properties` and `gradle/wrapper/gradle-wrapper.properties` or a selected starter's pins. Distinguish the JDK launching Gradle from the compile toolchain. If they differ check both. Prefer the project's trusted wrapper over a new global installation. For a size-only request go to step 3.
2. **Reuse before downloading.** Before the first call, confirm **both** pins. If either is unknown, ask for the target project or starter; don't infer versions from installed tools. From this skill folder run `python -I scripts/environment.py doctor --java <major> --gradle <exact-version>` using those pins. For an existing build add `--project <project>`; omit a flag only when supplied by literal `java_version`, `gradle_version` or a standard wrapper URL there. Resolve conflicting pins rather than overriding them. For an add-on check the host's supported stack first and add `--require-javap` to find a JDK for signature inspection.

   The helper checks configured homes, PATH, common JDK locations and the wrapper cache. Use `--jdk <home>` or `--gradle-home <distribution>` to restrict the search. `--show-paths` is private. Exit 0 means candidate files exist, not that they run. Exit 1 means unconfirmed, not necessarily uninstalled. Exit 2 means invalid input or a conflict.
3. **Budget the chosen route.** Use [the footprint check](FOOTPRINT.md) before large setup work. Count shared components once. Compare a no-install alternative, an approved hosted route if available, and the incremental cost of local setup. Treat unknown size as a question, not zero. Do not substitute cloud processing for a disk constraint without permission for the data and cost.
4. **Close the setup gap.** For a missing component give the exact requirement, official source, size, verification method and what the user must accept. Use [JDK archives](https://jdk.java.net/archive/) and [Gradle releases](https://gradle.org/releases/) where applicable. Only install with authorization; verify integrity against the publisher, prefer isolated session settings and keep existing installations. A matching cached distribution can bootstrap a wrapper without a system Gradle install. Recheck with the selected homes.
5. **Verify before handoff.** After reviewing the trusted wrapper and any download it may trigger, run its `--version` and compare the reported Gradle and JVM with the requested pins. For a new project without a wrapper use the selected trusted distribution's `--version`. Recheck with `--version-report <saved-output.txt>` and `--launcher-java <major>` if the launcher uses another JDK. Require `version_report_match` from a fresh run; this compares text only, so the helper leaves `launcher_verified` false. Report candidate, verified, missing and blocked separately. Keep personal paths and raw environment dumps out of shared evidence.
