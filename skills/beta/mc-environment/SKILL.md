---
name: mc-environment
description: Check Minecraft build prerequisites, find installed JDKs and cached Gradle distributions, or estimate total download and disk space before setting up a toolchain.
metadata:
  status: beta
---

# Check the build environment and footprint

**Beta:** local file discovery and size estimates only. Uses [OpenJDK](https://jdk.java.net/archive/) release metadata and the [Gradle Wrapper](https://docs.gradle.org/current/userguide/gradle_wrapper.html) distribution layout. The [helper](scripts/environment.py) never runs a project, installs software, reads credentials or connects to a service.

1. **Identify the actual target.** Read the project's agent file, Java toolchain, `gradle.properties` and `gradle/wrapper/gradle-wrapper.properties` or a selected starter's pins. Distinguish the JDK launching Gradle from the compile toolchain. If they differ check both. Prefer the project's trusted wrapper over a new global installation. For a size-only request go to step 3.
2. **Reuse before downloading.** From the skill folder run `python scripts/environment.py doctor --java <major> --gradle <exact-version>`. This looks for matching files in configured homes, PATH, common JDK locations and the wrapper cache. Supply `--jdk <home>` or `--gradle-home <distribution>` to check a specific copy. `--show-paths` is for private local use only. Exit 0 means candidate files exist, not that the launcher works. Exit 1 means unconfirmed, not necessarily uninstalled. Check custom installs and the target platform before recommending a download.
3. **Budget the chosen route.** Use [the footprint check](FOOTPRINT.md) before large setup work. Count shared components once. Compare a no-install alternative, an approved hosted route if available, and the incremental cost of local setup. Treat unknown size as a question, not zero. Do not substitute cloud processing for a disk constraint without permission for the data and cost.
4. **Close the setup gap.** For a missing component give the exact requirement, official source, size, verification method and what the user must accept. Use [JDK archives](https://jdk.java.net/archive/) and [Gradle releases](https://gradle.org/releases/) where applicable. Only install with authorization; verify integrity against the publisher, prefer isolated session settings and keep existing installations. A matching cached distribution can bootstrap a wrapper without a system Gradle install. Recheck with the selected homes.
5. **Verify before handoff.** After reviewing the trusted wrapper and any download it may trigger, run its `--version` and compare the reported Gradle and JVM with the requested pins. For a new project without a wrapper use the selected trusted distribution's `--version`. Report candidate, verified, missing and blocked separately. Keep personal paths and raw environment dumps out of shared evidence.
