"""Check a mod or modpack repo's release setup before the first automated release, and after changing it.

    python scripts/ci_check.py [repo folder]      (default: the current folder; Python 3.11+ for tomllib)

What it looks at (ERR = will leak or break a release, WARN = risky, INFO = facts):
  repo       built jars tracked by git (the Gradle wrapper jar is fine); a token committed in any tracked
             text file (Modrinth mrp_, GitHub ghp_/github_pat_, GitLab glpat-); build/ not git-ignored
  workflows  (.github/workflows/*.yml) a token written inline instead of ${{ secrets.X }}; secrets echoed;
             pull_request_target; actions without a version or on a branch (@main); no top-level permissions;
             a publish step (mc-publish, gh release create, Modrinth/CurseForge upload) in a workflow that pull
             requests also trigger, with no `if:` guard on the event, branch or tag
  gradle     the version property the release reads (mod_version / version), once
  packwiz    pack.toml [index] hash = index.toml; every index entry's hash = the file (packwiz refresh
             needed?); metafiles' download hosts vs the .mrpack allow-list (cdn.modrinth.com, github.com,
             raw.githubusercontent.com, gitlab.com); .gitattributes keeping pack files byte-exact
Nothing is sent anywhere. Exit code 1 on any ERR. Standard library only.
"""
import hashlib
import pathlib
import re
import subprocess
import sys
import urllib.parse

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None

TOKEN = re.compile(r"\b(mrp_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{20,})")
PUBLISH = re.compile(r"mc-publish|gh release (create|upload)|api\.modrinth\.com|modrinth_publish|minotaur|"
                     r"curseforge.*upload|publishMods|publishModrinth|curseforge\b.*gradle|\bmodrinth\b.*gradlew")
MRPACK_HOSTS = {"cdn.modrinth.com", "github.com", "raw.githubusercontent.com", "gitlab.com"}
out = {"ERR": [], "WARN": [], "INFO": []}


def say(level, msg):
    out[level].append(msg)


def git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, encoding="utf-8",
                              errors="replace", timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def check_repo(root):
    tracked = [t for t in git(root, "ls-files", "-z").split("\0") if t]
    if not tracked:
        if (root / ".git").exists():
            say("WARN", "git listed no files here: if git says 'dubious ownership', the drive doesn't record owners "
                        "(add it to safe.directory); repo checks skipped")
        else:
            say("INFO", "not a git repo (or git missing): repo checks skipped")
        return
    jars = [t for t in tracked if t.endswith(".jar") and not t.endswith("gradle/wrapper/gradle-wrapper.jar")]
    for j in jars:
        say("ERR", f"{j}: built jar tracked by git; CI builds jars, releases carry them (remove it, git-ignore it)")
    for t in tracked:
        p = root / t
        if p.suffix.lower() in (".png", ".jar", ".zip", ".ogg", ".nbt", ".mrpack", ".ico", ".jpg") or not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        m = TOKEN.search(text)
        if m:
            say("ERR", f"{t}: looks like a committed token ({m.group(1)[:6]}...): revoke it now, then remove it from history")
    ignore = root / ".gitignore"
    if (root / "build.gradle").exists() or (root / "build.gradle.kts").exists() or (root / "settings.gradle").exists():
        if not ignore.exists() or not re.search(r"^/?build/?$|^\*\*/build/?$", ignore.read_text(encoding="utf-8"), re.M):
            say("WARN", ".gitignore doesn't ignore build/: built jars end up in commits")


