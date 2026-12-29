# Setting up the bridge

Only when the user wants it: it adds a server to their agent and starts games on their PC. Installing this skill sets up nothing.

1. **Check the limits.** Windows only for now, Minecraft 1.12 and newer, and a project that starts with a Gradle run task and uses Mojang's names (MCP names on 1.12). Yarn doesn't work yet *(checked 2026-12-28)*. The [README](https://github.com/HarrytheCake/cake-minecraft-mcp#readme) has the current list of versions.
2. **Install** as the README says: clone, build the agent jar, register the server. Show the user the command that registers it before you run it. The agent must be restarted to see the tools.
3. **Write a profile** from `profiles/example.toml` in the clone, into `.cake-minecraft-mcp/profiles/` in the user's home folder. It has local paths, so it never goes into a repo. Take `task` from the project's own run configuration, and `gradle_java` from the JDK its Gradle needs.
4. **A template world** for `world`: a flat creative world made once in that Minecraft version. The bridge only ever changes a copy of it.
5. **`allowed_calls`** stays empty until a task needs `mc_call`. Then propose the mod's own package and let the user decide: a called method can do whatever the mod can do.

Done when `mc_start` with `open_world` returns `in_world`, a `say` command comes back in the chat, and `mc_stop` says `closed_by_itself`.
