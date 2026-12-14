---
name: mc-mod-compat
description: Check required host dependencies for a Minecraft add-on or implement optional integrations. Diagnose missing or updated mods, plugin entrypoints, dependency packaging and unsafe optional class loading.
---

# Compatibility with other mods

**The official docs are the source** for metadata fields: [Fabric `fabric.mod.json`](https://wiki.fabricmc.net/documentation:fabric_mod_json_spec) (`depends`, `recommends`, `suggests`, `breaks`, `conflicts`), [NeoForge mod files](https://docs.neoforged.net/docs/gettingstarted/modfiles) (`[[dependencies.<modid>]]` with `type`, `versionRange`, `ordering`, `side`). Each integration's own docs cover its API. [`scripts/compat_check.py`](scripts/compat_check.py) checks a built jar against a mods folder.

## Steps

1. **List the integrations.** For each other mod, write down:
   - what the integration gives;
   - whether your mod needs it (**required**) or only uses it when present (**optional**), or can't run beside it (**incompatible**);
   - the version range tested.

   Done when the list is in the project's agent file.
2. **Declare each one:**
   - **Fabric:** `depends` (required), `recommends` / `suggests` (optional; launchers show them), `breaks` / `conflicts`.
   - **NeoForge:** `type = "required" | "optional" | "incompatible" | "discouraged"` with a `versionRange`.
   - Declaring an optional mod also lets the loader refuse a version range you know is broken.
3. **Compile against it, don't ship it.** For a required add-on, use the host's documented development artifact and runtime setup, verify exact signatures in the selected release, and declare a required dependency. Check the packaged jar with the host installed and verify a missing host produces a loader dependency message, not a linkage crash. Steps 4–5 and the absent-mod success case in step 6 apply to **optional** integrations. For optional integrations:
   - Use `modCompileOnly` (Loom) / `compileOnly` (ModDevGradle, ForgeGradle), plus `modLocalRuntime` / `localRuntime` to have it in the dev client.
   - Use the mod's API artifact when it publishes one (JEI, REI and EMI do).
   - Put the version in `gradle.properties` next to the others.
4. **Isolate the code:**
   - Put each integration in its own package (`compat/<modid>/`).
   - Touch it only after `FabricLoader.getInstance().isModLoaded(id)` / `ModList.get().isLoaded(id)`, and the class doing that check must not name the other mod's types (no fields, parameters, return types or lambdas of theirs). The JVM can resolve those when it loads the class, which crashes without the mod.
   - Better still, let the other mod call you through its plugin entrypoint (below), which only runs when it's present.
   - Mixins into another mod use `@Pseudo` (`mc-mixin`); a mixin config plugin (`IMixinConfigPlugin.shouldApplyMixin`) can skip mixins whose mod is absent.
5. **Survive their updates:**
   - Wrap integration calls so a missing method degrades the feature with a log line, not a crash.
   - Read their version (`getModContainer(id)` / `ModList.get().getModContainerById(id)`) when behaviour differs between versions.
   - Add a `breaks`/`incompatible` range once a version is known broken.
6. **Check:**
   - Run `python scripts/compat_check.py <your jar> --mods <instance mods folder>`. It finds other mods' classes the jar uses but doesn't declare, and optional mods' classes named in always-loaded classes (main/client entrypoints, the `@Mod` class).
   - Then start the dev client twice: once with each optional mod present, once with none (`mc-dev-client-test`).

   Done = no WARN left unexplained, and both runs loaded and used the feature or skipped it cleanly.

## Plugin entrypoints (seen in published 1.20.4/1.21.1 mods)

| Integration | Fabric (`entrypoints` key in `fabric.mod.json`) | NeoForge |
|---|---|---|
| Config screen | `modmenu` (Mod Menu's `ModMenuApi`) | `IConfigScreenFactory`, registered as an extension point on the mod container |
| JEI | `jei_mod_plugin` | `@JeiPlugin` on an `IModPlugin` |
| REI | `rei_client`, `rei_common` | `@REIPluginClient` / `@REIPluginCommon` |
| EMI | `emi` | `@EmiEntrypoint` |
| Jade | `jade` | `@WailaPlugin` |
| Sodium options | `sodium:config_api_user` (newer Sodium versions) | *(unchecked)* |

Check the integration's docs for the interface each entrypoint implements in your version.

## Rules

- **Test with the renderer mods players use** (Sodium/Embeddium, Iris) when a mod draws anything. They replace vanilla render paths, so a mixin into vanilla rendering may never run under them.
- **Bundling another mod inside yours (jar-in-jar)** makes it required in practice and needs its licence to allow redistribution (`mc-licence-check`).
- **Fix a clash on your side, and report theirs.** A clash with another mod gets a fix in your code, plus a report to that mod with the log. Never ship a patch of their code.
