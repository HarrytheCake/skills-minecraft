"""Hand inspection results to an outside agent for a written description, safely: build a scrubbed brief, run it
read-only, check the answer. The agent only reads and answers; this script writes every file. Standard library only.

    python scripts/agent_job.py brief <out folder> --name <job> --about "<what to describe>" --input <file> [--input …]
                                [--pack <instance folder>] [--model <model>] [--image-rights "<licence and source>"]
    python scripts/agent_job.py run <out folder>/jobs/<job> [--timeout 900]
    python scripts/agent_job.py check <out folder>/jobs/<job>

brief  makes <out>/jobs/<job>/: brief.md (task, rules, report format), inputs/ (copies of the --input files: .md,
       .txt and .png only) and job.json. Text is scrubbed first: the out folder's and --pack's absolute paths become
       relative; then any absolute path, e-mail address, UUID or the user's account name left in a file stops the
       brief (exit 1, every hit listed). Files that hold personal data by nature (options.txt, servers.dat,
       usercache.json, logs, …) are refused outright. PNG inputs are someone's art: they need --image-rights, a
       note saying which licence or permission allows sending them. It is scrubbed like the rest and recorded in
       job.json; the script doesn't judge it.
run    starts the Antigravity CLI (`agy`, found on PATH or in its default install folder) headless and read-only:
       `agy -p <prompt> --mode plan --output-format json` in the job folder, with `--model` only when job.json
       names one. Saves the raw answer as raw.json and its text as report.md. Without `agy`: exit 2 and the
       manual route (give brief.md + inputs/ to any agent, save its answer as report.md).
check  report.md has every section of the format, each rule names its source, and it has no absolute paths.
       PASS (exit 0) or FAIL (exit 1) with the reasons.
"""
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

SECTIONS = ["Palette", "Outline and shading", "Shape language", "Overlays and states", "Icon layout",
            "Multiblock look", "Multiblock layout", "Don'ts", "Open questions"]
REFUSED_NAMES = re.compile(r"^(options|optionsof|optionsshaders)\.txt$|^servers\.dat|^usercache\.json$|"
                           r"^usernamecache\.json$|^launcher_profiles.*\.json$|\.log(\.gz)?$|^latest\.log$|^instance\.cfg$",
                           re.I)
ABS_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s`'\")\]]*|(?<![\w.])/(?:home|Users|root|mnt|media)/[^\s`'\")\]]+")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
PROMPT = ("Read brief.md in the current folder and the files under inputs/ that it lists (look at the .png sheets "
          "too). Then reply with the report exactly in the format brief.md gives, and nothing else. Only read files: "
          "do not run shell commands, and do not create, change or delete any file.")

BRIEF = """# Job: {name}

You are describing the art style of Minecraft mod content from measurements a script took and contact sheets of
the textures. Your answer becomes one draft of a style guide that another agent reviews before anyone uses it.

## Task

{about}

## Rules

- Use only what the inputs show. Every rule ends with its source in square brackets: the input file and the
  folder, structure or number it rests on, e.g. `[textures/gtceu.md, block/casings: ring -13.5, framed 61%]` or a
  sheet cell `[sheets/gtceu/block_casings.png #12]`.
- Describe so that someone can draw new textures and design new multiblocks in this style: give numbers (colour
  counts, value ranges, outline darkness, sizes, shares) and how often a habit holds, not adjectives alone.
- Say what differs from vanilla Minecraft's look; skip what is the same.
- Never copy textures, names or text out of the inputs into the rules; describe them.
- When the inputs can't answer a section, write `not measured` there and add a question under Open questions.
- Write plain English, short bullets.

## Inputs

{inputs}

## Report format

Reply with exactly these sections, in this order, as Markdown headings (`## <name>`), each holding bullets:

{sections}
"""


def account_names():
    names = {os.environ.get(k, "") for k in ("USERNAME", "USER", "LOGNAME")}
    names.add(pathlib.Path.home().name)
    return {n for n in names if len(n) >= 3 and n.lower() not in ("user", "users", "root", "admin", "runner")}


