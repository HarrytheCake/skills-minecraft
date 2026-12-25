"""Check a mod's or resource pack's language files against the reference language, and the code's keys against them.

    python scripts/lang_check.py <mod.jar | mods folder | resource pack (.zip or folder) | source folder> [...]
    --ref en_us     the reference language (default en_us)
    --src <folder>  also scan .java/.kt sources for literal keys (Component.translatable("…"), Text.translatable,
                    I18n.get, TranslatableText) that the reference file lacks
    --all           every line (default: at most 5 per kind per namespace)

Checks per assets/<namespace>/lang/:
  ERR   a file that isn't valid JSON or not a string map (the whole file is skipped by the game), a file name with
        capitals (not found inside a jar), duplicate keys
  WARN  a conversion other than %s / %n$s / %%: Component.translatable shows such a line raw with no values (code
        that formats with String.format or I18n.get is fine); an argument the reference doesn't use (the line shows
        raw unless the code passes it anyway); an argument the reference shows but the translation
        leaves out; keys the reference doesn't have (stale or typos); a key used in code but missing from the
        reference; comments or trailing commas (the game's lenient reader accepts them)
  INFO  per language: how many reference keys are missing (the game shows the reference text) and how many values
        are identical to the reference (probably untranslated)
Exit code 1 on any ERR. Standard library only.
"""
import json
import pathlib
import re
import sys
import zipfile

FORMAT = re.compile(r"%(?:(\d+)\$)?([A-Za-z%]|$)")
SRC_KEY = re.compile(r"(?:translatable|TranslatableText|I18n\.get|I18n\.translate|translatableWithFallback)"
                     r"\(\s*\"([a-z0-9_.\-]+)\"")
LIMIT = 5
counts = {"ERR": 0, "WARN": 0, "INFO": 0}
shown = {}
checked = []  # every language file that was read


def say(level, scope, kind, text):
    counts[level] += 1
    n = shown.get((scope, kind), 0)
    shown[(scope, kind)] = n + 1
    if n < LIMIT:
        print(f"{level:4} {scope}: {text}")
    elif n == LIMIT:
        print(f"     {scope}: more '{kind}' lines hidden (--all shows them)")


def placeholders(value):
    """The argument indexes a value uses, and any conversion that isn't s or %."""
    used, odd, seq = set(), set(), 0
    for m in FORMAT.finditer(value):
        conv = m.group(2)
        if conv == "%":
            continue
        if conv != "s":
            odd.add("%" + (m.group(1) + "$" if m.group(1) else "") + conv if conv else "a lone % at the end")
        if m.group(1):
            used.add(int(m.group(1)))
        else:
            seq += 1
            used.add(seq)
    # The game gives up on the whole line when a % is left over between or after the conversions it knows.
    if FORMAT.search(value) and "%" in FORMAT.sub("", value):
        odd.add("a lone %")
    return used, odd


def load(scope, name, raw):
    dupes = []

    def pairs(items):
        seen = {}
        for k, v in items:
            if k in seen:
                dupes.append(k)
            seen[k] = v
        return seen

    text = raw.decode("utf-8-sig", "replace")
    try:
        data = json.loads(text, object_pairs_hook=pairs)
    except ValueError as e:
        # Minecraft reads lang files with a lenient Gson: comments and trailing commas pass, missing commas don't
        loose = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", text, flags=re.S)
        try:
            data = json.loads(re.sub(r",(\s*})", r"\1", loose), object_pairs_hook=pairs)
            say("WARN", scope, "lenient", f"{name}: comments or trailing commas; the game reads it, most tools don't")
        except ValueError:
            say("ERR", scope, "json", f"{name}: not valid JSON, the game skips the whole file ({e})")
            return None
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        say("ERR", scope, "json", f"{name}: must be one object of \"key\": \"text\" strings")
        return None
    for k in dupes:
        say("ERR", scope, "dupe", f"{name}: key {k} appears twice; only the last one counts")
    return data


