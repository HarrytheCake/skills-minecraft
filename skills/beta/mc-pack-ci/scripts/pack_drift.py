"""Compare a pack export with the instance it was made from, and list what the export leaves out or has old.

    python scripts/pack_drift.py <pack.mrpack | pack folder> <instance game folder>
                                 [--watch config/ftbquests] [--watch kubejs] [--server]

Reads both sides and changes nothing. --watch names folders (or files) inside the game folder; the default is
config/ftbquests, kubejs and defaultconfigs, which people edit in game or by hand while the pack is being built.
A .mrpack is read as players get it: overrides/, then client-overrides/ on top (--server: server-overrides/).
A packwiz folder is read as it lies. Line endings don't count as a difference.

  MISSING  in the instance, not in the pack: an edit that would be lost
  DIFFERS  in both, with different content: the pack has another version
  EXTRA    in the pack, not in the instance
Exit code 0 when nothing differs, 1 when something does, 2 when an input can't be read or a watched path is on
neither side. A listed file can be right (a log, a README the game writes): explain each one. Files a .mrpack
downloads (mods, resource packs) are not compared. Standard library only.
"""
import argparse
import pathlib
import sys
import zipfile

WATCH = ["config/ftbquests", "kubejs", "defaultconfigs"]


def watched(name, watch):
    return any(name == w or name.startswith(w + "/") for w in watch)


def from_mrpack(path, watch, side):
    files = {}
    with zipfile.ZipFile(path) as z:
        if "modrinth.index.json" not in z.namelist():
            raise ValueError(f"{path.name} has no modrinth.index.json: not a .mrpack")
        for root in ("overrides/", f"{side}-overrides/"):
            for name in z.namelist():
                if name.startswith(root) and not name.endswith("/") and watched(name[len(root):], watch):
                    files[name[len(root):]] = z.read(name)
    return files


def from_folder(path, watch):
    files = {}
    for w in watch:
        top = path / w
        for f in [top] if top.is_file() else sorted(top.rglob("*")):
            if f.is_file():
                files[f.relative_to(path).as_posix()] = f.read_bytes()
    return files


def compare(pack, instance):
    same = lambda a, b: a == b or a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n")
    out = [("MISSING", n) for n in instance.keys() - pack.keys()]
    out += [("EXTRA", n) for n in pack.keys() - instance.keys()]
    out += [("DIFFERS", n) for n in pack.keys() & instance.keys() if not same(pack[n], instance[n])]
    return sorted(out, key=lambda x: (x[1], x[0]))


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", type=pathlib.Path)
    ap.add_argument("instance", type=pathlib.Path)
    ap.add_argument("--watch", action="append", help="folder or file inside the game folder (repeatable)")
    ap.add_argument("--server", action="store_true", help="read server-overrides/ instead of client-overrides/")
    a = ap.parse_args(argv)
    watch = [w.replace("\\", "/").strip("/") for w in a.watch or WATCH]
    if any(not w or ".." in w.split("/") or ":" in w for w in watch):
        print("ERR  --watch takes a path inside the game folder")
        return 2
    if not a.instance.is_dir():
        print(f"ERR  no such game folder: {a.instance}")
        return 2
    try:
        pack = (from_folder(a.pack, watch) if a.pack.is_dir()
                else from_mrpack(a.pack, watch, "server" if a.server else "client"))
        instance = from_folder(a.instance, watch)
    except (OSError, ValueError, zipfile.BadZipFile) as e:
        print(f"ERR  {e}")
        return 2
    empty = [w for w in watch if not any(watched(n, [w]) for n in pack.keys() | instance.keys())]
    if empty and a.watch:
        print(f"ERR  nothing found on either side under: {', '.join(empty)} (wrong path or wrong folder?)")
        return 2
    if len(empty) == len(watch):
        print("ERR  none of the default folders exist on either side; name yours with --watch")
        return 2
    rows = compare(pack, instance)
    for kind, name in rows:
        print(f"{kind:8} {name}")
    looked = ", ".join(w for w in watch if w not in empty)
    print(f"\n{len(rows)} difference(s) in {looked}: {len(instance)} files in the instance, {len(pack)} in the pack")
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
