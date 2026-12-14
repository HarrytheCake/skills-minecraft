"""Read a mod's declared dependencies and selected Java signatures without loading the mod."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import BadZipFile, ZipFile

DESCRIPTORS = {'fabric.mod.json': 'fabric', 'META-INF/mods.toml': 'forge',
               'META-INF/neoforge.mods.toml': 'neoforge'}
CLASS = re.compile(r'[a-zA-Z_$][\w$]*(?:\.[a-zA-Z_$][\w$]*)*', re.ASCII)


def read(z, name, limit=1024 * 1024):
    if z.getinfo(name).file_size > limit:
        raise ValueError('oversized metadata or class')
    return z.read(name)


def fml(text):
    # Only the scalar fields needed from the common single-mod descriptor layout.
    blocks = []
    fields = {}
    multiline = None
    for line in text.splitlines():
        line = line.strip()
        if multiline:
            if multiline in line:
                multiline = None
            continue
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            header = line.split('#', 1)[0].strip()
            fields = {}
            if re.match(r'^\[\[\s*dependencies', header):
                match = re.fullmatch(r'''\[\[\s*dependencies\.(["']?)([\w-]+)\1\s*\]\]''', header)
                if not match:
                    raise ValueError('unsupported dependency table')
                blocks.append((match[2], fields))
            elif re.fullmatch(r'\[\[\s*mods\s*\]\]', header):
                blocks.append((None, fields))
            continue
        key, _, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if value.startswith(("'''", '"""')):
            if value[:3] not in value[3:]:
                multiline = value[:3]
            continue
        if key not in ('modId', 'version', 'versionRange', 'type', 'mandatory', 'side'):
            continue
        match = re.fullmatch(r'''(?:(["'])([^"'\\]*)\1|(true|false))\s*(?:#.*)?''', value)
        if not match or key in fields:
            raise ValueError('unsupported or duplicate mod field')
        fields[key] = match[2] if match[1] else match[3]
    mods = [entry for owner, entry in blocks if owner is None]
    if multiline or len(mods) != 1:
        raise ValueError('expected a single mod with simple FML metadata')
    mod = mods[0]
    deps = {}
    for owner, row in blocks:
        if owner is None:
            continue
        name = row['modId']
        if name in deps or owner != mod['modId']:
            raise ValueError('ambiguous dependency owner or duplicate ID')
        kind = row.get('type') or {'true': 'required', 'false': 'optional'}.get(row.get('mandatory'), 'unknown')
        deps[name] = dict(kind=kind, range=row.get('versionRange'), side=row.get('side', 'BOTH'))
    return mod['modId'], mod['version'], deps


def metadata(z):
    found = [name for name in DESCRIPTORS if name in z.namelist()]
    if len(found) != 1:
        raise ValueError('select one runtime jar with one supported loader descriptor')
    descriptor = found[0]
    text = read(z, descriptor).decode('utf-8-sig')
    if descriptor == 'fabric.mod.json':
        data = json.loads(text)
        side = {'*': 'BOTH', 'client': 'CLIENT', 'server': 'SERVER'}[data.get('environment', '*')]
        deps = {name: dict(kind='required', range=value, side=side) for name, value in data.get('depends', {}).items()}
        return 'fabric', data['id'], data['version'], deps
    mod, version, deps = fml(text)
    if version == '${file.jarVersion}':
        manifest = read(z, 'META-INF/MANIFEST.MF').decode('utf-8').replace('\r\n', '\n')
        versions = re.findall(r'^Implementation-Version: (.+)$', manifest.split('\n\n')[0], re.M)
        if len(versions) != 1:
            raise ValueError('unresolved jar version')
        version = versions[0]
    return DESCRIPTORS[descriptor], mod, version, deps


def signatures(z, names, jdk):
    if not names:
        return {}
    if not jdk or not jdk.is_absolute() or len(names) > 8:
        raise ValueError('provide a trusted absolute --jdk and up to eight classes')
    javap = jdk / 'bin' / ('javap.exe' if os.name == 'nt' else 'javap')
    if not javap.is_file():
        raise ValueError('javap missing from selected JDK')
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        # Do not put the jar or its manifest class path on the Java search path.
        for name in names:
            if not CLASS.fullmatch(name):
                raise ValueError('expected a fully qualified Java class name')
            data = read(z, name.replace('.', '/') + '.class', 4 * 1024 * 1024)
            target = Path(tmp) / 'selected.class'
            target.write_bytes(data)
            result = subprocess.run([javap, '-protected', '-s', str(target)], cwd=tmp, capture_output=True,
                                    check=True, timeout=30)
            lines = result.stdout.decode('utf-8', 'replace').splitlines()
            if not any(name in line and '{' in line for line in lines):
                raise ValueError('class declaration not found')
            results[name] = [line.strip() for line in lines if line.strip() and not line.startswith('Compiled from')]
    return results


def inspect(args):
    if not args.jar.is_file() or args.jar.is_symlink():
        raise ValueError('choose a regular local jar')
    with args.jar.open('rb') as src, ZipFile(src) as z:
        entries = z.namelist()
        if len(entries) != len(set(entries)):
            raise ValueError('duplicate jar entry')
        loader, mod, version, deps = metadata(z)
        if not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', mod) or not re.fullmatch(r'[\w.+-]+', version, re.ASCII):
            raise ValueError('invalid mod ID or unresolved version')
        if args.mod and args.mod != mod:
            raise ValueError('wrong host mod ID')
        hits = sorted(n[:-6].replace('/', '.') for n in entries if args.search and n.endswith('.class')
                      and not n.startswith('META-INF/') and any(term.lower() in n.lower() for term in args.search))
        api = signatures(z, args.classes, args.jdk)
        digest = hashlib.sha256()
        src.seek(0)
        for block in iter(lambda: src.read(1024 * 1024), b''):
            digest.update(block)
        return dict(id=mod, version=version, loader=loader, sha256=digest.hexdigest(), dependencies=deps,
                    embedded=sorted(n for n in entries if n.startswith('META-INF/') and n.endswith('.jar')),
                    matches=len(hits), classes=hits[:40], signatures=api)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jar', type=Path)
    parser.add_argument('--mod', help='expected primary mod ID')
    parser.add_argument('--search', action='append', default=[], help='literal class path fragment; repeatable')
    parser.add_argument('--class', dest='classes', action='append', default=[])
    parser.add_argument('--jdk', type=Path)
    parser.add_argument('--out', type=Path, help='new local JSON file instead of stdout')
    args = parser.parse_args()
    try:
        report = json.dumps(inspect(args), indent=2)
        if args.out:
            with args.out.open('x', encoding='utf-8') as stream:
                stream.write(report + '\n')
        else:
            print(report)
    except subprocess.SubprocessError:
        parser.error('javap could not read the selected class; check JDK and class version')
    except (OSError, BadZipFile, KeyError, ValueError, TypeError, AttributeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