def scrub(text, roots):
    for root in sorted(roots, key=lambda r: -len(r)):
        for variant in {root, root.replace("\\", "/"), root.replace("/", "\\")}:
            text = re.sub(re.escape(variant) + r"[\\/]?", "", text, flags=re.I)
    hits = [("path", m.group(0)) for m in ABS_PATH.finditer(text)]
    hits += [("e-mail", m.group(0)) for m in EMAIL.finditer(text)]
    hits += [("UUID", m.group(0)) for m in UUID.finditer(text)]
    for n in account_names():
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])", text, re.I):
            hits.append(("account name", n[:2] + "…"))
    return text, hits


def make_brief(out, name, about, inputs, pack, model, image_rights=None):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_\-]*", name):
        sys.exit("--name: lowercase letters, digits, - and _ only")
    job = out / "jobs" / name
    roots = [str(out.resolve())] + ([str(pathlib.Path(pack).resolve())] if pack else [])
    problems, staged = [], []
    for f in inputs:
        f = pathlib.Path(f)
        if REFUSED_NAMES.search(f.name):
            problems.append(f"{f.name}: refused (holds personal data by nature)")
            continue
        if f.suffix.lower() not in (".md", ".txt", ".png"):
            problems.append(f"{f.name}: only .md, .txt and .png inputs (the JSON reports are too big; give the .md)")
            continue
        if not f.is_file():
            problems.append(f"{f}: not found")
            continue
        try:
            rel = f.resolve().relative_to(out.resolve()).as_posix()
        except ValueError:
            rel = f.name
        if f.suffix.lower() == ".png":
            staged.append((rel, f, None))
            continue
        text, hits = scrub(f.read_text(encoding="utf-8", errors="replace"), roots)
        problems += [f"{rel}: {kind} {what}" for kind, what in hits]
        staged.append((rel, f, text))
    images = [rel for rel, _, text in staged if text is None]
    if images and not (image_rights or "").strip():
        problems.append(f"{', '.join(images)}: say what allows sending these images with --image-rights "
                        '"<art licence or permission, and where it is stated>", or leave them out')
    _, hits = scrub(about, roots)
    problems += [f"--about: {kind} {what}" for kind, what in hits]
    problems += [f"--image-rights: {kind} {what}" for kind, what in scrub(image_rights or "", roots)[1]]
    if problems:
        print("Brief not made: fix these at the source (or leave the file out) and run again:")
        print("\n".join(f"  - {p}" for p in problems))
        sys.exit(1)
    if job.exists():
        shutil.rmtree(job)
    (job / "inputs").mkdir(parents=True)
    for rel, f, text in staged:
        dest = job / "inputs" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if text is None:
            shutil.copyfile(f, dest)
        else:
            dest.write_text(text, encoding="utf-8")
    listing = "\n".join(f"- `inputs/{rel}`" for rel, _, _ in staged)
    (job / "brief.md").write_text(BRIEF.format(name=name, about=about.strip(), inputs=listing,
                                               sections="\n".join(f"- {s}" for s in SECTIONS)), encoding="utf-8")
    (job / "job.json").write_text(json.dumps({"name": name, "model": model, "inputs": [r for r, _, _ in staged],
                                              "image_rights": (image_rights or "").strip() or None,
                                              "created": datetime.datetime.now().isoformat(timespec="seconds")},
                                             indent=1), encoding="utf-8")
    print(f"brief ready: {job / 'brief.md'} ({len(staged)} inputs). Read it before running.")


def find_agy():
    for name in ("agy", "agy.exe"):
        p = shutil.which(name)
        if p:
            return p
    for base in (os.environ.get("LOCALAPPDATA"), str(pathlib.Path.home() / ".local" / "share")):
        if base:
            for name in ("agy.exe", "agy"):
                p = pathlib.Path(base) / "agy" / "bin" / name
                if p.exists():
                    return str(p)
    return None


