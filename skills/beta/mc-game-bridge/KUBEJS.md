# Testing KubeJS scripts in the running game

Tried on [KubeJS](https://github.com/KubeJS-Mods/KubeJS) 2001.6.5 (1.20.1 Forge) and 2101.7.2 (1.21.1 NeoForge). Other versions are *(unchecked)*.

KubeJS must be in the dev client of a mod project. The scripts are in `kubejs/` of the run folder, which `mc_start` returns as `run_folder`. For scripts of a pack, copy the ones you test into a small mod project with the same mods; the bridge doesn't start launcher instances. A game started with `copy` has scripts of its own, copied once: edit them in its `run_folder`, and bring the result back to the project.

## What a change needs

| Script | Load the change with |
|---|---|
| `server_scripts/`: recipes, tags, loot, most events | `mc_command` `reload` |
| `client_scripts/`: tooltips, item lists | 1.20.1: `kubejs reload client_scripts`. 1.21.1: `kubejs reload client-scripts` |
| `startup_scripts/`: new items, blocks, anything registered | `mc_stop`, then `mc_start` with `without_gradle: true` and `open_world: true`. The game starts even if a script has an error: read `new_errors` in the result |
| `assets/`: textures, models, names | The same restart, or the user presses F3+T: the bridge can't press F keys. `kubejs reload textures` and `kubejs reload lang` say "Done!", but a new texture stayed missing in both versions, and a new name in 1.21.1 |

## The loop

1. Get the game working once with no script errors, so that a later error is yours.
2. Change one script. Load it as above.
3. **Wait for the end of the reload, and look for errors before looking at the result.** `mc_command` returns while the reload still runs. Call `mc_wait_log` with its `log_position` as `position` and the regex `Reloaded with no KubeJS errors|KubeJS errors found`. An event handler stops at its error, and what it did before may still count, so the test may look fine for another reason. `new_errors` has the line with file and line number, and `logs/kubejs/server.log`, `client.log` and `startup.log` have the rest. `/kubejs errors server` shows them in the game.
4. Check it in the game as a player would. For a recipe: `give` the ingredients, open the crafting table with `mc_use`, put them in with `mc_click`, and read the result slot with `mc_screen`. Also check that the old recipe is gone, if it was replaced.
5. For a mod's own recipe type, use the mod's machine, not the crafting table. A recipe that loads without an error can still be one the machine never runs.

## Useful

- `kubejs hand` prints the ID, tags and data of the held item, so there's no guessing at names.
- A script used only for tests can add a command that sets up a special case, such as a machine that is almost done. Keep it in a file of its own, so that it doesn't ship.
- `console.info` lines land in the same log files, and `mc_wait_log` finds them.
- With `mc_call`, a block entity made by a script shows its data through the field `data`, if the profile allows KubeJS's package.
