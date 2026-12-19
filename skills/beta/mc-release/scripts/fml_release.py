"""Check one common-side Forge or NeoForge add-on against its required runtime host."""
import re

DESCRIPTORS = {'fabric.mod.json': 'fabric', 'META-INF/mods.toml': 'forge',
               'META-INF/neoforge.mods.toml': 'neoforge'}
NUMBER = r'[0-9]+(?:\.[0-9]+)*'
FIELDS = ('modId', 'version', 'versionRange', 'type', 'mandatory', 'side')
# A bare, "basic" or 'literal' TOML key, then '=' or the '.' of a dotted key. Escapes in keys are not read.
KEY = re.compile(r'''(?:([A-Za-z0-9_-]+)|"([^"\\]*)"|'([^']*)')\s*([.=])''')


def loader_of(archive):
    names = archive.namelist()
    descriptors = [loader for name, loader in DESCRIPTORS.items() if name in names]
    if len(names) != len(set(names)) or len(descriptors) != 1 or 'quilt.mod.json' in names:
        raise ValueError('ambiguous jar or missing loader descriptor')
    return descriptors[0]


def read(archive, name):
    if archive.getinfo(name).file_size > 1024 * 1024:
        raise ValueError('oversized jar metadata')
    return archive.read(name).decode('utf-8-sig')


def split_key(line):
    """Return a key/value line's unquoted key and its value; refuse dotted or unreadable keys."""
    match = KEY.match(line)
    if not match:
        raise ValueError('unreadable metadata key; review manually')
    if match[4] == '.':
        raise ValueError('unsupported dotted key; review manually')
    key = next(part for part in match.groups()[:3] if part is not None)
    return key, line[match.end():].strip()


def depth(value):
    """Net count of '[' minus ']' outside strings and comments, to skip multi-line arrays."""
    count, quote, chars = 0, None, iter(value)
    for char in chars:
        if quote:
            if char == '\\' and quote == '"':
                next(chars, None)
            elif char == quote:
                quote = None
        elif char in '"\'':
            quote = char
        elif char == '#':
            break
        else:
            count += (char == '[') - (char == ']')
    return count


def metadata(archive, loader):
    descriptor = 'META-INF/neoforge.mods.toml' if loader == 'neoforge' else 'META-INF/mods.toml'
    mods, tables = [], []
    multiline, array = None, 0
    fields = {}
    for line in read(archive, descriptor).splitlines():
        line = line.strip()
        if multiline:
            if multiline in line:
                multiline = None
            continue
        if array:
            array += depth(line)
            continue
        if not line or line.startswith('#'):
            continue
        if line.startswith('['):
            header = line.split('#', 1)[0].strip()
            fields = {}
            if re.fullmatch(r'\[\[\s*mods\s*\]\]', header):
                mods.append(fields)
            elif re.match(r'^\[\[\s*dependencies', header):
                match = re.fullmatch(r'''\[\[\s*dependencies\.(["']?)([\w-]+)\1\s*\]\]''', header)
                if not match:
                    raise ValueError('unsupported dependency table')
                tables.append((match[2], fields))
            elif 'dependencies' in header or 'mods' in header:
                raise ValueError('unsupported metadata table')
            continue
        key, value = split_key(line)
        if key not in FIELDS:
            if value.startswith(("'''", '"""')) and value[:3] not in value[3:]:
                multiline = value[:3]
            elif value.startswith('['):
                array = max(depth(value), 0)
            continue
        if key == 'mandatory':
            match = re.fullmatch(r'(true|false)\s*(?:#.*)?', value)
        else:
            match = re.fullmatch(r'''(["'])([^"'\\]*)\1\s*(?:#.*)?''', value)
        if not match or key in fields:
            raise ValueError('unsupported or duplicate mod field')
        fields[key] = match[1] if key == 'mandatory' else match[2]
    if multiline or array or len(mods) != 1 or not {'modId', 'version'} <= mods[0].keys():
        raise ValueError('expected one mod with simple FML metadata')
    mod, version = mods[0]['modId'], mods[0]['version']
    if version == '${file.jarVersion}':
        manifest = read(archive, 'META-INF/MANIFEST.MF').replace('\r\n', '\n')
        values = re.findall(r'^Implementation-Version: (.+)$', manifest.split('\n\n')[0], re.M)
        if len(values) != 1:
            raise ValueError('unresolved jar version')
        version = values[0]
    if not re.fullmatch(r'[a-z][a-z0-9_]{1,63}', mod) or not re.fullmatch(r'[A-Za-z0-9_.+-]+', version):
        raise ValueError('invalid mod ID or unresolved version')
    deps = {}
    for owner, row in tables:
        if 'modId' not in row:
            raise ValueError('dependency without modId')
        name = row['modId']
        if owner != mod or name in deps:
            raise ValueError('ambiguous dependency owner or duplicate ID')
        deps[name] = row
    return mod, version, deps


def numeric(value):
    if not re.fullmatch(NUMBER, value):
        raise ValueError('non-numeric version range; review manually')
    parts = list(map(int, value.split('.')))
    while len(parts) > 1 and not parts[-1]:
        parts.pop()
    return parts


def accepts(spec, value):
    if re.fullmatch(r'\[[\w.+-]+\]', spec, re.ASCII):
        return spec == '[' + value + ']'
    interval = re.fullmatch(r'(\[|\()\s*(' + NUMBER + r')\s*,\s*(' + NUMBER + r')?\s*(\]|\))', spec)
    if not interval or (not interval[3] and interval[4] != ')'):
        raise ValueError('unsupported version constraint; review manually')
    low, target = numeric(interval[2]), numeric(value)
    if target < low or (target == low and interval[1] == '('):
        return False
    if not interval[3]:
        return True
    high = numeric(interval[3])
    return target < high or (target == high and interval[4] == ']')


def require(deps, loader, name, version):
    row = deps.get(name, {})
    if loader == 'forge':
        required = row.get('mandatory') == 'true' and 'type' not in row
    else:
        required = row.get('type') == 'required' and 'mandatory' not in row
    if not required or row.get('side', 'BOTH') != 'BOTH':
        raise ValueError(f'expected required common dependency: {name}')
    if not accepts(row.get('versionRange', ''), version):
        raise ValueError(f'incompatible {name} version')


def pair(addon, host, loader, loader_version, game):
    if loader not in ('forge', 'neoforge') or loader_of(host) != loader or loader_of(addon) != loader:
        raise ValueError('host, add-on and tested loader must match')
    if not all(re.fullmatch(NUMBER, pin) for pin in (loader_version, game)):
        raise ValueError('expected exact numeric game and loader versions')
    mod, version, deps = metadata(addon, loader)
    host_id, host_version, host_deps = metadata(host, loader)
    if host_id == mod or {host_id, mod} & {'minecraft', 'forge', 'neoforge'}:
        raise ValueError('expected distinct host and add-on IDs')
    for requirements in (deps, host_deps):
        require(requirements, loader, 'minecraft', game)
        require(requirements, loader, loader, loader_version)
    require(deps, loader, host_id, host_version)
    entries = addon.namelist()
    if any(name.lower().endswith('.jar') or name.lower().startswith('meta-inf/jarjar/') for name in entries):
        raise ValueError('nested jars need manual verification; never bundle the host')
    if any(name.endswith('.class') for name in set(entries).intersection(host.namelist())):
        raise ValueError('overlapping host classes; check for shading')
    return dict(id=mod, version=version, host=host_id, host_version=host_version)
