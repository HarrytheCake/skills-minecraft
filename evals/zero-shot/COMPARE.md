# Compare one zero-shot pair

After scoring both arms against the [same rubric](../../docs/ZERO-SHOT.md), prepare two local UTF-8 JSON files outside the repository. Use evaluator records only, never transcripts. From the repository root, pass the baseline first:

```sh
python -I evals/zero-shot/compare.py <baseline.json> <profile.json>
```

Replace both placeholders with quoted file paths. Exit 0 prints a JSON pilot report, not a readiness verdict. Exit 2 (`invalid record`) means check the arguments, files and schema; errors omit private values and paths.

## Synthetic baseline

```json
{
  "arm": "baseline", "isolation": "clean", "quality": "passed",
  "match": {
    "task": "a", "rubric": "r1", "agent": "cli1", "model": "m1",
    "settings": "s1", "machine": "rig1", "tools": "inventory1",
    "permissions": "offline1", "cache": "cold", "limits": "budget1"
  },
  "stages": [
    {"id": "build", "gate": "passed", "wall_ms": 5000, "build_ms": 3000,
     "calls": [[50, 20, 10, 20]], "skipped_checks": 0, "interventions": 0, "retries": 0}
  ]
}
```

For a synthetic second file copy this object, change `arm` to `lite` (or `full`), `wall_ms` to 4000 and the call to `[50, 20, 10, 30]`. Expect `matched`, −10% tokens and 20% time. For real records:

- Give each `match` field a nonblank local ID for the exact conditions, including prompt and starting project (`task`), quality bar, agent version, network and launch permissions, cache state and stop rules. Compare cold and repeat runs separately. Review both arms for leaks before marking `isolation` as `clean`; otherwise use `contaminated` or `unreviewed`. Keep evidence separately. The calculator compares IDs, not the underlying evidence.
- Set overall `quality` and each stage `gate` to `passed`, `failed`, `blocked` or `not_reached`. Include all planned stages in order with unique nonblank IDs, even on failure. Use at least one stage. Partition elapsed time into consecutive nonoverlapping `wall_ms` intervals from common start to stop, including waits. Attribute concurrent work to those intervals once; never sum call durations.
- Each `calls` row is **[uncached input, cache reads, cache writes, output]** in tokens. Include each request once, including retries and helper agents, not cumulative snapshots. Subtract included cache buckets from inclusive input only when the reporting convention is known. Use `null` for an unknown bucket or wall time, `calls: null` for incomplete call coverage and `[]` only for verified no calls.
- Optional stage measurements: `setup_ms`, `build_ms`, `human_ms` (waits already inside elapsed time), `interventions` (corrective help), `approvals`, `failed_attempts`, `retries`, `skipped_checks`, `tool_bytes` (incremental footprint, not repeated inventory) and `download_bytes`. Each known wait must fit within the stage's known `wall_ms`; waits may overlap, so do not sum them. Count each event once. Record approvals separately from corrective hints. Supply measured zeros for no corrective hints and no skipped checks. All measurements are nonnegative integers below 2^63 or `null`; omitted optional values are unavailable. No extra or duplicate keys.
- Optional top-level `first_input`: measured first-call input tokens including caches once, only when initial context and prompt match apart from the profile. `first_input_delta` is profile minus baseline when both supplied and eligible, otherwise `null`. It is not added to usage. This monitors possible description overhead, not attribution or a monetary cost.

## Read the report

Stage rows follow input order, not names; an absent row on one side is `null`. Compare by position only on matched runs. `completion` is 1 only if quality and every gate passed and every stage confirms zero `interventions`. Otherwise it is 0 (zero-shot completion not established, including when corrective help is unknown). Check gate statuses and failed attempts alongside totals. Different conditions or stage IDs/order, incomplete arms, isolation other than clean, or nonzero or unknown skipped checks give `completion_only`: retain measurements but no savings or first-input delta.

For `matched` pairs, sum the four buckets across calls, then sum each metric across stages. Missing data makes the affected total unavailable (`null`), not zero. Stage and overall `token_savings_pct` and `time_savings_pct` independently use `100 × (baseline − profile) / baseline`; a missing operand or zero denominator gives `null`. Negative means the profile used more. One pair is a pilot; repeat before generalizing.
