"""Run the art comparison: the same model and prompt with no skills (A), the vanilla art skills (B), and the art
skills with the mod style files (C). Dev tooling for this repo, not part of any skill. Needs Claude Code (`claude`).

    python evals/art/run.py prepare <work>                 # build the B and C plugins under <work>/plugins
    python evals/art/run.py probe <work>                   # each condition lists the skills it sees (cheap model)
    python evals/art/run.py run <work> [--runs 3] [--jobs 3] [--model claude-opus-5-5] [--only id,id]
    python evals/art/run.py probe|run <work> --agent codex [--model gpt-6.3-astra] [--effort medium] ...

--agent codex runs OpenAI's Codex CLI (`codex exec`; found on PATH or in the VS Code extension) instead: no user
config, rules or memory, web/image generation/browser/apps/plugins/subagents and its imagegen skill off, writes only
in the run folder. B's and C's skills go in <work>/codex/<cond>/.agents/skills/ (a git root above the run folders).

<work> is a folder outside this repo (each run works in <work>/runs/<task>/<cond>-<n>/ and must not see the repo).
Isolation, same for every condition: --setting-sources project (no user plugins, settings or memory),
--strict-mcp-config (no MCP servers), a fresh folder (no agent file), web tools off, the same allowed tools.
B and C add one plugin with --plugin-dir: minecraft-style-art + mc-gui-design, B without the style files and
without the lines that point at them. A run is skipped when its out.png exists, so `run` resumes.
"""
import concurrent.futures as cf
import json
import os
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


def codex_exe():
    exe = shutil.which("codex") or shutil.which("codex.exe")
    if not exe:  # the VS Code / VSCodium Codex extension ships the CLI
        found = sorted(p for ext in (".vscode-oss", ".vscode") for p in
                       (pathlib.Path.home() / ext / "extensions").glob("openai.chatgpt-*/bin/*/codex*")
                       if p.name in ("codex", "codex.exe"))
        exe = str(found[-1]) if found else None
    if not exe:
        sys.exit("`codex` not found on PATH or in a VS Code extension folder")
    return exe


def codex_root(work, cond):
    """<work>/codex/<cond>/ is a git root; Codex finds B's and C's skills in its .agents/skills/ (no --plugin-dir)."""
    root = work / "codex" / cond
    if not (root / ".git").exists():
        root.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        if cond != "A":
            shutil.copytree(work / "plugins" / cond / "mc-art-eval" / "skills", root / ".agents" / "skills")
    return root


def codex_cmd(prompt, model, effort, last_file):
    """Same isolation idea as claude_cmd: no user config, rules or memory; no web, image generation, browser,
    computer use, apps, plugins or subagents; the built-in imagegen skill off; writes only in the run folder."""
    imagegen = pathlib.Path(os.environ.get("CODEX_HOME", pathlib.Path.home() / ".codex")) / "skills/.system/imagegen/SKILL.md"
    cmd = [codex_exe(), "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--json",
           "-m", model, "-c", f"model_reasoning_effort={effort}", "-c", 'web_search="disabled"',
           "-c", 'approval_policy="never"', "-s", "workspace-write",
           "-c", f'skills.config=[{{path="{imagegen.as_posix()}",enabled=false}}]', "-o", str(last_file)]
    if os.name == "nt":
        cmd += ["-c", 'windows.sandbox="elevated"']
    for f in ("image_generation", "plugins", "apps", "browser_use", "browser_use_external", "computer_use",
              "in_app_browser", "multi_agent"):
        cmd += ["--disable", f]
    return cmd + [prompt]


def one_codex(work, task, cond, n, model, effort, template):
    d = work / "runs" / task["id"] / f"{cond}-{n}"
    if (d / "out.png").exists():
        return f"{task['id']} {cond}-{n}: kept"
    cwd = codex_root(work, cond) / f"{task['id']}-{n}"
    for x in (d, cwd):
        if x.exists():
            shutil.rmtree(x)
    cwd.mkdir(parents=True)
    shutil.copyfile(HERE / "pngtool.py", cwd / "pngtool.py")
    t0 = time.time()
    try:
        p = subprocess.run(codex_cmd(template.format(prompt=task["prompt"]), model, effort, cwd.parent / f"{cwd.name}.last.txt"),
                           cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=1500)
        out, err = p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        out, err = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
    shutil.copytree(cwd, d)
    (d / "transcript.jsonl").write_text(out, encoding="utf-8")
    skills, reads, usage, tools = [], [], {}, []
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        usage = ev.get("usage") or usage
        it = ev.get("item") or {}
        if ev.get("type") != "item.completed":
            continue
        if it.get("type") == "command_execution":
            c = it.get("command") or ""
            skills += [s for s in re.findall(r"\.agents[/\\]+skills[/\\]+([\w-]+)[/\\]+SKILL\.md", c) if s not in skills]
            reads += [f for f in re.findall(r"([\w-]+\.md)\b", c) if f not in reads]
        elif it.get("type") not in ("agent_message", "reasoning"):
            tools.append(it.get("tool") or it.get("type"))
    meta = {"task": task["id"], "cond": cond, "run": n, "agent": "codex", "model": model, "effort": effort,
            "seconds": round(time.time() - t0), "ok": (d / "out.png").exists(), "skills_used": skills,
            "files_read": reads, "other_tools": tools, "usage": usage, "cost_usd": None,
            "error": "" if (d / "out.png").exists() and "ERROR" not in err else err[-400:]}
    (d / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return f"{task['id']} {cond}-{n}: {'ok' if meta['ok'] else 'NO out.png'} in {meta['seconds']} s, skills {skills or '-'}"


def probe_codex(work, model):
    for cond in CONDS:
        d = codex_root(work, cond) / "probe"
        d.mkdir(exist_ok=True)
        last = d.parent / "probe.last.txt"
        subprocess.run(codex_cmd("List the names of every skill available to you, one per line. Do nothing else.",
                                 model, "low", last), cwd=d, stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        print(f"== {cond}\n{last.read_text(encoding='utf-8').strip() if last.exists() else '(no answer)'}\n")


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


def run(work, runs, jobs, model, only, agent="claude", effort="medium"):
    spec = json.loads((HERE / "tasks.json").read_text(encoding="utf-8"))
    tasks = [t for t in spec["tasks"] if not only or t["id"] in only]
    if not (work / "plugins" / "C").exists():
        prepare(work)
    order = [(t, c, n) for n in range(1, runs + 1) for t in tasks for c in CONDS]  # interleaved: no condition runs all at once
    if agent == "codex":
        for c in CONDS:
            codex_root(work, c)  # set up before the threads start
        job = lambda t, c, n: one_codex(work, t, c, n, model, effort, spec["prompt_template"])
    else:
        job = lambda t, c, n: one(work, t, c, n, model, spec["prompt_template"])
    with cf.ThreadPoolExecutor(jobs) as ex:
        for f in cf.as_completed([ex.submit(job, t, c, n) for t, c, n in order]):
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
        if opt("--agent", "claude") == "codex":
            probe_codex(work, opt("--model", "gpt-5.6-luna"))
        else:
            probe(work)
    else:
        agent = opt("--agent", "claude")
        run(work, int(opt("--runs", "3")), int(opt("--jobs", "3")),
            opt("--model", "gpt-6.3-astra" if agent == "codex" else "claude-opus-5-5"),
            set(opt("--only", "").split(",")) - {""}, agent, opt("--effort", "medium"))


if __name__ == "__main__":
    main(sys.argv[1:])
