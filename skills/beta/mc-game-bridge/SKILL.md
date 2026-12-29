---
name: mc-game-bridge
description: "Look at and act in a running Minecraft dev client through the cake-minecraft-mcp tools (mc_start, mc_command, mc_screenshot, …): try a mod's feature, click through a screen, reproduce a bug, or test KubeJS scripts in a mod project's dev client without restarting. Also its setup."
metadata:
  status: beta
---

# Working in a live game

**Beta:** the bridge passed a full session on Forge, NeoForge and Fabric, from 1.12.2 to 26.4.1. This skill was tried in two fresh sessions of its author, not yet in projects of others.

[cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp) starts a mod project's dev client and gives you tools to act in it. One game stays open, so each new question costs a tool call instead of a restart. The tool descriptions say how to call them; this page says when, and what they can't tell you.

## Is the bridge the right tool?

| Question | Use |
|---|---|
| "What happens if…", "does this screen look right?", a bug to reproduce, scripts to try | **The bridge** |
| Something every later change must keep doing | A repeatable test: `mc-gametest`, or a self-test in `mc-dev-client-test`. Explore with the bridge first, then write down what you found as a test |
| A dedicated server, or the release jar | `mc-dev-client-test` |
| Two players in one world, or a finished pack in a launcher | Neither: the user tries it by hand. The bridge only runs singleplayer dev clients |
| Plain logic | A unit test |

## Steps

1. **Check that it's there.** Look for `mc_status` among your tools (some agents load tools on demand, so search for it) and call it.
   - No such tool: do the task [without the bridge](#without-the-bridge), and tell the user once that the bridge would help. Set it up only if they want it: [SETUP.md](SETUP.md).
   - No profile for this project: a profile is a file of the user's, outside the project. Write it with them, from [SETUP.md](SETUP.md).

   Done when a profile has the right version and loader, and `project` in its file is the folder you are editing: `mc_status` doesn't show that path, and a second checkout looks the same. It lists profiles only while no game runs.
2. **Write down what you expect** before the start: action, expected result, and one case that must *not* work. Otherwise everything the game shows looks fine.
3. **Start** with `mc_start` and `open_world: true`. Add `ignore_input: true` if the user is at the PC. Read `support` in the result: `supported` means every tool was tried on this version and loader with these names, `unverified` means only that the names exist, and `not_available` that something is missing: the list of that name says what. For a tool you need that is listed there, use [the other way](#without-the-bridge). If the start fails, see [below](#when-the-start-fails).
4. **Set up the scene with commands.** Build a floor, `tp` the player onto it in creative mode, then place the blocks. Command and game rule names change between versions, so read the chat lines that come back: an unknown command is no tool error. Only what lies in the test world may be changed.
5. **Act like a player:** `mc_use`, `mc_click`, `mc_type`. `mc_call` skips the way a player takes, so use it to read a value that no screen shows, or to trigger something rare, not as proof that a player can do it. When speed matters, `mc_play` plays a whole list of steps (camera, keys, clicks, text) at the game's own speed, one a tick: fast building, or random input to put a mod under stress. It skips what can't be done at its moment and goes on, so read `failed` and `first_problem`, and check the result as in step 6.
6. **Check the result in a second place.** "The click worked" isn't "the machine ran". Compare the screen with a command (`data get block`, `execute if block`; on 1.12 `blockdata`, `testforblock`) or with `mc_call` on the block entity, on `thread: server`. For looks, take a screenshot and open it. Read `new_errors` in every result.
7. **After a change to code or to anything under `src/`**, `mc_stop`, then a normal `mc_start`: the game reads the built files, not the ones you edit, and `without_gradle` builds nothing. `reload` is enough for a data pack in the test world. For KubeJS read [KUBEJS.md](KUBEJS.md).
8. **Stop the game** with `mc_stop`, and report what you saw, what you only assume, and on which version and loader.

## When the start fails

- `BUILD_FAILED`: the log lines name the error in the project, usually your last change.
- `GAME_CRASHED`: read the report with `mc-crash-diagnosis`.
- `NOT_ENOUGH_MEMORY`: ask the user what to close. Never end their programs. `without_gradle` needs 4 GB instead of 6.
- The profile's limits (`allow_other_worlds`, `allowed_calls`, `allowed_jvm_args`) are the user's decision. An error that one of them causes is a question for the user, never a reason to edit the profile. For `OTHER_WORLD`, start again with `open_world`.

## Things that look like bugs and aren't

- The world stands still while a screen that pauses is open. Close it before waiting for a machine.
- A block that isn't in reach and in sight can't be used. Move the player with `tp`.
- Every start sets the GUI scale to 2. How a screen looks at another scale is a test of its own: change it in the video settings.
- `open_world` replaces the test world at every start. A scene that should last belongs in the template world, or in a function file.
- The test world's rules may be the reason: peaceful, no mob spawning, or time that stands still.

## Without the bridge

The same questions, with more restarts: a self-test in the mod that does the steps and writes PASS or FAIL to the log (`mc-dev-client-test`), or a list of steps for the user to do by hand, with what they should see. Say which of the two you used, and what stays untested. Put no code into the mod that needs the bridge.
