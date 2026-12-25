"""Check which side (client, server, both) mods declare, and whether a pack's side flags agree.

    python scripts/side_check.py <mods folder | mod.jar> [...]                 what each jar declares (+ code hints)
    python scripts/side_check.py --pack <packwiz folder> [--mods <folder>] [--online]
    python scripts/side_check.py --mrpack <file.mrpack> [--online]
    --sides client|server|both   which installs the pack has (default both); `client` for a pack whose players
                                 join someone else's server, so server-side flags don't matter

What is read:
  jars      Fabric/Quilt `environment` (client, server, *); NeoForge/Forge `displayTest`;
            a code hint where class names are readable (NeoForge, Forge with Mojang names in dev builds,
            Fabric 26.1+): a common entrypoint (@Mod class / Fabric "main") that names net/minecraft/client/
            classes, which crashes a dedicated server when that code runs ("invalid dist" / "Cannot load class")
  packwiz   each metafile's `side` (client, server, both); with --mods, matched by file name to the jar's
            own declaration
  .mrpack   each file's `env` {client, server: required | optional | unsupported}
  --online  Modrinth's client_side / server_side for each project (packwiz: update.modrinth.mod-id; .mrpack: file
            sha1 lookup). Read-only requests; nothing is sent but hashes and project IDs.
ERR = a side install will miss a required mod or get one that can't run there; WARN = probably wrong;
INFO = facts. Exit code 1 on any ERR. Standard library only (Python 3.11+ for --pack).
"""
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import zipfile

UA = {"User-Agent": "skills-minecraft-side-check/1.0 (agent skill; generic client)"}
out = {"ERR": [], "WARN": [], "INFO": []}
# a dist marker or runtime dist check in the same class: the client code is guarded
GUARDS = (b"CLIENT", b"FMLEnvironment", b"distmarker/Dist", b"isClient", b"getDist")
SIDE_ENV = {"client": ("required", "unsupported"), "server": ("unsupported", "required"), "both": ("required", "required")}


def say(level, msg):
    out[level].append(msg)


def jar_info(path):
    """{'loader', 'id', 'client', 'server', 'hint'}; client/server: required | unsupported | any."""
    info = {"loader": "?", "id": path.name, "client": "any", "server": "any", "hint": None}
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError):
        info["loader"] = "unreadable"
        return info
    names = set(z.namelist())
    meta = None
    for fname in ("fabric.mod.json", "quilt.mod.json"):
        if fname in names:
            try:
                meta = json.loads(z.read(fname).decode("utf-8", "replace"), strict=False)
            except ValueError:
                meta = {}
            info["loader"] = fname.split(".")[0]
            if fname == "quilt.mod.json":
                env = ((meta.get("minecraft") or {}).get("environment")) or "*"
                info["id"] = (meta.get("quilt_loader") or {}).get("id", path.name)
            else:
                env = meta.get("environment", "*")
                info["id"] = meta.get("id", path.name)
            if env == "client":
                info["server"] = "unsupported"
            elif env in ("server", "dedicated_server"):
                info["client"] = "unsupported"
            mains = (meta.get("entrypoints") or {}).get("main", []) + (meta.get("entrypoints") or {}).get("init", [])
            for e in mains:
                cls = (e if isinstance(e, str) else e.get("value", "")).split("::")[0]
                f = cls.replace(".", "/") + ".class"
                if f in names and b"net/minecraft/client/" in z.read(f):
                    info["hint"] = f"main entrypoint {cls} names net/minecraft/client classes"
            break
    else:
        for fname in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if fname in names:
                text = z.read(fname).decode("utf-8", "replace")
                info["loader"] = "neoforge" if "neoforge" in fname else "forge/neoforge"
                m = re.search(r'modId\s*=\s*"([^"]+)"', text)
                info["id"] = m.group(1) if m else path.name
                dt = re.search(r'displayTest\s*=\s*"?(\w+)', text)
                info["displayTest"] = dt.group(1) if dt else "MATCH_VERSION (default)"
                for cls in (n for n in names if n.endswith(".class")):
                    b = z.read(cls)
                    if not (b"Lnet/neoforged/fml/common/Mod;" in b or b"Lnet/minecraftforge/fml/common/Mod;" in b) \
                            or b"net/minecraft/client/" not in b:
                        continue
                    if any(m in b for m in GUARDS):
                        continue  # dist = CLIENT, or a runtime dist check: guarded
                    named = set(re.findall(rb"net/minecraft/client/[A-Za-z0-9_/$]+", b))
                    if named <= {b"net/minecraft/client/gui/screens/Screen"} and b"IConfigScreenFactory" in b:
                        continue  # the usual config-screen factory lambda: only runs when the screen opens
                    info["hint"] = (f"@Mod class {cls[:-6].replace('/', '.')} names client classes "
                                    f"({', '.join(sorted(n.decode().rsplit('/', 1)[-1] for n in named)[:3])}) with no dist guard")
                    break
                break
    return info


