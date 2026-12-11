"""Summarise frame-time recordings and compare runs against the baseline's own noise.

    python scripts/frametimes.py <run> [<run> ...]                     one line per run, then the group's medians
    python scripts/frametimes.py <base runs ...> vs <changed runs ...>   both groups, then the verdict per metric
    --skip S        drop the first S seconds of each run (warm-up; default 0)
    --unit ms|us|ns frame times in a plain list are in this unit (default ms)
    --process NAME  PresentMon CSV: keep only this process (e.g. javaw.exe)

A run is one file:
  CSV   a PresentMon capture (column MsBetweenPresents or FrameTime) or any CSV with a column named
        frame_ms / frametime / ms
  JSON  a list of frame times, or an object with a list under "frames", "frameTimes" or "frameTimesMs"
  text  one frame time per line
Metrics: avg FPS (frames / time), 1% low FPS (1000 / mean of the slowest 1% of frames), P99 frame ms, worst frame
ms, frames over 50 and 100 ms. A difference counts only when it's larger than the spread between the baseline's
own runs, so run the baseline 3+ times. Standard library only.
"""
import csv
import json
import pathlib
import statistics
import sys

COLUMNS = ("MsBetweenPresents", "FrameTime", "frame_ms", "frametime", "frameTimeMs", "ms")
SCALE = {"ms": 1.0, "us": 0.001, "ns": 0.000001}
METRICS = [("avg FPS", "avg", +1), ("1% low FPS", "low1", +1), ("P99 ms", "p99", -1), ("worst ms", "max", -1),
           (">50 ms", "over50", -1), (">100 ms", "over100", -1)]


def load(path, unit, process):
    p = pathlib.Path(path)
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    if p.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            data = next((data[k] for k in ("frames", "frameTimes", "frameTimesMs") if k in data), [])
        return [float(x) * SCALE[unit] for x in data]
    if p.suffix.lower() == ".csv" or "," in text.splitlines()[0]:
        rows = list(csv.DictReader(text.splitlines()))
        if not rows:
            return []
        col = next((c for c in COLUMNS if c in rows[0]), None)
        if col is None:
            sys.exit(f"{path}: no frame-time column (looked for {', '.join(COLUMNS)})")
        if process:
            rows = [r for r in rows if r.get("Application", "").lower() == process.lower()]
        out = []
        for r in rows:
            try:
                out.append(float(r[col]))
            except (TypeError, ValueError):
                pass
        return out
    return [float(x) * SCALE[unit] for x in text.split() if x.strip()]


def stats(frames, skip):
    if skip:
        t, i = 0.0, 0
        while i < len(frames) and t < skip * 1000:
            t += frames[i]
            i += 1
        frames = frames[i:]
    frames = [f for f in frames if f > 0]
    if len(frames) < 100:
        return None
    total = sum(frames)
    worst = sorted(frames, reverse=True)
    n1 = max(1, len(frames) // 100)
    return {"frames": len(frames), "seconds": total / 1000, "avg": len(frames) / (total / 1000),
            "low1": 1000 / statistics.fmean(worst[:n1]), "p99": worst[n1 - 1], "max": worst[0],
            "over50": sum(f > 50 for f in frames), "over100": sum(f > 100 for f in frames)}


def row(name, s):
    return (f"{name[:34]:34} {s['frames']:7} {s['seconds']:6.1f}s {s['avg']:8.1f} {s['low1']:9.1f} "
            f"{s['p99']:7.1f} {s['max']:8.1f} {s['over50']:6} {s['over100']:7}")


HEAD = f"{'run':34} {'frames':>7} {'time':>7} {'avg FPS':>8} {'1% low':>9} {'P99 ms':>7} {'worst ms':>8} {'>50ms':>6} {'>100ms':>7}"


def group(files, args):
    out = []
    for f in files:
        s = stats(load(f, args["unit"], args["process"]), args["skip"])
        if s is None:
            print(f"{f}: fewer than 100 frames after --skip; skipped")
            continue
        print(row(pathlib.Path(f).name, s))
        out.append(s)
    return out


def median(runs, key):
    return statistics.median(r[key] for r in runs)


def main(argv):
    args = {"skip": 0.0, "unit": "ms", "process": None}
    files, it = [], iter(argv)
    for a in it:
        if a == "--skip":
            args["skip"] = float(next(it))
        elif a == "--unit":
            args["unit"] = next(it)
        elif a == "--process":
            args["process"] = next(it)
        else:
            files.append(a)
    if not files:
        print(__doc__)
        return 2
    base_files = files[:files.index("vs")] if "vs" in files else files
    new_files = files[files.index("vs") + 1:] if "vs" in files else []
    print(HEAD)
    base = group(base_files, args)
    if not base:
        return 1
    if len(base) > 1:
        print(row(f"median of {len(base)} runs", {k: median(base, k) for k in base[0]}))
    if not new_files:
        return 0
    print()
    new = group(new_files, args)
    if not new:
        return 1
    if len(new) > 1:
        print(row(f"median of {len(new)} runs", {k: median(new, k) for k in new[0]}))
    print()
    if len(base) < 3:
        print(f"Only {len(base)} baseline run(s): the noise is unknown, so no verdict. Run the baseline 3+ times.")
    for label, key, better in METRICS:
        b, n = median(base, key), median(new, key)
        spread = max(r[key] for r in base) - min(r[key] for r in base)
        delta = n - b
        pct = f"{100 * delta / b:+.1f}%" if b else ""
        if len(base) < 3:
            verdict = ""
        elif abs(delta) <= spread:
            verdict = "within noise"
        else:
            verdict = "better" if delta * better > 0 else "WORSE"
        print(f"{label:11} {b:9.1f} -> {n:9.1f}  {delta:+9.1f} {pct:>8}  (baseline spread {spread:.1f})  {verdict}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
