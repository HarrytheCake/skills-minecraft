# Setting up for a newcomer

For the agent. The user sees only the shopping list and its one question.

## Look first

Find out quietly what is there: operating system, free disk space, free memory, `git`, `uv`, JDKs (`mc-environment` has a checker). Reuse what fits.

**The folder.** Use `<home>/minecraft-mods/<name>`. Two places break builds in ways that are hard to read: a folder that OneDrive or iCloud syncs (often Desktop and Documents), because it locks files while Gradle writes them, and a path with letters outside plain English, such as a Chinese user name. For the second, use a short folder at the root of a drive on Windows, and set `GRADLE_USER_HOME` to a folder beside it. *(unchecked on such a PC)*

## The shopping list

List only what is missing, with what it's for, its size and where it comes from. Take sizes from the publisher; say "about", or that you don't know. For example:

> To make your mod I need to install three free programs: Java (runs and builds the mod, about … MB), Git (save points) and uv (runs my helper tools). Then I download Minecraft's own files for testing, about … GB. Windows will ask you once or twice whether that's OK: click *Yes*. **Shall I do all of that now?** It takes about … minutes, and you can do something else meanwhile.

| Needed for | What | On Windows |
|---|---|---|
| Every Java mod | The JDK that this Minecraft version needs | `winget install --id EclipseAdoptium.Temurin.<major>.JDK -e` |
| Save points | Git | `winget install --id Git.Git -e` |
| Helper scripts, the bridge | uv, which also brings Python: `uv run --python 3.12 <script>` | `winget install --id astral-sh.uv -e` |
| Seeing the game | The bridge, [below](#showing-it-in-the-game): under 1 MB, and it needs uv | One command from its README |

*(package names checked 2026-12-29)* On macOS and Linux use the system's usual package manager, or the publishers' own downloads. A new program is not on the `PATH` of a shell that is already open: call it by its full path instead of asking for a restart.

Never pay for, sign up for or sign in to anything here: none of it needs an account.

## The project

1. Make the project: with `mc-scaffold` if its starter fits the chosen version and loader. Otherwise take the loader's official template for exactly that version.
2. Run `git init`. Set a name and an e-mail for this repository only, without real data: `git config user.name "me"` and `git config user.email "me@example.invalid"`.
3. Build the empty mod once. The first build downloads most of Minecraft and can take ten minutes or more, so tell the user before it starts.

## Showing it in the game

[cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp) lets you use the mod in the running game and take pictures. For a newcomer it's the best proof there is, so put it on the shopping list **if** the PC runs Windows, has about 6 GB of memory free with the usual programs open, and the bridge knows the chosen version. Its README lists the versions. Otherwise leave it out: the user tries the mod by hand, with your steps.

1. After step 3 of the skill, copy the world `Template` from the run folder's `saves` to `<home>/.cake-minecraft-mcp/worlds/<version>`.
2. Write the profile from [profiles/example.toml](https://github.com/HarrytheCake/cake-minecraft-mcp/blob/main/profiles/example.toml), with that world. Leave `allowed_calls` and the `allow_…` settings alone.
3. Register the server with the one command in its README. Run the part from `uvx` on once with `--help` first, so that the download happens now and not while the agent starts. Your agent reads it only when it starts again, so do this at a natural break: write the next step into `MY-MOD.md`, then ask the user to close and reopen the agent and type **continue my first mod**.

From then on follow `mc-game-bridge` if you have it. Pass `ignore_input: true`, so that the user can go on using the PC.
