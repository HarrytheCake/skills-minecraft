---
name: mc-performance
description: "Find and fix lag in a Minecraft mod or modpack, client FPS and stutter or server TPS/MSPT: a repeatable scene, baseline runs, profiling with spark or JFR, common fixes in render and tick code, and a before/after comparison that accounts for noise. Use when something is slow, stutters, drops FPS or TPS, or when a change needs proof that it's faster."
---

# Performance

**Measure before and after, against noise.** One run proves nothing: the same scene varies from run to run, so a change counts only when it's bigger than the baseline's own spread. [`scripts/frametimes.py`](scripts/frametimes.py) does that comparison.

| Tool | For | Where |
|---|---|---|
| spark | CPU and allocation profiles, TPS/MSPT, GC | [spark docs](https://spark.lucko.me/docs/Command-Usage). Client: `/sparkc …`, server: `/spark …` |
| Vanilla | F3 frame graph (look only); F3+L client profiling; `/jfr start` / `/jfr stop` (JFR recording); `/perf start` (10 s server report) | built in (checked in 1.20.4 and 26.1.2 lang files) |
| JDK Mission Control | opening `.jfr` files | ships separately from the JDK |
| PresentMon (Windows) | per-frame times of any game, as CSV | Intel's open-source tool; `frametimes.py` reads its CSV |

## Steps

1. **Pin down the problem and the scene.** Write down:
   - **The target:** avg FPS, 1% low, worst frame, or server TPS/MSPT; on which hardware tier (low-end iGPU or the dev's PC); and with which mods present.
   - **The scene:** the same world, position, view direction, time of day, weather, render distance and window size every run. A save copied per run, or a command sequence, makes it repeatable.

   Done when someone else could reproduce the scene from the notes.
2. **Baseline, 3 runs or more:**
   - Warm up first (about 10 s after the world loads), then record a fixed time (about 30 s) of frame times.
   - Hold everything else still: one game running, a laptop on mains power, the same GPU (hybrid laptops choose one per app), nothing else busy.
   - For a server, record TPS and MSPT (`/spark tps`, `/spark tickmonitor`).

   Done = 3 runs whose spread `frametimes.py` shows.
3. **Profile to find where the time goes:**
   - **CPU:** `/sparkc profiler start --timeout 30` in the scene (server: `/spark …`, add `--only-ticks-over 50` for spikes).
   - **Stutter and GC:** `--alloc`.
   - Add `--save-to-file` to keep the profile local: an upload makes a public link, and profiles can include player names and addresses, so ask before sharing one.
   - **Too big to sample:** use JFR (F3+L, or `/jfr start` … `/jfr stop`) and open it in Mission Control.
   - **CPU-bound or GPU-bound:** if lowering resolution or shaders doesn't change the FPS, the CPU is the limit.

   Done when the hot methods or the allocation source are named, with their share of the frame or tick.
4. **Fix the hot path.** The usual causes are in [`REFERENCE.md`](REFERENCE.md). One change at a time, so each can be measured.
5. **Measure again** with the same scene and run count: `python scripts/frametimes.py --skip 10 base*.csv vs new*.csv`. Done = each target metric reads "better", or "within noise" (then the change isn't a speed-up; say so).
6. **Packs: choosing mods or settings:**
   - Test each candidate alone against the baseline.
   - Then the winners together.
   - Then leave-one-out: take each winner out of the combined set to see whether it still earns its place.

   Done = a table of candidates with their measured effect, and the chosen set measured as a whole.

## Rules

- **Never trade gameplay information for frames.** Anything that tells the player something about the game (custom item textures, entity models, overlays) stays. Purely cosmetic costs can be made optional or off by default.
- Report the numbers with their spread and the scene, not "feels smoother".
- A test in singleplayer measures client and server together. For client-only work, join a local dedicated server instead, so the server's tick doesn't eat the client's frame time.
