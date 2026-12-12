"""Check every skill against the Agent Skills format, so it loads in Claude Code, Codex, Copilot, Gemini CLI,
Antigravity, DeepSeek Harness and the agents `npx skills` installs for.

    python scripts/check_skills.py

Checks per skill folder (any folder under skills/ that holds a SKILL.md):
  - frontmatter between --- lines at the top, with `name` and `description`; values with ': ' quoted (strict YAML)
  - `name` = the folder name, lowercase letters/digits/hyphens, at most 64 characters
  - `description` non-empty, at most 1024 characters, one line
  - only known frontmatter keys (the standard's plus the invocation keys Claude Code and DSH read)
  - names unique across buckets (agents that install skills flat would clash otherwise)
  - links to files inside the skill folder point at files that exist
  - scripts with the same file name in several skills are identical copies
And for the repo:
  - .claude-plugin/plugin.json lists exactly the skill folders, its version matches marketplace.json, and
    .antigravity-plugin/plugin.json (Antigravity's copy) has the same name, version and skill list
  - the README and every translation (README.<lang>.md) link every skill
  - nothing `git add -A` would publish is build output (.pyc, __pycache__, .class, .jar) or holds an absolute
    local path (C:\\…, /home/…, /Users/…)
Exit code 1 on any error. Standard library only.
"""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KNOWN_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools",
              "disable-model-invocation", "user-invocable", "whenToUse"}
LINK = re.compile(r"\]\(([^)#\s]+)(#[^)]*)?\)")

errors = []


def err(path, msg):
    errors.append(f"{path.relative_to(ROOT).as_posix()}: {msg}")


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        err(path, "no frontmatter (must start with ---)")
        return {}, text
    lines = text.splitlines()
    try:
        end = lines.index("---", 1)
    except ValueError:
        err(path, "frontmatter not closed with ---")
        return {}, text
    fields = {}
    for line in lines[1:end]:
        if not line.strip() or line.startswith((" ", "\t", "#")):
            continue  # nested values (metadata) and comments
        key, sep, value = line.partition(":")
        if not sep:
            err(path, f"frontmatter line without a key: {line!r}")
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif value and (": " in value or " #" in value or value[0] in "&*!|>%@`{[\"'"):
            # strict YAML parsers (npx skills, Gemini CLI, dsh) reject or misread this; Claude Code tolerates it
            err(path, f"frontmatter {key.strip()!r} needs quotes (contains ': ', ' #' or starts with a YAML symbol)")
        fields[key.strip()] = value
    return fields, "\n".join(lines[end + 1:])


skill_files = sorted((ROOT / "skills").rglob("SKILL.md"))
seen = {}
for skill_md in skill_files:
    folder = skill_md.parent
    fields, body = frontmatter(skill_md)
    name, desc = fields.get("name", ""), fields.get("description", "")
    if not name:
        err(skill_md, "missing name")
    elif name != folder.name:
        err(skill_md, f"name {name!r} differs from folder {folder.name!r}")
    elif not NAME.match(name) or len(name) > 64:
        err(skill_md, f"name {name!r} must be lowercase letters/digits/hyphens, at most 64 characters")
    if name in seen:
        err(skill_md, f"name {name!r} also used by {seen[name]}")
    seen[name] = folder.relative_to(ROOT).as_posix()
    if not desc:
        err(skill_md, "missing description")
    elif len(desc) > 1024:
        err(skill_md, f"description is {len(desc)} characters (max 1024)")
    for key in fields:
        if key not in KNOWN_KEYS:
            err(skill_md, f"unknown frontmatter key {key!r}")
    for target, _ in LINK.findall(body):
        if re.match(r"^[a-z]+:", target):
            continue  # URLs
        if not (folder / target).resolve().exists():
            err(skill_md, f"link to missing file {target}")
        elif not (folder / target).resolve().is_relative_to(folder.resolve()):
            err(skill_md, f"link {target} leaves the skill folder (installers copy one folder at a time)")

# a script that two skills both need is copied into each (installers copy one folder at a time):
# same file name under scripts/ in two skills = the copies must be identical
copies = {}
for f in sorted((ROOT / "skills").glob("*/*/scripts/*")):
    if f.is_file() and f.suffix != ".pyc":
        copies.setdefault(f.name, []).append(f)
for name, files in copies.items():
    if len(files) > 1 and len({f.read_bytes().replace(b"\r\n", b"\n") for f in files}) > 1:
        err(files[0], f"differs from {', '.join(x.relative_to(ROOT).as_posix() for x in files[1:])}: "
                      "shared scripts are edited in one place and copied to the others")

plugin_path = ROOT / ".claude-plugin" / "plugin.json"
market_path = ROOT / ".claude-plugin" / "marketplace.json"
plugin = json.loads(plugin_path.read_text(encoding="utf-8"))
listed = {pathlib.PurePosixPath(p).as_posix().lstrip("./") for p in plugin.get("skills", [])}
actual = {f.parent.relative_to(ROOT).as_posix() for f in skill_files}
for missing in sorted(actual - listed):
    err(plugin_path, f"skill folder not listed: {missing}")
for extra in sorted(listed - actual):
    err(plugin_path, f"listed folder has no SKILL.md: {extra}")
market = json.loads(market_path.read_text(encoding="utf-8"))
for entry in market.get("plugins", []):
    if entry.get("name") == plugin["name"] and entry.get("version", plugin["version"]) != plugin["version"]:
        err(market_path, f"version {entry.get('version')} differs from plugin.json {plugin['version']}")
ag_path = ROOT / ".antigravity-plugin" / "plugin.json"  # Antigravity (agy) reads its own copy of the manifest
if ag_path.exists():
    ag = json.loads(ag_path.read_text(encoding="utf-8"))
    for key in ("name", "version", "skills"):
        if ag.get(key) != plugin.get(key):
            err(ag_path, f"{key!r} differs from .claude-plugin/plugin.json (keep the two manifests in step)")

for readme_path in [ROOT / "README.md", *sorted(ROOT.glob("README.*.md"))]:  # every translation too
    readme = readme_path.read_text(encoding="utf-8")
    for folder in sorted(actual):
        if f"({folder}/SKILL.md)" not in readme:
            err(readme_path, f"no link to {folder}/SKILL.md")

# What `git add -A` would publish: no build output, no paths from the machine it was written on
try:
    out = subprocess.run(["git", "-c", f"safe.directory={ROOT.as_posix()}", "ls-files", "--cached", "--others",
                          "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    publish = [ROOT / p for p in out.splitlines() if (ROOT / p).is_file()]
except (OSError, subprocess.CalledProcessError):
    publish = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
BUILD_OUTPUT = (".pyc", ".pyo", ".class", ".jar", ".DS_Store")
LOCAL_PATH = re.compile(r"\b[A-Za-z]:[\\/]+[A-Za-z]|(?<![\w.])/(?:home|Users)/[A-Za-z]")
for p in publish:
    if p.name.endswith(BUILD_OUTPUT) or "__pycache__" in p.parts:
        err(p, "build output (compiled files embed local paths): delete it; .gitignore should cover it")
    elif p.suffix in (".md", ".py", ".json", ".yml", ".yaml", ".txt", ".toml", ".sh", ".cmd", "") or p.name == "NOTICE":
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if LOCAL_PATH.search(line):
                err(p, f"line {n}: an absolute local path; use a placeholder like <instance>/mods")
                break

if errors:
    print("\n".join(errors))
    print(f"\n{len(errors)} problem(s) in {len(skill_files)} skills")
    sys.exit(1)
print(f"{len(skill_files)} skills OK")
