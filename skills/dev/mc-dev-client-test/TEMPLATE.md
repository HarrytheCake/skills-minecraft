# Drive one client attempt on ticks

Copy [ClientSelfTest.java](templates/ClientSelfTest.java) into shared **client-only test sources** and add the project's package declaration. Keep the adapter, fixtures and helper out of the shipped jar. The helper uses Java 17, not loader classes.

1. **Prepare a private run.** Follow [SELFTEST.md](SELFTEST.md) with `--checks active inactive reload`. Give only this client process `MC_TEST_RUN` (the returned 32 lowercase hex digits), `MC_TEST_SIDE=client`, `MC_TEST_RESULTS` (absolute new file in an existing private folder) and `MC_TEST_GAME_DIR` (absolute disposable directory). Configure the runner to actually use that directory and an isolated test save. Matching paths cannot prove a save is disposable. Set a process timeout longer than the tick deadline in case ticks stop.
2. **Register once.** Fabric: client test entrypoint and end-client-tick callback *(unchecked)*. NeoForge or Forge: client-only test event subscriber on the game bus, post/end client tick *(unchecked)*. Confirm the hook and normal shutdown method against the project's mapped sources. Use a client tick that continues through menus, not a world tick. Pass the client's actual game directory. With all four variables absent `start` returns empty: skip setup, actions and shutdown. Partial or invalid settings must fail the runner.
3. **Measure state.** Example adapter for a powered machine with a saved counter (implement `fixture` against the project):

   ```java
   var attempt = ClientSelfTest.start(actualGameDir, Duration.ofSeconds(90), requestCleanStop,
       new ClientSelfTest.Check("active", fixture::poweredSampleReady, () -> {
           if (fixture.counter() <= fixture.baseline()) return false;
           fixture.disconnectOnlyInput();
           return true;
       }),
       new ClientSelfTest.Check("inactive", fixture::unpoweredSampleReady, () -> {
           if (fixture.counter() != fixture.atDisconnect()) return false;
           fixture.saveAndReopen();
           return true;
       }),
       new ClientSelfTest.Check("reload", fixture::reopenedEntityReady,
           () -> fixture.counter() == fixture.atDisconnect()));
   ```

   When enabled, start the powered fixture once and call `attempt.get().tick()` each client tick. Use nonblocking actions. Sample over fixed processing windows after input changes are confirmed; record the counter at disconnect. The negative control must detect continued production. Readiness waits for prerequisites, **not** a passing value. On reload require a new world session for the intended save, loaded chunk, expected block and freshly synchronized block entity at the test position. The old entity can linger and the new world can appear before its entity. Reacquire it rather than reading a cached reference. Missing readiness by the shared deadline fails the attempt, not necessarily the feature.
4. **Finish once.** `requestCleanStop` must enqueue normal shutdown and return, not exit the JVM. The helper requests it on completion or tick failure; only completed checks produce a results file. Propagate startup, tick and write failures to a nonzero runner status. Treat an early exit or missing result as failure. Keep the same attempt through reload. The JVM reserves the run ID even on failure; retry in a new process with a fresh plan and paths. Readiness, assertions and the shutdown request must all return before the shared deadline. Require clean exit, verified loaded mods and `scripts/selftest.py verify` with the actual status returning exit 0 and `selftest-match`.