def answer_text(raw):
    """The reply text from agy's JSON output; tolerant of its shape (a result object or a list of events)."""
    try:
        d = json.loads(raw)
    except ValueError:
        lines = [json.loads(x) for x in raw.splitlines() if x.strip().startswith("{")]
        d = lines[-1] if lines else raw
    if isinstance(d, str):
        return d
    if isinstance(d, list):
        d = d[-1] if d else {}
    for k in ("result", "response", "text", "output", "content", "message"):
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, str) and v.strip():
            return v
        if isinstance(v, dict):
            t = answer_text(json.dumps(v))
            if t:
                return t
    return ""


def run(job, timeout):
    meta = json.loads((job / "job.json").read_text(encoding="utf-8"))
    agy = find_agy()
    if not agy:
        print("No `agy` found. Manual route: give brief.md and the inputs/ folder to any agent, ask it to answer "
              f"as brief.md says, and save its answer as {job / 'report.md'}; then run `check`.")
        sys.exit(2)
    cmd = [agy, "-p", PROMPT, "--mode", "plan", "--output-format", "json", "--print-timeout", f"{timeout}s"]
    if meta.get("model"):
        cmd += ["--model", meta["model"]]
    print(f"running agy (read-only plan mode) in {job} …", flush=True)
    p = subprocess.run(cmd, cwd=job, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout + 60)
    (job / "raw.json").write_text(p.stdout, encoding="utf-8")
    text = answer_text(p.stdout)
    if p.returncode != 0 or not text:
        try:
            denied = [a.get("display_name") or a.get("action") for a in json.loads(p.stdout).get("denied_actions", [])]
        except (ValueError, AttributeError):
            denied = []
        if denied:  # read-only mode held; the agent tried a tool it may not use: running again usually works
            print(f"agy tried {', '.join(denied)}, which plan mode refuses; no answer. Run again (never widen its permissions).")
        print(f"agy ended with code {p.returncode}; no answer text. raw.json kept. stderr:\n{p.stderr[-2000:]}")
        sys.exit(1)
    (job / "report.md").write_text(text.strip() + "\n", encoding="utf-8")
    print(f"report: {job / 'report.md'}")
    check(job)


def check(job):
    f = job / "report.md"
    if not f.exists():
        print(f"FAIL: no {f}")
        sys.exit(1)
    text = f.read_text(encoding="utf-8")
    heads = [h.strip() for h in re.findall(r"^##\s+(.+)$", text, re.M)]
    fails = [f"missing section: {s}" for s in SECTIONS if not any(h.lower().startswith(s.lower()) for h in heads)]
    unsourced = []
    current = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+)$", line)
        if m:
            current = m.group(1).strip()
            continue
        if re.match(r"^\s*[-*]\s+\S", line) and current and not current.lower().startswith("open questions"):
            if "[" not in line and "not measured" not in line.lower():
                unsourced.append(f"{current}: {line.strip()[:80]}")
    if unsourced:
        fails.append(f"{len(unsourced)} rules without a [source]: " + "; ".join(unsourced[:5]))
    if ABS_PATH.search(text):
        fails.append("absolute path in the report")
    print(("FAIL: " + "\n  ".join([""] + fails)) if fails else
          f"PASS: {len(heads)} sections, every rule sourced. Now review it against the inputs before using it.")
    sys.exit(1 if fails else 0)


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        sys.exit(__doc__)
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    if argv[0] == "brief":
        inputs = [argv[i + 1] for i, a in enumerate(argv) if a == "--input"]
        if "--name" not in argv or "--about" not in argv or not inputs:
            sys.exit("brief needs --name, --about and at least one --input\n" + __doc__)
        make_brief(pathlib.Path(argv[1]), opt("--name"), opt("--about"), inputs, opt("--pack"), opt("--model"),
                   opt("--image-rights"))
    elif argv[0] == "run":
        run(pathlib.Path(argv[1]), int(opt("--timeout", "900")))
    elif argv[0] == "check":
        check(pathlib.Path(argv[1]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
