# Start from the required host

A required add-on inherits its supported targets from the host, **not** from this skill's Fabric starter. For example, [Create](https://github.com/Creators-of-Create/Create) and [Create Fabric](https://github.com/Fabricators-of-Create/Create) are separate distributions. Use the selected project's current setup instructions and matching sources. Never assume coordinates or API names transfer between them.

1. **Choose one supported intersection.** Respect explicit user pins. Otherwise prefer a maintained release with a matching development template and an available test runtime. Inspect the actual host jar and its dependencies first. Record exact game, loader and host versions, mappings, JDK and Gradle, and the source for each. If no compatible target exists, report the conflict before generating files.
2. **Check the proposed target.** Compare the host descriptor with the selected versions using [the offline checker](scripts/check_addon.py) from this skill folder:

   ```sh
   python -I scripts/check_addon.py --host-id <id> --host-report <host.json> --host-jar <host.jar> --loader <loader> --loader-version <exact> --minecraft <exact>
   ```

   Use `mc-inspect` if installed: select its single-jar API route, not a pack inventory. Otherwise transcribe the [report fields](#report-fields) from the jar. Add `--require-class <fully.qualified.Name>` for each declaration relied on. Require exit 0 and `host-target-match` or resolve unsupported metadata manually. This checks supplied facts and bytes, not report authenticity, published availability or transitive dependencies.
3. **Scaffold from a reviewed template.** Use the host's matching add-on template or the matching loader's starter in a new empty project. Check licence and provenance, review scripts, plugins, repositories and both wrapper checksums before running anything. Replace example IDs, package, entrypoint, assets and tests. Keep an independent namespace. Record a goal, action, expected result and negative control for **each** feature. Confirm the loader's actual run tasks and Java toolchain. Do not use the bundled Loader-only probe on this route.
4. **Prove the API before expanding.** Pin compile coordinates from the host's setup guide and repository. Distinguish the development artifact and mappings from the installed runtime jar; verify required libraries on both classpaths, including ones embedded only in the runtime. Declare the host as required in mod metadata, not bundled. Compile a minimal registration using a verified signature first. On missing symbols compare dependency resolution, classifier, namespace and version before changing code. Prefer supported extension points; isolate any unavoidable implementation dependency and test the exact version.
5. **Build and recheck.** Run the reviewed clean build and tests. Inspect the resulting runtime jar. Repeat step 2 with `--addon-id <new-id> --addon-jar <runtime.jar> --addon-report <addon.json>`. Require `addon-metadata-match` or a documented manual comparison. Check the host was not shaded or nested. Record the runtime and host hashes, then verify each case and control in a clean client and permitted dedicated server. An installed host, compile or matching metadata alone cannot pass gameplay.

## Report fields

A report is a JSON object with `id`, resolved `version`, `loader` (`fabric`, `forge`, `neoforge`), `sha256` (lowercase digest of those bytes) and `dependencies` keyed by mod ID. Each dependency records `kind`, `range` (the raw version constraint) and `side`. Common dependencies require `kind: "required"` and `side: "BOTH"`. Include `minecraft`, the loader (`fabricloader` for Fabric), and the host on the add-on. Optional `signatures` maps class names to nonempty declaration lists.

The helper covers common-side add-ons, exact numeric game/loader targets, Fabric exact/`>=` constraints and simple FML exact brackets or numeric intervals with a lower bound. For custom qualifiers, unions, side-specific hosts and unsupported forms, compare using the target loader's own rules and test in game. Don't broaden a range to make a check pass.
