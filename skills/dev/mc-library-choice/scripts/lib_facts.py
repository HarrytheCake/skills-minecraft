"""Live facts about Minecraft library mods, to refresh what CATALOGUE.md cached.

    python scripts/lib_facts.py modrinth <slug> [<slug> ...] [--loader neoforge] [--mc 1.21.1]
        Project facts (loaders, Minecraft range, licence, downloads, last update, source) and, with
        --loader/--mc, the newest matching version with its required and optional dependencies.
    python scripts/lib_facts.py matrix <slug> [<slug> ...]
        One Markdown row per slug: newest version for each focus target
        (Forge 1.20.1, NeoForge 1.21.1, Fabric 1.20.1, Fabric 1.21.1, NeoForge 26.x, Fabric 26.x).
    python scripts/lib_facts.py maven <repo-url> <group>:<artifact> [...]
        Latest and release version from the repo's maven-metadata.xml (code-only libraries).
    python scripts/lib_facts.py github <owner>/<repo> [...]
        Licence, archived flag and last push (unauthenticated: 60 calls an hour).

Modrinth slugs can point at a different project than the name suggests (see CATALOGUE.md "Name traps"):
check the title in the output. Standard library only; network access to the sites named above.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = {"User-Agent": "skills-minecraft-lib-facts/1.0 (agent skill; generic client)"}
MR = "https://api.modrinth.com/v2"
TARGETS = [("forge", "1.20.1"), ("neoforge", "1.21.1"), ("fabric", "1.20.1"), ("fabric", "1.21.1"),
           ("neoforge", "26."), ("fabric", "26.")]


def fetch(url, accept_json=True):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        return None if e.code == 404 else _fail(url, e)
    except OSError as e:
        return _fail(url, e)
    return json.loads(data) if accept_json else data


def _fail(url, e):
    print(f"!! {url}: {e}", file=sys.stderr)
    return None


def mc_key(v):
    return tuple(int(p) for p in v.split("."))


def is_release(v):
    return all(p.isdigit() for p in v.split("."))


def mc_range(versions):
    rel = sorted((v for v in versions if is_release(v)), key=mc_key)
    return f"{rel[0]}..{rel[-1]}" if rel else "?"


def project_line(p):
    return (f"{p['slug']}: {p['title']} | loaders {','.join(p['loaders'])} | MC {mc_range(p['game_versions'])} | "
            f"licence {p['license']['id']} | downloads {p['downloads']:,} | updated {p['updated'][:10]} | "
            f"source {p.get('source_url') or '-'}")


def slugs_for(ids):
    if not ids:
        return {}
    got = fetch(f"{MR}/projects?ids=" + urllib.parse.quote(json.dumps(sorted(ids)))) or []
    return {p["id"]: f"{p['slug']} ({p['title']}; {','.join(p['loaders'])})" for p in got}


def cmd_modrinth(args):
    loader = mc = None
    slugs = []
    it = iter(args)
    for a in it:
        if a == "--loader":
            loader = next(it)
        elif a == "--mc":
            mc = next(it)
        else:
            slugs.append(a)
    for slug in slugs:
        p = fetch(f"{MR}/project/{urllib.parse.quote(slug)}")
        if not p:
            hits = (fetch(f"{MR}/search?limit=5&query=" + urllib.parse.quote(slug)) or {}).get("hits", [])
            print(f"{slug}: no such slug; search: " + "; ".join(f"{h['slug']} ({h['title']})" for h in hits))
            continue
        print(project_line(p))
        print(f"  {p['description']}")
        if not (loader or mc):
            continue
        q = []
        if loader:
            q.append("loaders=" + urllib.parse.quote(json.dumps([loader])))
        if mc:
            q.append("game_versions=" + urllib.parse.quote(json.dumps([mc])))
        vs = fetch(f"{MR}/project/{p['id']}/version?" + "&".join(q)) or []
        if not vs:
            print(f"  no version for {loader or 'any loader'} {mc or ''}".rstrip())
            continue
        v = vs[0]
        deps = [d for d in v["dependencies"] if d.get("project_id")]
        names = slugs_for({d["project_id"] for d in deps})
        print(f"  newest for {loader or 'any'} {mc or ''}: {v['version_number']} ({v['date_published'][:10]}, "
              f"{v['version_type']})")
        for kind in ("required", "optional", "embedded", "incompatible"):
            ds = [names.get(d["project_id"], d["project_id"]) for d in deps if d["dependency_type"] == kind]
            if ds:
                print(f"  {kind}: {', '.join(sorted(ds))}")


def newest_for(versions, loader, mc):
    for v in versions:  # Modrinth lists newest first
        if loader not in v["loaders"]:
            continue
        gv = [g for g in v["game_versions"] if (g.startswith(mc) if mc.endswith(".") else g == mc)]
        if gv:
            top = max((g for g in gv if is_release(g)), key=mc_key, default=gv[0])
            return f"{v['version_number']}" + (f" ({top})" if mc.endswith(".") else "")
    return "-"


def cmd_matrix(slugs):
    head = ["slug", "licence"] + [f"{l} {m}{'x' if m.endswith('.') else ''}" for l, m in TARGETS]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for slug in slugs:
        p = fetch(f"{MR}/project/{urllib.parse.quote(slug)}")
        if not p:
            print(f"| {slug} | not on Modrinth |" + " |" * (len(head) - 2))
            continue
        vs = fetch(f"{MR}/project/{p['id']}/version") or []
        cells = [newest_for(vs, l, m) for l, m in TARGETS]
        print(f"| {slug} | {p['license']['id']} | " + " | ".join(cells) + " |")


def cmd_maven(args):
    repo, coords = args[0].rstrip("/"), args[1:]
    for c in coords:
        group, artifact = c.split(":")
        raw = fetch(f"{repo}/{group.replace('.', '/')}/{artifact}/maven-metadata.xml", accept_json=False)
        if not raw:
            print(f"{c}: no maven-metadata.xml at {repo}")
            continue
        v = ET.fromstring(raw).find("versioning")
        latest = v.findtext("latest") or "-"
        release = v.findtext("release") or "-"
        updated = v.findtext("lastUpdated") or "-"
        print(f"{c} @ {repo}: latest {latest} | release {release} | lastUpdated {updated[:8]} | "
              f"{len(v.findall('versions/version'))} versions")


def cmd_github(repos):
    for r in repos:
        g = fetch(f"https://api.github.com/repos/{r}")
        if not g:
            print(f"{r}: not found (or rate-limited)")
            continue
        lic = (g.get("license") or {}).get("spdx_id", "-")
        print(f"{r}: licence {lic} | archived {g['archived']} | pushed {g['pushed_at'][:10]} | "
              f"default branch {g['default_branch']} | stars {g['stargazers_count']}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # project titles with emoji on a Windows console
    if len(sys.argv) < 3 or sys.argv[1] not in ("modrinth", "matrix", "maven", "github"):
        print(__doc__)
        sys.exit(2)
    {"modrinth": cmd_modrinth, "matrix": cmd_matrix, "maven": cmd_maven, "github": cmd_github}[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
