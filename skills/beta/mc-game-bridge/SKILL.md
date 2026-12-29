---
name: mc-game-bridge
description: "Look at and act in a running Minecraft dev client through the cake-minecraft-mcp tools (mc_start, mc_command, mc_screenshot, …): try a mod's feature, click through a screen, reproduce a bug, or edit KubeJS scripts and test them without restarting. Also its setup."
metadata:
  status: beta
---

# Working in a live game

**Beta:** used on five versions by its own author, not yet across many projects.

[cake-minecraft-mcp](https://github.com/HarrytheCake/cake-minecraft-mcp) starts a mod project's dev client and gives you tools to act in it. One game stays open, so each new question costs a tool call instead of a restart. The tool descriptions say how to call them; this page says when, and what they can't tell you.

## Is the bridge the right tool?

| Question | Use |
|---|---|
| "What happens if…", "does this screen look right?", a bug to reproduce, scripts to try | **The bridge** |
| Something every later change must keep doing | A repeatable test: `mc-gametest`, or a self-test in `mc-dev-client-test`. Explore with the bridge first, then write down what you found as a test |
| A dedicated server, two players, the release jar, or a finished pack in a launcher | `mc-dev-client-test`. The bridge only runs singleplayer dev clients |
| Plain logic | A unit test |

## Steps

1. **Check that it's there.** Look for `mc_status` among your tools (some agents load tools on demand, so search for it) and call it.
   - No such tool: do the task [without the bridge](#without-the-bridge), and tell the user once that the bridge would help. Set it up only if they want it: [SETUP.md](SETUP.md).
   - No profile for this project: a profile is a file of the user's, outside the project. Write it with them, from [SETUP.md](SETUP.md).

   Done when a profile for the right project, Minecraft version and loader is listed.
2. **Write down what you expect** before the start: action, expected result, and one case that must *not* work. Otherwise everything the game shows looks fine.
3. **Start** with `mc_start` and `open_world: true`. Add `ignore_input: true` if the user is at the PC. Read `support` in the result: `supported` means every tool was tried on this version, `unverified` means only that the names exist. `not_available` lists what doesn't work. For a tool you need that is listed there, use [the other way](#without-the-bridge).
4. **Set up the scene with commands.** Build a floor, `tp` the player onto it in creative mode, then place the blocks. Command and game rule names change between versions, so read the chat lines that come back: an unknown command is no tool error.
5. **Act like a player:** `mc_use`, `mc_click`, `mc_type`. `mc_call` skips the way a player takes, so use it to read a value that no screen shows, or to trigger something rare, not as proof that a player can do it.
6. **Check the result in a second place.** "The click worked" isn't "the machine ran". Compare the screen with a command (`data get block`, `execute if block`) or with `mc_call` on the block entity, on `thread: server`. For looks, take a screenshot and open it. Read `new_errors` in every result.
7. **After a change to code**, `mc_stop`, then `mc_start` again. Data packs and scripts reload in the same game. For KubeJS read [KUBEJS.md](KUBEJS.md).
8. **Stop the game** with `mc_stop`, and report what you saw, what you only assume, and on which version and loader.

## Things that look like bugs and aren't

- The world stands still while a screen that pauses is open. Close it before waiting for a machine.
- A block that isn't in reach and in sight can't be used. Move the player with `tp`.
- `open_world` replaces the test world at every start. A scene that should last belongs in the template world, or in a function file.
- The test world's rules may be the reason: peaceful, no mob spawning, or time that stands still.

## Without the bridge

The same questions, with more restarts: a self-test in the mod that does the steps and writes PASS or FAIL to the log (`mc-dev-client-test`), or a list of steps for the user to do by hand, with what they should see. Say which of the two you used. Nothing about a mod may depend on the bridge.