def report_jars(paths):
    for p in paths:
        i = jar_info(p)
        if i["loader"] == "unreadable":
            say("ERR", f"{p}: can't be read as a jar, so its side is unknown")
            continue
        side = ("client only" if i["server"] == "unsupported" else "server only" if i["client"] == "unsupported"
                else "both / not declared")
        extra = f", displayTest {i['displayTest']}" if "displayTest" in i else ""
        say("INFO", f"{p.name}: {i['loader']} {i['id']}: {side}{extra}")
        if i["hint"] and i["server"] != "unsupported":
            say("WARN", f"{p.name}: {i['hint']}: if that code runs on a dedicated server it crashes; move it behind "
                        "a client entrypoint / dist check and boot a server to confirm")


def get_json(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={**UA, **({"Content-Type": "application/json"} if body else {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def modrinth_sides(project_ids):
    result = {}
    ids = sorted(set(project_ids))
    for k in range(0, len(ids), 100):
        chunk = ids[k:k + 100]
        for p in get_json("https://api.modrinth.com/v2/projects?ids=" + urllib.parse.quote(json.dumps(chunk))):
            result[p["id"]] = (p["slug"], p["client_side"], p["server_side"])
            result[p["slug"]] = result[p["id"]]
    return result


SIDES = ("client", "server")  # which installs the pack has: --sides client for a pack that only joins others' servers


def compare(name, client, server, mr, source, jar=None):
    """client/server: what the pack declares; mr: (slug, client_side, server_side) from Modrinth (author-declared,
    often loose for libraries); jar: jar_info() when the jar is at hand."""
    slug, mc, ms = mr
    for side, ours, theirs in (("client", client, mc), ("server", server, ms)):
        if side not in SIDES:
            continue
        if ours == "unsupported" and theirs == "required":
            say("ERR", f"{name}: {source} leaves it off the {side}, but Modrinth says {slug} is required there "
                       "(a library's page can overstate this: a boot test settles it)")
        elif ours in ("required", "optional") and theirs == "unsupported":
            skipped = jar is not None and jar.get(side) == "unsupported"
            say("INFO" if skipped else "WARN",
                f"{name}: {source} puts it on the {side}, but Modrinth says {slug} doesn't run there"
                + (" (its jar says so too, so the loader skips it there: only wasted space)" if skipped else
                   ": if the jar doesn't declare its side, the loader loads it there and it may crash"))
        elif theirs == "unknown":
            say("INFO", f"{name}: Modrinth doesn't say whether {slug} runs on the {side}")


def check_pack(folder, mods, online):
    try:
        import tomllib
    except ImportError:
        sys.exit("--pack needs Python 3.11+ (tomllib); this is " + sys.version.split()[0])
    folder = pathlib.Path(folder)
    if mods and not pathlib.Path(mods).is_dir():
        say("ERR", f"--mods {mods}: not a folder, so no jar was compared")
        mods = None
    jars = {p.name: p for p in pathlib.Path(mods).glob("*.jar")} if mods else {}
    rows = []
    for pw in sorted(folder.rglob("*.pw.toml")):
        meta = tomllib.loads(pw.read_text(encoding="utf-8"))
        side = meta.get("side", "both")
        rows.append((pw, meta, side))
        if side not in SIDE_ENV:
            say("ERR", f"{pw.name}: side = {side!r}; packwiz knows client, server, both")
            continue
        fname = meta.get("filename", "")
        meta["_jar"] = jar_info(jars[fname]) if fname.endswith(".jar") and fname in jars else None
        if meta["_jar"] and meta["_jar"]["loader"] == "unreadable":
            say("ERR", f"{fname}: can't be read as a jar, so its side is unknown")
            meta["_jar"] = None
        if meta["_jar"]:
            i = meta["_jar"]
            if side in ("both", "server") and i["server"] == "unsupported" and "server" in SIDES:
                say("WARN", f"{pw.name}: side = {side}, but the jar declares itself client-only: say side = client "
                            "(a server install gets a jar the loader skips: Fabric logs 'environment disabled')")
            if side == "client" and i["server"] == "any" and i["client"] == "any":
                say("INFO", f"{pw.name}: side = client; the jar declares no side: right if it only changes the client")
            if i["hint"] and side != "client":
                say("WARN", f"{pw.name}: {i['hint']}: boot a server with it")
    if not rows:
        say("ERR", f"{folder}: no *.pw.toml files, so nothing was checked")
    if mods and rows:
        matched = sum(1 for r in rows if r[1].get("_jar"))
        say("INFO" if matched else "WARN", f"{matched} of {len(rows)} metafiles matched to a jar in {mods}")
    counts = {s: sum(1 for r in rows if r[2] == s) for s in SIDE_ENV}
    say("INFO", f"{len(rows)} metafiles: " + ", ".join(f"{s} {n}" for s, n in counts.items()))
    if online:
        ids = {r[0]: ((r[1].get("update") or {}).get("modrinth") or {}).get("mod-id") for r in rows}
        sides = modrinth_sides([i for i in ids.values() if i])
        for pw, meta, side in rows:
            pid = ids[pw]
            if pid in sides and side in SIDE_ENV:
                c, s = SIDE_ENV[side]
                compare(pw.name, c, s, sides[pid], f"side = {side}", meta.get("_jar"))
        say("INFO", f"Modrinth sides compared for {sum(1 for i in ids.values() if i in sides)} metafiles")


def check_mrpack(path, online):
    z = zipfile.ZipFile(path)
    idx = json.loads(z.read("modrinth.index.json"))
    files = idx.get("files", [])
    for f in files:
        env = f.get("env")
        if not env:
            say("INFO", f"{f['path']}: no env (installed on both sides)")
    say("INFO", f"{len(files)} files; env client/server: " + ", ".join(
        f"{k} x{v}" for k, v in sorted(_count(json.dumps(f.get('env'), sort_keys=True) for f in files).items())))
    if online:
        hashes = [f["hashes"]["sha1"] for f in files if "sha1" in f.get("hashes", {})]
        versions = get_json("https://api.modrinth.com/v2/version_files", {"hashes": hashes, "algorithm": "sha1"})
        project_of = {h: v["project_id"] for h, v in versions.items()}
        sides = modrinth_sides(project_of.values())
        for f in files:
            pid = project_of.get(f["hashes"].get("sha1"))
            env = f.get("env") or {"client": "required", "server": "required"}
            if pid in sides:
                compare(f["path"], env.get("client"), env.get("server"), sides[pid], "the .mrpack env")
        say("INFO", f"Modrinth sides compared for {len(project_of)} of {len(files)} files (others aren't on Modrinth)")


def _count(it):
    c = {}
    for x in it:
        c[x] = c.get(x, 0) + 1
    return c


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(2)
    online = "--online" in args
    args = [a for a in args if a != "--online"]
    global SIDES
    if "--sides" in args:
        k = args.index("--sides")
        if args[k + 1:k + 2] not in (["client"], ["server"], ["both"]):
            print("--sides takes client, server or both")
            sys.exit(2)
        SIDES = ("client", "server") if args[k + 1] == "both" else (args[k + 1],)
        say("INFO", f"only the {' and '.join(SIDES)} side checked (--sides)")
        del args[k:k + 2]
    if "--pack" in args:
        mods = args[args.index("--mods") + 1] if "--mods" in args else None
        check_pack(args[args.index("--pack") + 1], mods, online)
    elif "--mrpack" in args:
        check_mrpack(args[args.index("--mrpack") + 1], online)
    else:
        paths = []
        for a in args:
            p = pathlib.Path(a)
            found = sorted(p.glob("*.jar")) if p.is_dir() else [p]
            if not found:
                say("ERR", f"{a}: no .jar files here, so nothing was checked")
            paths += found
        report_jars(paths)
    for level in ("ERR", "WARN", "INFO"):
        for msg in out[level]:
            print(f"{level:4} {msg}")
    print(f"\n{len(out['ERR'])} error(s), {len(out['WARN'])} warning(s)")
    sys.exit(1 if out["ERR"] else 0)


if __name__ == "__main__":
    main()