def check_workflows(root):
    wf_dir = root / ".github" / "workflows"
    files = sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))) if wf_dir.exists() else []
    if not files:
        say("INFO", "no .github/workflows: nothing builds or releases automatically yet")
        return
    for f in files:
        name = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()
        on_block = re.search(r"^[\"']?on[\"']?:\s*(.*?)(?=^\S)", text + "\nx", re.M | re.S)
        triggers = on_block.group(0) if on_block else ""
        if "pull_request_target" in triggers:
            say("WARN", f"{name}: pull_request_target runs fork code with your secrets: use pull_request")
        if not re.search(r"^permissions:", text, re.M):
            say("WARN", f"{name}: no top-level `permissions:`; give the default token read, and write only to the job that releases")
        for i, line in enumerate(lines, 1):
            s = line.strip()
            m = re.match(r"-?\s*uses:\s*([^\s#]+)", s)
            if m and not m.group(1).startswith("./"):
                ref = m.group(1).partition("@")[2]
                if not ref:
                    say("ERR", f"{name}:{i}: {m.group(1)} has no version (@v4, a tag or a commit)")
                elif ref in ("main", "master", "dev"):
                    say("WARN", f"{name}:{i}: {m.group(1)} follows a branch; pin a release tag or commit")
            if re.search(r"(token|password|api[-_]?key)\s*:\s*['\"]?[A-Za-z0-9_\-]{16,}", s, re.I) and "${{" not in s:
                say("ERR", f"{name}:{i}: a token written into the workflow; use ${{{{ secrets.NAME }}}}")
            kv = re.match(r"^(?:-\s+)?([A-Za-z0-9_-]+):\s+(.*)$", s)
            if kv and not s.startswith("#"):
                value = re.split(r"\s#", kv.group(2), maxsplit=1)[0]
                if value and value[0] not in "'\"|>{[&*!" and ": " in value:
                    say("ERR", f"{name}:{i}: `{kv.group(1)}:` value has ': ' without quotes: invalid YAML, GitHub "
                               "rejects the workflow (quote it, or use a | block)")
            if re.search(r"(echo|printf).*\$\{\{\s*secrets\.", s):
                say("WARN", f"{name}:{i}: prints a secret; pass it as env and never echo it")
        publishes = [i for i, l in enumerate(lines, 1) if PUBLISH.search(l) and not l.strip().startswith("#")]
        if publishes and re.search(r"\bpull_request\b", triggers):
            guarded = re.search(r"if:.*(github\.event_name|github\.ref|startsWith\(github\.ref|refs/tags|refs/heads)", text)
            if not guarded:
                say("ERR", f"{name}:{publishes[0]}: publishes in a workflow pull requests trigger, with no `if:` on the "
                           "event/branch/tag: a PR run would try to release")
        if publishes and "gh release create" in text and "gh release view" not in text:
            say("INFO", f"{name}: `gh release create` without a `gh release view` check: a re-run fails instead of skipping "
                        "a version that is already out")


def check_gradle(root):
    props = root / "gradle.properties"
    if not props.exists():
        return
    keys = re.findall(r"^\s*(mod_version|version)\s*=\s*(\S+)", props.read_text(encoding="utf-8"), re.M)
    if keys:
        say("INFO", "gradle.properties: " + ", ".join(f"{k} = {v}" for k, v in keys)
                    + " (the release version comes from here: one place)")
    else:
        say("WARN", "gradle.properties has no mod_version / version: say where the release version comes from")


def file_hash(path, fmt):
    h = hashlib.new(fmt.replace("-", ""))
    h.update(path.read_bytes())
    return h.hexdigest()