def check_namespace(scope, files, ref, used_keys):
    """files: {file name: raw bytes} for one assets/<ns>/lang/ folder."""
    checked.extend(files)
    for name in files:
        if name != name.lower():
            say("ERR", scope, "case", f"{name}: capitals in the file name; inside a jar the game only finds lowercase names")
    langs = {}
    for name, raw in sorted(files.items()):
        if name.endswith(".json"):
            data = load(scope, name, raw)
            if data is not None:
                langs[name[:-5].lower()] = data
    base = langs.get(ref)
    for lang, data in sorted(langs.items()):
        for k, v in data.items():
            odd = placeholders(v)[1]
            if odd:
                say("WARN", scope, "format", f"{lang}: {k} uses {', '.join(sorted(odd))}; Component.translatable "
                                             "shows the line raw with no values (it supports %s, %n$s, %%; "
                                             "write %% for a literal %)")
    if base is None:
        if langs:
            say("INFO", scope, "noref", f"no {ref}.json; languages: {', '.join(sorted(langs))}")
        return
    for lang, data in sorted(langs.items()):
        if lang == ref:
            continue
        extra = [k for k in data if k not in base]
        if extra:
            say("WARN", scope, f"extra-{lang}", f"{lang}: {len(extra)} key(s) not in {ref}, stale or misspelt "
                                                f"(e.g. {extra[0]})")
        for k, v in data.items():
            if k not in base:
                continue
            mine, theirs = placeholders(v)[0], placeholders(base[k])[0]
            if mine - theirs:
                say("WARN", scope, f"args-{lang}", f"{lang}: {k} uses argument(s) {sorted(mine - theirs)} that {ref} "
                                                   "doesn't; if the code doesn't pass them, the line shows raw")
            elif theirs - mine:
                say("WARN", scope, f"drop-{lang}", f"{lang}: {k} leaves out argument(s) {sorted(theirs - mine)} "
                                                   f"that {ref} shows")
        missing = sum(k not in data for k in base)
        same = sum(1 for k, v in data.items() if k in base and v == base[k] and len(v) > 3 and re.search("[A-Za-z]{3}", v))
        if missing or same:
            say("INFO", scope, f"cover-{lang}", f"{lang}: {missing} of {len(base)} keys missing (shown in {ref}), "
                                                f"{same} identical to {ref}")
    ns = scope.split("/")[-1]
    for k in sorted(used_keys or ()):  # only keys that name this namespace, e.g. gui.<ns>.title, <ns>.config.x
        if ns in k.split(".") and k not in base and not k.endswith((".", "_", "-")):  # a prefix joined in code
            say("WARN", scope, "code", f"code uses {k}, missing from {ref} (players see the raw key)")


def group(names_bytes):
    """{namespace: {file name: bytes}} from (path, reader) pairs under assets/<ns>/lang/."""
    out = {}
    for path, read in names_bytes:
        m = re.search(r"(?:^|/)assets/([^/]+)/lang/([^/]+\.json)$", path, re.I)
        if m:
            out.setdefault(m.group(1), {})[m.group(2)] = read()
    return out


def scan_source(folder):
    keys = set()
    folder = pathlib.Path(folder)
    for p in folder.rglob("*"):
        if p.suffix in (".java", ".kt") and "build" not in p.relative_to(folder).parts:
            keys.update(SRC_KEY.findall(p.read_text(encoding="utf-8", errors="replace")))
    return keys


def check(target, ref, used):
    p = pathlib.Path(target)
    if p.is_file() and p.suffix in (".jar", ".zip"):
        try:
            with zipfile.ZipFile(p) as z:
                spaces = group((n, (lambda n=n: z.read(n))) for n in z.namelist())
        except zipfile.BadZipFile:
            say("ERR", p.name, "zip", "not a zip, so nothing in it was checked")
            return
        label = p.name
    elif p.is_dir():
        files = [f for f in p.rglob("*.json") if "/lang/" in f.as_posix()
                 and not {"build", "bin"} & set(f.relative_to(p).parts)]
        spaces = {}
        for f in files:
            m = re.search(r"assets/([^/]+)/lang/([^/]+\.json)$", f.as_posix(), re.I)
            if m:
                spaces.setdefault(f"{m.group(1)}", {})[m.group(2)] = f.read_bytes()
        label = p.name
    else:
        print(f"ERR  {target}: not a jar, zip or folder")
        counts["ERR"] += 1
        return
    for ns, files in sorted(spaces.items()):
        if ns == "minecraft" and len(files) == 1:
            continue
        check_namespace(f"{label}/{ns}", files, ref, used)


def main(argv):
    global LIMIT
    ref, src, targets, it = "en_us", None, [], iter(argv)
    for a in it:
        if a == "--ref":
            ref = next(it)
        elif a == "--src":
            src = next(it)
        elif a == "--all":
            LIMIT = 10 ** 9
        else:
            targets.append(a)
    if not targets:
        print(__doc__)
        return 2
    if src and not pathlib.Path(src).is_dir():
        print(f"ERR  --src {src}: not a folder, so no code was checked")
        counts["ERR"] += 1
        src = None
    used = scan_source(src) if src else None
    for t in targets:
        p = pathlib.Path(t)
        if p.is_dir() and any(p.glob("*.jar")):
            for j in sorted(p.glob("*.jar")):
                check(j, ref, used)
        else:
            check(t, ref, used)
    if not checked and not counts["ERR"]:
        print("INFO no language files found, so nothing was checked")
    print(f"{counts['ERR']} error(s), {counts['WARN']} warning(s)")
    return 1 if counts["ERR"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
