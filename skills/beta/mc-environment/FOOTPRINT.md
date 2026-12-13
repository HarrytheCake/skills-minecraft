# Budget the whole route

Make a separate UTF-8 JSON array per candidate. Include the skill payload, runtime, selected build tools, missing dependencies, retained caches and any optional model weights required for this task. Use the publisher's actual transfer size and measured or documented installed sizes. An existing reusable component counts toward the total but adds no download. A required upgrade is a missing component; account separately for any old copy that must stay. Count shared files once.

Example with invented byte sizes, not real tool requirements:

```json
[
  {"name":"runtime", "present":true, "download":50000000, "installed":130000000},
  {"name":"project dependencies", "present":false, "download":8000000, "installed":12000000}
]
```

Run from the skill folder:

```sh
python scripts/environment.py budget <inventory.json> --volume <existing-directory> --scratch 8000000 --max-download 10000000 --max-disk 30000000
```

- All quantities are bytes. `--scratch` is the extra peak temporary space for archives, extraction, intermediate builds and other working files not counted as installed. Specify `0` only for a known zero. Include retained downloads in installed bytes instead if they remain in the cache.
- In this example a cold transfer is 58 MB, total installed size 142 MB, incremental transfer 8 MB and peak extra disk use 20 MB. Both limits apply to **additional** bytes. Free space on the selected volume is always checked. Use a separate disk estimate per volume if tools and caches span drives.
- Use `null` for an unknown size. Exit 0 (`fits`) means known incremental requirements fit the supplied limits and available disk space. Cold totals may still be unknown for tools already present. Exit 1 means `unknown` or `over-budget`; find a smaller route or resolve the missing estimates. Exit 2 indicates invalid input. A fit is not an installation or spending approval.
