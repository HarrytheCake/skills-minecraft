"""Upload a modpack (.mrpack) or mod jar as a new version of a Modrinth project, safely, from CI or by hand.

    python scripts/modrinth_upload.py --project <id|slug> --file <file> --version <v> [options]            # dry run
    python scripts/modrinth_upload.py --project <id|slug> --file <file> --version <v> [options] --publish  # upload

Options:
  --pack <pack.toml>          take the Minecraft version, loader and (if --version is omitted) the version from a
                              packwiz pack.toml (Python 3.11+)
  --game-versions 1.21.1,...  --loaders fabric,neoforge,...   (required without --pack)
  --name "<title>"            default: "<project> <version>"
  --changelog <file.md>       Markdown changelog (default: none)
  --type release|beta|alpha   default: release, or beta/alpha when the version says so

The token comes from the MODRINTH_TOKEN environment variable (a Modrinth personal access token with the
"Create versions" scope; in CI a repository secret). It is sent only as a header and never printed.

- A version number that is already on the project is never uploaded again: published files don't change, a new
  upload needs a new version number.
- The dry run builds the request, lists the project's versions, and tests the token with a create request
  Modrinth can't carry out (no files, a project ID that doesn't exist): Modrinth checks the token before the
  project, so 401 = bad token and anything else = the token works. Nothing is created.
- In GitHub Actions the result also shows as an annotation on the run.
Standard library only. Based on Monumenta Cakedition's tools/modrinth_publish.py (same author, used for its releases).
"""
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
import uuid

API = "https://api.modrinth.com/v2"
PROBE_PROJECT = "AAAAAAAA"  # doesn't exist: the dry run's token check aims at it
UA = "skills-minecraft-modrinth-upload/1.0 (" + (os.environ.get("GITHUB_REPOSITORY") or "manual run") + ")"


def note(level, msg):
    print(msg)
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::{level} title=Modrinth::{msg}".replace("\n", "%0A"))


def request(method, url, body=None, headers=None):
    req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def multipart(data, file=None):
    boundary = uuid.uuid4().hex
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="data"\r\n'
             f"Content-Type: application/json\r\n\r\n{json.dumps(data)}\r\n".encode()]
    if file:
        ctype = "application/x-modrinth-modpack+zip" if file.suffix == ".mrpack" else "application/java-archive"
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{file.name}"\r\n'
                     f"Content-Type: {ctype}\r\n\r\n".encode() + file.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def parse_args(argv):
    opts = {"publish": False}
    it = iter(argv)
    for a in it:
        if a == "--publish":
            opts["publish"] = True
        elif a in ("-h", "--help"):
            print(__doc__)
            sys.exit(0)
        elif a.startswith("--"):
            opts[a[2:].replace("-", "_")] = next(it)
    return opts


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    o = parse_args(sys.argv[1:])
    if not o.get("project") or not o.get("file"):
        sys.exit(__doc__)
    file = pathlib.Path(o["file"])
    if not file.is_file():
        sys.exit(f"no file {file}")
    if o.get("pack"):
        import tomllib  # Python 3.11+
        pack = tomllib.loads(pathlib.Path(o["pack"]).read_text(encoding="utf-8"))
        vers = dict(pack.get("versions", {}))
        o.setdefault("game_versions", vers.pop("minecraft", ""))
        o.setdefault("loaders", ",".join(k for k in vers if k in ("fabric", "neoforge", "forge", "quilt")))
        o.setdefault("version", pack.get("version"))
    for key in ("version", "game_versions", "loaders"):
        if not o.get(key):
            sys.exit(f"--{key.replace('_', '-')} is required (or --pack)")
    version = o["version"]
    status, body = request("GET", f"{API}/project/{o['project']}")
    if status != 200:
        sys.exit(f"Modrinth project {o['project']!r}: HTTP {status} {body[:200]}")
    project = json.loads(body)
    vtype = o.get("type") or ("alpha" if re.search(r"alpha", version, re.I) else
                              "beta" if re.search(r"beta|rc|pre", version, re.I) else "release")
    data = {
        "project_id": project["id"],
        "name": o.get("name") or f"{project['title']} {version}",
        "version_number": version,
        "changelog": pathlib.Path(o["changelog"]).read_text(encoding="utf-8") if o.get("changelog") else "",
        "dependencies": [],
        "game_versions": [v.strip() for v in o["game_versions"].split(",") if v.strip()],
        "version_type": vtype,
        "loaders": [v.strip() for v in o["loaders"].split(",") if v.strip()],
        "featured": False,
        "file_parts": ["file"],
        "primary_file": "file",
    }
    print(f"File: {file.name}, {file.stat().st_size:,} bytes, sha512 {hashlib.sha512(file.read_bytes()).hexdigest()[:16]}...")
    print("Version data:\n" + json.dumps({**data, "changelog": data["changelog"][:200]}, ensure_ascii=False, indent=2))
    status, body = request("GET", f"{API}/project/{project['id']}/version")
    if status != 200:
        sys.exit(f"Could not list the versions: HTTP {status} {body[:200]}")
    exists = any(v["version_number"] == version for v in json.loads(body))
    token = os.environ.get("MODRINTH_TOKEN", "").strip()

    if not o["publish"]:
        print(f"{version} {'is already on Modrinth (an upload would be skipped)' if exists else 'is not on Modrinth yet (an upload would create it)'}")
        if not token:
            note("warning", "dry run: MODRINTH_TOKEN is not set, so the token wasn't tested")
            return
        probe = {**data, "project_id": PROBE_PROJECT, "version_number": "0.0.0-token-check", "file_parts": []}
        probe.pop("primary_file", None)
        body, ctype = multipart(probe)
        status, reply = request("POST", f"{API}/version", body, {"Authorization": token, "Content-Type": ctype})
        if status == 401:
            note("error", f"dry run: Modrinth rejected the token (HTTP 401): {reply[:200]}")
            sys.exit(1)
        note("notice", f"dry run for {version}: token accepted (probe got HTTP {status}); version "
                       f"{'is already on Modrinth (would be skipped)' if exists else 'would be created'}")
        return
    if exists:
        note("notice", f"{version} is already on Modrinth; not uploaded again (bump the version for a new upload)")
        return
    if not token:
        note("error", f"MODRINTH_TOKEN is not set; {version} was not uploaded")
        sys.exit(1)
    body, ctype = multipart(data, file)
    status, reply = request("POST", f"{API}/version", body, {"Authorization": token, "Content-Type": ctype})
    if status != 200:
        note("error", f"Modrinth refused {version}: HTTP {status} {reply[:300]}")
        sys.exit(1)
    note("notice", f"Published {version}: https://modrinth.com/project/{project['id']}/version/{json.loads(reply)['id']}")


if __name__ == "__main__":
    main()
