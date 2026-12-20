# One self-test attempt

Use [the verifier](scripts/selftest.py) for an instrumented project that can emit this protocol. It does not launch the game, add tests or interpret arbitrary logs. For an existing runner with another format use its equivalent fresh-run evidence. For a direct dev client, [the foreground runner](SMOKE.md) performs steps 1 and 3 and supplies the environment for step 2. If the project lacks instrumentation, adapt the [test-only Java template](TEMPLATE.md), collect manual observations or report untested.

1. **Before launch**, name each assertion. Include the negative controls. In a private workspace, from the skill folder run:

   ```sh
   python -I scripts/selftest.py begin <new-plan.json> --side client --checks active inactive reload
   ```

   For a clean installed run include `--jar <installed-runtime.jar>` and, for an add-on, `--host <installed-host.jar>`. Omit `--jar` for a dev classpath; its output cannot establish a release artifact was loaded. Keep plans, results and logs out of the shipped mod.
2. **Run once.** Pass the returned `run` value and a new result path to the project's opt-in test mode. The game's test code must actually assert each condition in the loaded world, fail on timeout, and write a dedicated UTF-8 file exclusively. After a reload, assert only once each measured block and its block entity are back; a missing one is a fault in the test code, not a verdict on the mod. One line per successful assertion, case-sensitive, then exactly one summary after all checks finish. Example format (substitute the actual run value):

   ```text
   MC_TEST <run> client active PASS
   MC_TEST <run> client inactive PASS
   MC_TEST <run> client reload PASS
   MC_TEST <run> client 3/3 PASS
   ```

   Failures must make the runner fail and omit the success summary. Never write verdicts from a plan or transcribe a game's chat. Confirm the loaded mod list and versions match the installed jars independently. Request a clean shutdown and capture the actual process status.
3. **After exit**, repeat the same artifact arguments and check the result:

   ```sh
   python -I scripts/selftest.py verify <plan.json> --results <results.txt> --exit-code <actual-status>
   ```

   Exit 0 and `selftest-match` confirm the supplied status, attempt, side, exact check names, totals and unchanged files. This cannot authenticate who wrote the results or prove which code loaded. Inspect failures and crashes separately. Save the sanitized report and corroborating observations. For a retry or server use a fresh plan, run ID and result path. Never reuse an old PASS line for a changed build.
