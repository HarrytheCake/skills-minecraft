---
name: mc-crash-diagnosis
description: Find the cause of a Minecraft crash, mixin failure, mod that won't load, or mod conflict from logs and crash reports, and narrow it down. Use when the game crashes, a mod is missing in game, or a log shows errors.
---

# Diagnosing a crash or load failure

## Steps

1. **Collect the evidence** from the instance or run folder: `crash-reports/crash-*.txt` (newest), `logs/latest.log`, `logs/debug.log` if present, and `hs_err_pid*.log` in the game folder for a JVM crash (native: GPU drivers, out of memory).
2. **Read from the top of the cause chain.** In a crash report, the first "Caused by" from the bottom up that names a mod's package is the lead; the "Suspected Mods" line is a hint, not a verdict. In the log, the first ERROR before the crash matters more than the last.
3. **Match the pattern:**
   - `Mixin apply failed` / `InvalidInjectionException` / `@Shadow field … not located`: a mixin targets code that changed (wrong Minecraft version, another mod's mixin got there first, or a refmap/remap problem). The log line names the mixin config and target.
   - `Incompatible mods found` / `requires … but … is installed` (Fabric) or `Missing or unsupported mandatory dependencies` (NeoForge/Forge): dependency ranges; read the exact message, it lists both sides.
   - `UnsupportedClassVersionError … class file version N`: the mod needs a newer Java (61 = 17, 65 = 21, 69 = 25).
   - `NoSuchMethodError` / `NoClassDefFoundError` naming another mod's class: version mismatch between two mods; find which mod calls which.
   - **Only on a dedicated server:** `Attempted to load class <class> for invalid dist DEDICATED_SERVER` (NeoForge/Forge), `Cannot load class <class> in environment type SERVER` (Fabric), or `NoClassDefFoundError` naming `net/minecraft/client/…`: a mod reaches client code on the server. Either the mod is client-only and belongs off the server (its side metadata or the pack's side flag is wrong), or its code needs a side guard. `mc-sides` covers both. A Fabric log line `… environment disabled: <mods>` isn't an error; it lists mods skipped on purpose.
   - **Forge 1.20.1:** a handler that runs twice, or `… already registered` during `common_setup` with a frame like `<package>.__Loader_register_<Event>.invoke(.dynamic)`: two `@SubscribeEvent` methods share one generated caller. Its name is built from package, *simple* class name, method and event, so nested classes such as `ModelA.Loader` and `ModelB.Loader` in one package collide. The other handler never runs, which can also show as a feature that silently does nothing. Give the nested classes different names, then check the whole mod for the same clash.
   - Renderer crashes with Sodium/Iris/Embeddium installed: check the mod's declared compatibility with that renderer's version first.
4. **Narrow it down** when the cause isn't named: in a copy of the instance (never the user's only copy), disable half the non-library mods (`.jar` → `.jar.disabled`), launch, and repeat on the half that still crashes. Done = the smallest mod set that still crashes, with each step written down.
5. **Report:** the cause in one sentence, the evidence lines quoted, the fix (version, config, removal, or a code fix with the file and line), and how to confirm it.

## Licences while diagnosing

Some mods' licences forbid decompiling or studying their code. Check a mod's licence before opening its jar's classes; logs, crash reports, its README and its config files are always fine to read.
