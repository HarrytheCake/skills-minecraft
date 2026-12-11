---
name: mc-intake
description: Establish a Minecraft project's facts (Minecraft version, loader, mappings, Java, side, mod set, how it runs and is tested) before the first change. Use when starting work in a Minecraft project with no notes, or on a request that names no version or loader.
---

# Minecraft project intake

Every later step (which API, which mappings, which Java, how to test) depends on a handful of facts. Read them from the project first; ask only for what the files can't tell.

## Steps

1. **Read what exists:** the project's agent file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md` or similar); `gradle.properties` and `build.gradle(.kts)` (Minecraft, loader, Loom / ModDevGradle / ForgeGradle, mappings); `fabric.mod.json`, `META-INF/mods.toml` or `META-INF/neoforge.mods.toml`; `settings.gradle` (multi-version or multiloader layout); a Prism instance's `mmc-pack.json` (Minecraft + loader components).
2. **Fill the fact sheet.** Each line comes from a file (name it) or goes on the question list:
   - Minecraft version(s) and loader(s) with versions
   - Mappings in source: Mojang (official), Yarn, Parchment on top of Mojang, or none (26.1+ ships unobfuscated)
   - Java version for the toolchain, and which JDK runs Gradle
   - Side: client-only, server-only or both; does it touch gameplay or only the client's view
   - Mods it depends on, bridges to, or must run beside (a modpack's mod list counts)
   - Where it runs: dev client (`runClient`), a Prism instance, a server
   - How it's tested: unit tests, a self-test mode, the user's own game test
   - Licence of the project, and of any code it builds on
3. **Ask in one batch** everything still open, each question with your recommended answer, so the user can answer "all yes".
4. **Record** the sheet in the project's agent file (`AGENTS.md`, `CLAUDE.md`, … whichever the project uses; create `AGENTS.md` if none) under "Stack". Done = every line above has a value with its source, and nothing on the sheet came from a guess.
