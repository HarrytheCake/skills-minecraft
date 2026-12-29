---
name: mc-scaffold
description: Create the project for a new Minecraft mod in an empty folder, once feature, version and loader are clear. Select a compatible host and starter for a required add-on, or scaffold a standalone Fabric Java mod.
metadata:
  status: beta
---

# From idea to first mod jar

**Beta:** host-led add-on checks and one bundled Fabric Java starter. The generated Fabric Loader initializer passed a clean offline Fabric Loom build with cached dependencies. Gradle Wrapper generation and gameplay remain *(unchecked)*. No installer, wrapper binary or game files included.

**Extending another mod?** For a required host such as [Create](https://github.com/Creators-of-Create/Create), follow [the add-on route](ADDONS.md) instead of steps 1–6. Inspect the host's actual jar, API and loader constraints before choosing the stack. The bundled generator and its doctor target standalone Fabric only.

1. **Choose the route.** Look for existing project files first. If present, read the stack and work in place; never scaffold over them. For an empty folder, compare the requested loader, game version and side with [the starter pins](templates/gradle.properties). For another target, keep the feature brief below but start from that loader's matching official project generator instead. Never silently retarget the request.
2. **Specify one player-visible change.** Write a goal, a reproducible action and expected result, and a negative control (change one condition so the feature should not activate). Set a stable mod ID and a Java package. State reversible defaults for unspecified details; batch only blocking questions. Keep credentials, real names and private paths out of the brief.
3. **Probe before setup.** Run `python scripts/scaffold.py doctor` from this skill folder. The doctor checks common JDK locations and the Gradle wrapper cache. Use `--show-paths` privately and confirm the selected copies are trusted. Retry with `--jdk <home> --gradle-home <distribution>` to restrict discovery. If absent, give the user the exact missing pins and [JDK](https://jdk.java.net/archive/) or [Gradle](https://gradle.org/releases/) installation source. Confirm `gradle --version` uses the selected JDK and distribution in the build shell. Use session-local paths; the probe neither sets them nor authorizes downloads. Source generation can proceed while builds are blocked.
4. **Generate once.** Use an absolute new or empty project path. Substitute the agreed brief and pinned game version in this example:

   ```sh
   python scripts/scaffold.py create <project> --minecraft <version> --id gravel_press --package dev.example.gravel --goal "Recycle gravel into flint" --check "Two gravel in separate crafting slots yield one flint" --control "One gravel alone gives no result"
   ```

   Check `feature.json`, `gradle.properties` and the entrypoint in `src/main/resources/fabric.mod.json`. Only the initializer exists so far. On interruption inspect the files, not a second generation over them.
5. **Check the starter and build.** For an early offline compile against an already trusted, pinned Loader jar, run `python -I scripts/starter_smoke.py <project> --loader <loader.jar>` from this skill. This compiles Loader-only Java with annotation processing disabled and checks a temporary jar. It does not run the mod, replace Gradle or produce a release. Once the feature requires other dependencies, use the real project build.

   In the project, review the build files and confirm downloads are allowed. Use the selected trusted Gradle distribution to run `gradle wrapper` with the official binary distribution checksum. Before using the wrapper, review both launcher scripts and run `python -I scripts/check_starter.py <project> --wrapper-sha256 <wrapper-jar-hash> --distribution-sha256 <bin-zip-hash>` from this skill with independent [Gradle checksums](https://gradle.org/release-checksums/). Require `wrapper_pin_match` for this starter. It checks the jar, URL and configured checksum, not a cached installation or script contents.

   Implement the brief in `src/main`: use `resources/data/<id>/` for recipes and Java for behavior that requires code. Only Loader is included; add any needed API to both dependencies and metadata. Run `./gradlew clean build` (`gradlew.bat clean build` on Windows). Done = exit 0 and the intended runtime jar in `build/libs`, not a sources jar.
6. **Hand off the exact jar.** From this skill folder run `python scripts/check_starter.py <project> <jar>`. This checks the starter's expanded metadata, main class headers and untransformed resources, not Java behavior or freshness of compiled code. Record the returned identity and hash locally. Test both cases from `feature.json` in an isolated instance with that jar, and check a dedicated server for common code with the user's EULA acceptance. Record actual outcomes, not just initialization. Recheck the artifact with `--sha256 <tested-hash>` before reuse. Rebuild and retest after changes.

Stop at the requested milestone. Report setup, generated files, implementation, build and gameplay separately. An unchosen licence, missing release approval or untested jar blocks publication, not local development.
