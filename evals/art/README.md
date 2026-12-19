# Art comparison: what the skills add

This test shows what `minecraft-style-art` and `mc-gui-design` change in the art a model makes. It gives the same model the same prompt three ways:

| | Condition | What the model has |
|---|---|---|
| **A** | No skills | Claude Code with no plugins |
| **B** | Art skills | `minecraft-style-art` + `mc-gui-design` as they were before the style files: vanilla rules only |
| **C** | Art skills + style files | the same skills with `styles/` (GregTech, Mekanism, AE2, Create, tech, magic) |

B vs A tests access to the vanilla rules; C vs B tests access to the style files. Check the traces for actual use. The [pilot](../../docs/PLAN.md#art-comparison-evalsart-pilot-2026-12-12) did not test finding or studying real item references. The human reviewer judged whole tasks, not the relative order of the three columns; don't turn that feedback into ranks.

## Tasks

The pilot has nine tasks. Each runs three times per condition on Claude Opus 5.5 (81 runs in all). The prompts are in [`tasks.json`](tasks.json).

- **Items (16×16):** a vanilla iron wrench, a GregTech CEu circuit, an AE2 4k storage cell
- **Blocks (16×16):** vanilla tin ore, a GregTech CEu steel casing, a Mekanism machine front, a Create cut-stone palette block
- **GUI (176×166 on 256×256):** a vanilla machine screen, a GregTech CEu machine screen

Every run starts in an empty folder with a small PNG writer ([`pngtool.py`](pngtool.py)). The model may use Python's standard library and gets no web access and no other tools. Nobody answers its questions.

## How the runs are kept apart

Each run is a fresh `claude -p` with:

- `--setting-sources project`: no user plugins, settings or memory
- `--strict-mcp-config`: no MCP servers
- `--no-session-persistence`
- the same allowed tools in every condition

B and C each add one plugin with `--plugin-dir`. B's copy has no `styles/` folder, and the lines that point at the style files are removed. `run.py probe` asks each condition to list the skills it can see, so you can check this before a run.

## Scoring

The scripts measure every result:

- **Style distance (textures).** Each texture is measured the way [`mc-inspect`](../../skills/beta/mc-inspect/) measures a mod's textures: saturation, value, colour count, grey share, frame or outline, light direction and noise.
  - Each measure is compared with the median of the target style's real textures and divided by that style's interquartile range (capped at 3).
  - The result is the average of those numbers: **0 = typical of the style, higher = further away**.
  - The targets ([`targets.json`](targets.json)) hold numbers only, no textures. They come from the 1.20.1 jars of vanilla, GregTech CEu 7.5.3, Mekanism 10.4, AE2 15.4 and Create 6.0.
- **Checker.** `minecraft-style-art`'s `check_texture.py`: ERR and WARN counts.
- **GUI.** Canvas and panel size, the number of slots found, and the share of the panel drawn in vanilla's container colours.

The numbers show only how close a result sits to a style. They don't tell you whether it looks good. For a **blind ranking**, when the reviewer can order the columns:

1. `score.py blind` puts each task's runs on one sheet in three columns (X, Y, Z) in random order.
2. A person ranks the columns without knowing which condition is which.
3. `score.py reveal` maps the ranks back to A, B and C. Rank every task, and name each of its columns once (`"YXZ"`); otherwise it names the task, exits with an error and writes nothing.

## Running it

```sh
python evals/art/run.py prepare <work>      # <work> = a folder outside this repo
python evals/art/run.py probe <work>
python evals/art/run.py run <work> --runs 3 --jobs 3 --model claude-opus-5-5
python evals/art/score.py score <work>
python evals/art/score.py blind <work>       # rank <work>/blind/*.png before opening blind-key.json
python evals/art/score.py reveal <work> ranks.json
python evals/art/score.py figure <work> comparison.png   # needs Pillow
```

`score.py targets <mc-inspect out>` rebuilds `targets.json` from `inspect_textures.py` output (`--jars-only`).

## Limits

- Three runs per condition is a pilot. It shows the direction of a difference, not its size.
- The style distance rewards being typical. A good texture that is unusual for its mod scores worse.
- The GregTech GUI has no measured target, so only the blind ranking judges it.