def check_packwiz(root):
    tracked = [t for t in git(root, "ls-files", "-z").split("\0") if t.split("/")[-1] == "pack.toml"]
    if tracked:  # only the packs git tracks: work folders and copies are git-ignored
        packs = [root / t for t in tracked]
    else:
        packs = [p for p in root.rglob("pack.toml") if ".git" not in p.parts and "build" not in p.parts]
    if not packs:
        return
    if tomllib is None:
        say("WARN", "packwiz pack found, but Python < 3.11 has no tomllib: run with Python 3.11+ to check it")
        return
    for pack_toml in packs:
        base = pack_toml.parent
        rel = pack_toml.relative_to(root).as_posix()
        pack = tomllib.loads(pack_toml.read_text(encoding="utf-8"))
        vers = pack.get("versions", {})
        say("INFO", f"{rel}: {pack.get('name')} {pack.get('version')} | minecraft {vers.get('minecraft')} | "
                    + ", ".join(f"{k} {v}" for k, v in vers.items() if k != "minecraft"))
        idx = pack.get("index", {})
        idx_path = base / idx.get("file", "index.toml")
        if not idx_path.exists():
            say("ERR", f"{rel}: index file {idx.get('file')} missing")
            continue
        if idx.get("hash") and file_hash(idx_path, idx.get("hash-format", "sha256")) != idx["hash"]:
            say("ERR", f"{rel}: [index] hash doesn't match {idx_path.name}: run `packwiz refresh` "
                       "(packwiz-installer refuses the pack)")
        index = tomllib.loads(idx_path.read_text(encoding="utf-8"))
        fmt = index.get("hash-format", "sha256")
        stale, missing, hosts = [], [], {}
        listed = set()
        for entry in index.get("files", []):
            fp = base / entry["file"]
            listed.add(fp.resolve())
            if not fp.exists():
                missing.append(entry["file"])
                continue
            if file_hash(fp, entry.get("hash-format", fmt)) != entry.get("hash"):
                stale.append(entry["file"])
            if entry.get("metafile"):
                meta = tomllib.loads(fp.read_text(encoding="utf-8"))
                url = (meta.get("download") or {}).get("url", "")
                host = urllib.parse.urlsplit(url).hostname or ("(curseforge mode)" if (meta.get("download") or {}).get("mode") else "?")
                hosts.setdefault(host, []).append(entry["file"])
                if url and not url.startswith("https://"):
                    say("WARN", f"{entry['file']}: download isn't HTTPS")
        if missing:
            say("ERR", f"{len(missing)} file(s) in index.toml missing on disk (e.g. {missing[0]}): run `packwiz refresh`")
        if stale:
            say("ERR", f"{len(stale)} file(s) changed since the last refresh (e.g. {stale[0]}): run `packwiz refresh`")
        for p in base.rglob("*"):
            if p.is_file() and p.resolve() not in listed and p.name not in ("pack.toml", idx_path.name) \
                    and not any(part.startswith(".") for part in p.relative_to(base).parts):
                ignore = base / ".packwizignore"
                say("INFO", f"{p.relative_to(root).as_posix()}: not in index.toml (new file, or listed in "
                            f"{'.packwizignore' if ignore.exists() else 'no .packwizignore'})")
                break
        off = {h: f for h, f in hosts.items() if h not in MRPACK_HOSTS}
        for h, fs in sorted(off.items()):
            say("WARN", f"{len(fs)} metafile(s) download from {h} (e.g. {fs[0]}): not on Modrinth's .mrpack allow-list, "
                        "so a .mrpack export bundles them as overrides (check their licence) or fails the upload")
        say("INFO", "download hosts: " + ", ".join(f"{h} x{len(f)}" for h, f in sorted(hosts.items())))
        attrs = root / ".gitattributes"
        prefix = base.relative_to(root).as_posix()
        text = attrs.read_text(encoding="utf-8") if attrs.exists() else ""
        if "-text" not in text and "binary" not in text:
            say("WARN", f".gitattributes doesn't mark {prefix or 'the pack'} files -text: Git line-ending conversion on "
                        "Windows changes bytes, so packwiz hashes stop matching after a checkout")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not root.is_dir():
        print(f"ERR  {root}: not a folder, so nothing was checked")
        sys.exit(1)
    check_repo(root)
    check_workflows(root)
    check_gradle(root)
    check_packwiz(root)
    for level in ("ERR", "WARN", "INFO"):
        for msg in out[level]:
            print(f"{level:4} {msg}")
    print(f"\n{len(out['ERR'])} error(s), {len(out['WARN'])} warning(s)")
    sys.exit(1 if out["ERR"] else 0)


if __name__ == "__main__":
    main()
