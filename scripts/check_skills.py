"""Check every skill against the Agent Skills format, so it loads in Claude Code, Codex, Copilot, Gemini CLI,
Antigravity, DeepSeek Harness and the agents `npx skills` installs for.

    python scripts/check_skills.py [--triggers lite|full]

With --triggers, report character counts of names and descriptions after validation (JSON, not tokens).

Checks per skill folder (any folder under skills/ that holds a SKILL.md):
  - frontmatter between --- lines at the top, with `name` and `description`; values with ': ' quoted (strict YAML)
  - `name` = the folder name, lowercase letters/digits/hyphens, at most 64 characters
  - `description` non-empty, at most 1024 characters, one line
  - only known frontmatter keys (the standard's plus the invocation keys Claude Code and DSH read), each once
  - names unique across buckets (agents that install skills flat would clash otherwise)
  - links to files inside the skill folder point at files that exist
  - scripts with the same file name in several skills are identical copies
And for the repo:
  - each plugin lists exactly its own skill folders, agrees with its mirror and marketplace entry,
    and Full adds the creator skills to Lite without duplicates
  - the README and every translation (README.<lang>.md) link every skill
  - nothing `git add -A` would publish is build output (.pyc, __pycache__, .class, .jar) or holds an absolute
    local path (C:\\…, /home/…, /Users/…)
Exit code 1 on any error. Standard library only.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from export_profile import NAME, PLUGINS, plugin_skills, portable_files, profile_skills

parser = argparse.ArgumentParser(description='Check skill format, packaging and repository hygiene.')
parser.add_argument('--triggers', choices=('lite', 'full'),
                    help='on success, report name + description character counts as JSON (not tokens)')
args = parser.parse_args()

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
        if key.strip() in fields:
            # YAML parsers differ: some keep the last value, some the first, strict ones refuse the file
            err(path, f"frontmatter key {key.strip()!r} appears more than once")
            continue
        fields[key.strip()] = value
    return fields, "\n".join(lines[end + 1:])


def read_manifest(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
        err(path, "expected an object")
    except (OSError, ValueError) as exc:
        err(path, str(exc))
    return {}


market_path = ROOT / ".claude-plugin/marketplace.json"
entries = read_manifest(market_path).get("plugins", [])
if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
    err(market_path, "expected a list of plugins")
    entries = []
if len(entries) != len(PLUGINS) or {e.get("name") for e in entries} != set(PLUGINS):
    err(market_path, "expected one entry per profile plugin")

skill_files = []
for plugin_name, source in PLUGINS.items():
    base = ROOT / source
    path = base / ".claude-plugin/plugin.json"
    plugin = read_manifest(path)
    mirror = base / ".antigravity-plugin/plugin.json"
    if read_manifest(mirror) != plugin:
        err(mirror, "differs from plugin.json")
    if plugin.get("name") != plugin_name or not plugin.get("version"):
        err(path, f"expected {plugin_name} and a version")
    for entry in entries:
        if entry.get("name") == plugin_name:
            if entry.get("source") != source or entry.get("version") != plugin.get("version"):
                err(market_path, f"wrong source or version for {plugin_name}")
            if 'skills' in entry or 'mcpServers' in entry or 'dependencies' in entry:
                err(market_path, 'declare components in the plugin, not the marketplace')
    if plugin_name == 'mc-modding' and plugin.get('dependencies'):
        err(path, 'Lite must install independently of other plugins')
    if (base / '.mcp.json').exists() or 'mcpServers' in plugin:
        err(path, "MCP setup must be opt-in, not loaded on plugin install")
    actual = {p.parent for p in (base / 'skills').rglob('SKILL.md')}
    skill_files.extend(sorted(folder / 'SKILL.md' for folder in actual))
    try:
        listed = set(plugin_skills(base, plugin).values())
        for missing in sorted(actual - listed):
            err(path, f"skill folder not listed: {missing.relative_to(base)}")
        for folder in listed:
            portable_files(folder)
    except (ValueError, OSError) as exc:
        err(path, str(exc))

seen = {}
trigger_chars = {}
for skill_md in skill_files:
    folder = skill_md.parent
    fields, body = frontmatter(skill_md)
    name, desc = fields.get("name", ""), fields.get("description", "")
    if not name:
        err(skill_md, "missing name")
    elif name != folder.name:
        err(skill_md, f"name {name!r} differs from folder {folder.name!r}")
    elif not NAME.fullmatch(name) or len(name) > 64:
        err(skill_md, f"name {name!r} must be lowercase letters/digits/hyphens, at most 64 characters")
    if name in seen:
        err(skill_md, f"name {name!r} also used by {seen[name]}")
    seen[name] = folder.relative_to(ROOT).as_posix()
    trigger_chars[name] = len(name) + len(desc)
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
for skill in skill_files:
    for f in sorted(skill.parent.glob('scripts/*')):
        if f.is_file() and f.suffix != '.pyc':
            copies.setdefault(f.name, []).append(f)
for name, files in copies.items():
    if len(files) > 1 and len({f.read_bytes().replace(b"\r\n", b"\n") for f in files}) > 1:
        err(files[0], f"differs from {', '.join(x.relative_to(ROOT).as_posix() for x in files[1:])}: "
                      "shared scripts are edited in one place and copied to the others")

actual = {f.parent.relative_to(ROOT).as_posix() for f in skill_files}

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
    elif p.suffix.lower() in (".md", ".py", ".json", ".yml", ".yaml", ".txt", ".toml", ".sh", ".cmd", "",
                              ".java", ".gradle", ".properties") or p.name == "NOTICE":
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if LOCAL_PATH.search(line):
                err(p, f"line {n}: an absolute local path; use a placeholder like <instance>/mods")
                break

if errors:
    print("\n".join(errors))
    print(f"\n{len(errors)} problem(s) in {len(skill_files)} skills")
    sys.exit(1)
if args.triggers:
    counts = {name: trigger_chars[name] for name in profile_skills(ROOT, args.triggers)}
    print(json.dumps(dict(profile=args.triggers, total_characters=sum(counts.values()),
                          characters_by_skill=counts), indent=2))
else:
    print(f"{len(skill_files)} skills OK")
