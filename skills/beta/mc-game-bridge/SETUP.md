# Setting up the bridge

Only when the user wants it: it adds a server to their agent and starts games on their PC. Installing this skill sets up nothing.

1. **Check the limits.** Windows only for now. Minecraft 1.12–1.12.2 or 1.16–26.4.1; 1.13–1.15.2 don't start, and Forge on 1.16 has its own class names, so there the bridge changes nothing. The project starts with a Gradle run task and uses Mojang's names, Yarn's (`net.fabricmc:yarn` in the build file) or, on 1.12, MCP names: set `names` in the profile to match. *(checked 2026-12-29; the [README](https://github.com/HarrytheCake/cake-minecraft-mcp#readme) has the current list)*
2. **Install** as the README says: one command registers the server, and `uvx` downloads the release at its first start. It needs [uv](https://docs.astral.sh/uv/), but no clone and no build. Show the user the command before you run it. The agent must be restarted to see the tools.
3. **Write a profile** from [profiles/example.toml](https://github.com/HarrytheCake/cake-minecraft-mcp/blob/main/profiles/example.toml), into `.cake-minecraft-mcp/profiles/` in the user's home folder. It has local paths, so it never goes into a repo. `task` is the full path of the run task, such as `:runClient` or `:fabric:runClient`. Take `gradle_java` from the JDK its Gradle needs.
4. **A template world** for `world`: a flat creative world that the user makes once by hand in that Minecraft version and closes. One from a much older version may stop the start with a question about a backup. The bridge refuses to make worlds, and only ever changes a copy of this one.
5. **`allowed_calls`** stays empty until a task needs `mc_call`. Then propose the mod's own package and let the user decide: a called method can do whatever the mod can do. `allow_other_worlds` stays off, unless the user wants the bridge to act in their own worlds.

Done when `mc_start` with `open_world` returns `in_world`, a `say` command comes back in the chat, and `mc_stop` says `closed_by_itself`.
