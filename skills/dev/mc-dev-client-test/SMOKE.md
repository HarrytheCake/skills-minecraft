# One foreground dev client

1. **Review and get permission.** Confirm the checks and negative controls, the exact executable and arguments, and a new output folder under an existing private directory outside the project. Count other clients manually: at most two total. Use a direct dev client or trusted foreground adapter that becomes the client, honors its isolated game directory and returns its actual exit status. No shell, batch file, daemon, background launcher or wrapper that could leave a game running when killed. If unsure, stop at preview. The executable inherits the environment and user permissions; name checks are not a sandbox.
2. **Preview from this skill folder.** Replace the placeholders (absolute executable, `.exe` on Windows; quote paths with spaces). Supply the project's reviewed arguments after the executable. Use absolute paths for inputs because the working directory changes.

   ```sh
   python -I scripts/smoke.py --out "<new-private-folder>" --checks active inactive reload --timeout 300 -- "<absolute-reviewed-foreground-executable>"
   ```

   Exit 0 with `status: preview` checks inputs without writing or launching. To launch with permission, insert `--run` before `--`. The timeout is 1–3600 whole seconds (default 300) for the child wait.
3. **Check the contract.** The runner creates `plan.json`, redirects both output streams to `client.log`, closes stdin and starts in the new `game/` subfolder. `MC_TEST_GAME_DIR` is its absolute path. The project must use it for all game state, assert the named checks in game, and exclusively create the absolute `MC_TEST_RESULTS` (`results.txt`) using `MC_TEST_RUN` and `MC_TEST_SIDE=client` per [the attempt protocol](SELFTEST.md). Finish writing before the game exits. The [Java template](TEMPLATE.md) queues normal shutdown and writes the results on the same tick. Keep the entire folder private.
4. **Accept only exit 0 plus JSON `status: selftest-match` and `scope: dev-classpath`.** This requires actual exit 0, an unchanged plan at verification and matching fresh results. A crash after PASS fails. Check loaded mods separately; this does not authenticate assertions or establish installed-jar or dedicated-server evidence.

## Retry and recovery

Inspect this attempt's private logs and use a new folder on every retry. On timeout the runner kills only its direct child and waits up to five more seconds for exit. It cannot manage descendants. Check for survivors before retrying.

Cooperating runs sharing a home directory reserve `.mc-dev-client-test/slot-1` or `slot-2` there. If both are occupied, wait. After interruption or uncertain cleanup, inspect the slot's `owner.txt` (runner and child process IDs when available). Confirm independently that both processes and the game have ended; IDs can be reused. Only then, with permission, remove that stale slot's owner file and empty slot directory. Leave ambiguous reservations alone; never kill by recorded ID alone.
