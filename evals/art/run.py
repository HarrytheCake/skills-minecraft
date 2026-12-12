"""Run the art comparison: the same model and prompt with no skills (A), the vanilla art skills (B), and the art
skills with the mod style files (C). Dev tooling for this repo, not part of any skill. Needs Claude Code (`claude`).

    python evals/art/run.py prepare <work>                 # build the B and C plugins under <work>/plugins
    python evals/art/run.py probe <work>                   # each condition lists the skills it sees (cheap model)
    python evals/art/run.py run <work> [--runs 3] [--jobs 3] [--model claude-opus-5-5] [--only id,id]

<work> is a folder outside this repo (each run works in <work>/runs/<task>/<cond>-<n>/ and must not see the repo).
Isolation, same for every condition: --setting-sources project (no user plugins, settings or memory),
--strict-mcp-config (no MCP servers), a fresh folder (no agent file), web tools off, the same allowed tools.
B and C add one plugin with --plugin-dir: minecraft-style-art + mc-gui-design, B without the style files and
without the lines that point at them. A run is skipped when its out.png exists, so `run` resumes.
"""
import concurrent.futures as cf
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
CONDS = ("A", "B", "C")
VANILLA_DESC = ("Use when creating, critiquing or fixing Minecraft-style (vanilla-look) models and pixel textures: "
                "items, blocks, entities, Blockbench models and UVs.")


def prepare(work):
    for cond in ("B", "C"):
        root = work / "plugins" / cond / "mc-art-eval"
        if root.exists():
            shutil.rmtree(root)
        (root / ".claude-plugin").mkdir(parents=True)
        shutil.copytree(REPO / "skills/art/minecraft-style-art", root / "skills/minecraft-style-art",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(REPO / "skills/beta/mc-gui-design", root / "skills/mc-gui-design",
                        ignore=shutil.ignore_patterns("__pycache__"))
        if cond == "B":
            art = root / "skills/minecraft-style-art"
            shutil.rmtree(art / "styles")
            s = (art / "SKILL.md").read_text(encoding="utf-8")
            s = re.sub(r'^description: ".*"$', f'description: "{VANILLA_DESC}"', s, count=1, flags=re.M)
            s = re.sub(r"\n\n\*\*Mod styles:\*\*.*?(?=\n\n\*\*Terms:\*\*)", "", s, count=1, flags=re.S)
            assert "styles/" not in s, "B still mentions the style files"
            (art / "SKILL.md").write_text(s, encoding="utf-8")
            g = root / "skills/mc-gui-design/SKILL.md"
            t = g.read_text(encoding="utf-8")
            t = re.sub(r" A screen that belongs to a mod with its own look.*?too\.", "", t, count=1, flags=re.S)
            assert "styles/" not in t, "B's mc-gui-design still points at the style files"
            g.write_text(t, encoding="utf-8")
        (root / ".claude-plugin/plugin.json").write_text(json.dumps({
            "name": "mc-art-eval", "version": "0.0.0", "description": f"Art comparison, condition {cond}",
            "skills": ["./skills/minecraft-style-art", "./skills/mc-gui-design"]}, indent=1), encoding="utf-8")
    print(f"plugins ready in {work / 'plugins'}")


def claude_cmd(cond, work, prompt, model, stream=True):
    exe = shutil.which("claude") or shutil.which("claude.exe") or shutil.which("claude.cmd")
    if not exe:
        sys.exit("`claude` not found on PATH")
    cmd = [exe, "-p", prompt, "--model", model, "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "acceptEdits",
           "--allowedTools", "Read", "Write", "Edit", "Glob", "Grep", "Skill",
           "Bash(python:*)", "Bash(python3:*)", "Bash(py:*)",
           "--disallowedTools", "WebFetch", "WebSearch", "Agent", "Task"]
    cmd += ["--output-format", "stream-json", "--verbose"] if stream else ["--output-format", "json"]
    if cond != "A":
        cmd += ["--plugin-dir", str(work / "plugins" / cond / "mc-art-eval")]
    return cmd


def probe(work):
    for cond in CONDS:
        d = work / "probe" / cond
        d.mkdir(parents=True, exist_ok=True)
        p = subprocess.run(claude_cmd(cond, work, "List every skill you can invoke, one name per line. Do nothing else.",
                                      "haiku", stream=False),
                           cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        try:
            text = json.loads(p.stdout).get("result", "")
        except ValueError:
            text = p.stdout[-500:] + p.stderr[-500:]
        print(f"== {cond}\n{text.strip()}\n")


def one(work, task, cond, n, model, template):
    d = work / "runs" / task["id"] / f"{cond}-{n}"
    if (d / "out.png").exists():
        return f"{task['id']} {cond}-{n}: kept"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    shutil.copyfile(HERE / "pngtool.py", d / "pngtool.py")
    t0 = time.time()
    try:
        p = subprocess.run(claude_cmd(cond, work, template.format(prompt=task["prompt"]), model), cwd=d,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
        out, err = p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        out, err = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
    (d / "transcript.jsonl").write_text(out, encoding="utf-8")
    skills, reads, result = [], [], {}
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "result":
            result = ev
        for c in (ev.get("message") or {}).get("content", []) if isinstance(ev.get("message"), dict) else []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                if c.get("name") == "Skill":
                    skills.append(c.get("input", {}).get("skill") or c.get("input", {}).get("command"))
                elif c.get("name") == "Read":
                    reads.append(pathlib.PurePath(c.get("input", {}).get("file_path", "")).name)
    meta = {"task": task["id"], "cond": cond, "run": n, "model": model, "seconds": round(time.time() - t0),
            "ok": (d / "out.png").exists(), "skills_used": skills, "files_read": reads,
            "turns": result.get("num_turns"), "cost_usd": result.get("total_cost_usd"), "error": err[-400:] if err else ""}
    (d / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return f"{task['id']} {cond}-{n}: {'ok' if meta['ok'] else 'NO out.png'} in {meta['seconds']} s, skills {skills or '-'}"


def run(work, runs, jobs, model, only):
    spec = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    tasks = [t for t in spec["tasks"] if not only or t["id"] in only]
    if not (work / "plugins" / "C").exists():
        prepare(work)
    order = [(t, c, n) for n in range(1, runs + 1) for t in tasks for c in CONDS]  # interleaved: no condition runs all at once
    with cf.ThreadPoolExecutor(jobs) as ex:
        for f in cf.as_completed([ex.submit(one, work, t, c, n, model, spec["prompt_template"]) for t, c, n in order]):
            print(f.result(), flush=True)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) < 2 or argv[0] not in ("prepare", "probe", "run"):
        sys.exit(__doc__)
    work = pathlib.Path(argv[1]).resolve()
    if REPO in work.parents or work == REPO:
        sys.exit("<work> must be outside the repo, or the runs could read the skills")
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[0] == "prepare":
        prepare(work)
    elif argv[0] == "probe":
        if not (work / "plugins" / "C").exists():
            prepare(work)
        probe(work)
    else:
        run(work, int(opt("--runs", "3")), int(opt("--jobs", "3")), opt("--model", "claude-opus-5-5"),
            set(opt("--only", "").split(",")) - {""})


if __name__ == "__main__":
    main(sys.argv[1:])
