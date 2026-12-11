---
name: mc-dev-client-test
description: Run a mod in a Minecraft dev client to check it (smoke test, self-test mode, screenshots) and report what ran versus what was only built. Use after changes to rendering, screens, mixins, loading or a port, or when asked to test a mod in game.
---

# Testing a mod in a dev client

**Tiers:** unit tests for every change; a dev client when rendering, screens, mixins, loading or a port changed (mixins fail only at load time, so a green build proves nothing there); the author's own game test for major changes before a release.

## Steps

1. **How this project runs one.** Look for a project script first (a smoke/self-test runner, named in its agent file, e.g. `AGENTS.md` or `CLAUDE.md`); otherwise `./gradlew runClient` in the loader's project (`:fabric:runClient`, `:neoforge:runClient`). Only the targets the project says it runs in game get a dev client; the rest are built only.
2. **Make it self-checking.** A run that needs a human to look at it ends with "PASS"/"FAIL" only if the mod has a **self-test mode**: a JVM switch (`-D<modid>.selftest=<mode>`) that makes the mod, once the title screen or a world is up, open the screens / run the commands under test, check results in code, log one line per check and a final `<mode> N/N PASS`, then close the game. Add checks to an existing mode for the change at hand, or add a mode if none fits.
3. **Run settings that keep it unattended:** `pauseOnLostFocus:false` in the run folder's `options.txt` (else a lost focus pauses the test forever); a world copied into `run/saves/` and opened by quick play when in-game classes must load; at most two dev clients at once on one PC.
4. **Verdict:** exit code 0 plus the mode's PASS line = pass. Anything else: read `run/logs/latest.log` (mixin errors, `[Render thread/ERROR]`, the mod's own lines), fix, rerun.
5. **Screenshots** when a look is needed: capture the game window alone (Windows `PrintWindow` on the game's HWND), never the whole desktop, which may show the author's private windows.
6. **Report** per target: `<mode> N/N PASS` (per language when the mode checks translations), the targets only built, and what still needs the author's eye. Done = every changed target is in one of those three groups.
