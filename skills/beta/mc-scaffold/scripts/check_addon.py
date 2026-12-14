"""Compare a host's declared target with proposed pins, then optionally check a built add-on."""
import argparse
import hashlib
import json
from pathlib import Path
import re

NUMBER = r'[0-9]+(?:\.[0-9]+)*'
LOADERS = {'fabric': 'fabricloader', 'neoforge': 'neoforge', 'forge': 'forge'}


def numeric(value):
    if not re.fullmatch(NUMBER, value):
        raise ValueError('non-numeric range comparison; check manually')
    parts = list(map(int, value.split('.')))
    while len(parts) > 1 and not parts[-1]:
        parts.pop()
    return parts


def accepts(spec, value, loader):
    if not isinstance(spec, str):
        raise ValueError('missing or compound version constraint; check manually')
    if loader == 'fabric':
        if spec == value or spec == '=' + value:
            return True
        if spec.startswith('>='):
            return numeric(value) >= numeric(spec[2:])
        if re.fullmatch(r'=?[\w.+-]+', spec, re.ASCII):
            return False
    else:
        if re.fullmatch(r'\[[\w.+-]+\]', spec, re.ASCII):
            return spec == '[' + value + ']'
        interval = re.fullmatch(r'(\[|\()\s*(' + NUMBER + r')\s*,\s*(' + NUMBER + r')?\s*(\]|\))', spec)
        if interval and (interval[3] or interval[4] == ')'):
            low, target = numeric(interval[2]), numeric(value)
            if target < low or (target == low and interval[1] == '('):
                return False
            if not interval[3]:
                return True
            high = numeric(interval[3])
            return target < high or (target == high and interval[4] == ']')
    raise ValueError('unsupported version constraint; check manually')


def require(data, name, version):
    dep = data['dependencies'].get(name)
    if not dep or dep['kind'] != 'required' or dep['side'] != 'BOTH':
        raise ValueError(f'expected required common dependency: {name}')
    if not accepts(dep['range'], version, data['loader']):
        raise ValueError(f'incompatible {name} version')


def check(report, jar, mod, args):
    data = json.loads(report.read_bytes())
    if data['id'] != mod or data['loader'] != args.loader:
        raise ValueError('wrong mod ID or loader')
    if not re.fullmatch(r'[\w.+-]+', data['version'], re.ASCII):
        raise ValueError('unresolved mod version')
    digest = hashlib.sha256()
    if not jar.is_file() or jar.is_symlink():
        raise ValueError('select a regular runtime jar')
    with jar.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    if data['sha256'] != digest.hexdigest():
        raise ValueError('jar changed since inspection')
    require(data, 'minecraft', args.minecraft)
    require(data, LOADERS[args.loader], args.loader_version)
    return data


def compare(args):
    if not all(re.fullmatch(NUMBER, pin) for pin in (args.loader_version, args.minecraft)):
        raise ValueError('select exact numeric Minecraft and loader versions')
    host = check(args.host_report, args.host_jar, args.host_id, args)
    for name in args.require_class:
        if not host.get('signatures', {}).get(name):
            raise ValueError('inspect the required class declaration first')
    result = dict(loader=args.loader, loader_version=args.loader_version, minecraft=args.minecraft,
                  host=host['id'], host_version=host['version'], host_sha256=host['sha256'],
                  status='host-target-match', gameplay_verified=False)
    if any((args.addon_report, args.addon_jar, args.addon_id)):
        if not all((args.addon_report, args.addon_jar, args.addon_id)) or args.addon_id == args.host_id:
            raise ValueError('supply add-on report, jar and distinct ID together')
        addon = check(args.addon_report, args.addon_jar, args.addon_id, args)
        if addon['sha256'] == host['sha256']:
            raise ValueError('host and add-on must be distinct')
        require(addon, host['id'], host['version'])
        result.update(id=addon['id'], version=addon['version'], sha256=addon['sha256'], status='addon-metadata-match')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--loader', choices=LOADERS, required=True)
    parser.add_argument('--loader-version', required=True)
    parser.add_argument('--minecraft', required=True)
    parser.add_argument('--require-class', action='append', default=[])
    for kind in ('host', 'addon'):
        for field in ('id', 'report', 'jar'):
            parser.add_argument(f'--{kind}-{field}', type=str if field == 'id' else Path, required=kind == 'host')
    try:
        print(json.dumps(compare(parser.parse_args()), indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
