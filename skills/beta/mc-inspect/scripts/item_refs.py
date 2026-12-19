"""Find possible item references by asset name, without opening PNGs. Python 3.9+."""
import argparse
import io
import json
from pathlib import Path
import re
import struct
import zipfile
import zlib


ROOT = re.compile(r'assets/([a-z0-9_.-]+)/(items|models/item|textures/item)/([a-z0-9_./-]+)\.(json|png)')
FLAT = {'minecraft:item/generated', 'minecraft:item/handheld', 'minecraft:item/handheld_rod',
        'minecraft:builtin/generated'}
ERRORS = (KeyError, OSError, ValueError, RuntimeError, EOFError, OverflowError, struct.error, zipfile.BadZipFile, zlib.error)


class Archive(io.BufferedReader):
    def read(self, size=-1):
        # ZipFile reads the entire central directory before exposing the entry count.
        if size > 8 << 20:
            raise ValueError
        return super().read(65536 + 22 if size < 0 else size)


def resource(value):
    if not isinstance(value, str) or len(value) > 240:
        raise ValueError
    if ':' not in value:
        value = 'minecraft:' + value
    if not re.fullmatch(r'[a-z0-9_.-]+:[a-z0-9_./-]+', value) or any(
            part in ('', '.', '..') for part in value.replace(':', '/').split('/')):
        raise ValueError
    return value


def asset(folder, name, suffix='.json'):
    namespace, path = name.split(':')
    return f'assets/{namespace}/{folder}/{path}{suffix}'


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError
    return data


def invalid_number(value):
    raise ValueError


def document(jar, path):
    entry = jar.getinfo(path)
    if (max(entry.file_size, entry.compress_size) > 65536 or
            entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
        raise ValueError
    data = json.loads(jar.read(entry).decode('utf-8-sig'), object_pairs_hook=unique,
                      parse_constant=invalid_number)
    if not isinstance(data, dict):
        raise ValueError
    return data


def check_texture(jar, names, png, flags):
    if png not in names or not jar.getinfo(png).file_size or jar.getinfo(png).flag_bits & 1:
        flags.add('unresolved')
    if png + '.mcmeta' in names and 'animation' in document(jar, png + '.mcmeta'):
        flags.add('animation')


def inspect_model(jar, names, row):
    flags = row['flags']
    if row['source'] == 'texture':
        flags.add('name-only')
        check_texture(jar, names, row['entry'], flags)
        return
    if row['source'] == 'definition':
        definition = document(jar, row['entry'])
        node = definition.get('model')
        if not isinstance(node, dict):
            raise ValueError
        kind = resource(node.get('type'))
        if kind != 'minecraft:model':
            flags.add('dynamic' if kind in ('minecraft:condition', 'minecraft:select',
                      'minecraft:range_dispatch', 'minecraft:composite') else 'special')
            return
        if 'tints' in node and node['tints'] != []:
            flags.add('tints')
        if (node.keys() - {'type', 'model', 'tints'} or
                definition.keys() - {'model', 'hand_animation_on_swap', 'oversized_in_gui'}):
            flags.add('custom')
        model = resource(node.get('model'))
    else:
        ns, path = row['item'].split(':')
        model = resource(f'{ns}:item/{path}')

    textures = {}
    chain = row['models']
    while True:
        if model in chain or len(chain) >= 16:
            raise ValueError
        chain.append(model)
        path = asset('models', model)
        if model == 'minecraft:builtin/entity':
            flags.add('special')
            return
        if model in FLAT and path not in names:
            break  # assumed vanilla template, not a claim about pack priority
        data = document(jar, path)
        if 'overrides' in data:
            flags.add('overrides')
        if 'elements' in data or 'loader' in data:
            flags.add('special')
        if data.keys() - {'parent', 'textures', 'display', 'gui_light', 'ambientocclusion',
                          'overrides', 'elements', 'loader'}:
            flags.add('custom')
        mapping = data.get('textures', {})
        if not isinstance(mapping, dict) or len(mapping) > 64:
            raise ValueError
        for key, value in mapping.items():
            if not isinstance(value, str) or max(len(key), len(value)) > 240:
                raise ValueError
            textures.setdefault(key, value)  # child wins, including aliases used by a parent
        if 'parent' not in data and 'special' in flags:
            break
        model = resource(data.get('parent'))

    layers = sorted(k for k in textures if re.fullmatch('layer[0-9]+', k))
    if len(layers) > 1:
        flags.add('layers')
    if 'layer0' not in layers or len(layers) > 8:
        raise ValueError
    for layer in layers:
        value = textures[layer]
        for _ in range(16):
            if not value.startswith('#'):
                break
            value = textures.get(value[1:], '')
        png = asset('textures', resource(value), '.png')
        row['textures'][layer] = png
        check_texture(jar, names, png, flags)


def search(jar, terms):
    if len(jar.infolist()) > 60000:
        raise ValueError
    names = set()
    roots = {}
    priority = {'items': (0, 'definition'), 'models/item': (1, 'legacy'), 'textures/item': (2, 'texture')}
    for info in jar.infolist():
        name = info.filename
        if not name.startswith('assets/'):
            continue
        if name != info.orig_filename or name in names:
            raise ValueError
        names.add(name)
        match = ROOT.fullmatch(name)
        if not match:
            continue
        ns, folder, path, ext = match.groups()
        if (ext == 'png') != (folder == 'textures/item') or not any(t in path for t in terms):
            continue
        item = resource(ns + ':' + path)
        rank, source = priority[folder]
        roots[item] = min(roots.get(item, (3,)), (rank, name, source))
    results = []
    for item in sorted(roots, key=lambda i: (roots[i][0], i))[:32]:
        _, entry, source = roots[item]
        row = dict(item=item, source=source, entry=entry, models=[], textures={}, flags=set())
        try:
            inspect_model(jar, names, row)
        except ERRORS:
            row['flags'].add('unresolved')
        row['flags'] = sorted(row['flags'])
        row['flat_candidate'] = not row['flags']
        results.append(row)
    return dict(matches=len(roots), truncated=len(roots) > len(results), results=results)


def scan(path, terms):
    try:
        if (path.as_posix().startswith('//') or path.suffix.lower() not in ('.jar', '.zip')
                or not path.is_file() or path.stat().st_size > 512 << 20):
            raise ValueError
        with Archive(io.FileIO(path, 'r')) as stream, zipfile.ZipFile(stream) as jar:
            return search(jar, terms)
    except ERRORS:
        return {'error': 'unreadable, ambiguous or over limit', 'results': []}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error('expected 1-8 local jars/zips and 1-16 short item terms (--term per synonym)')


def main():
    parser = Parser(description=__doc__, prog='item_refs.py')
    parser.add_argument('archives', nargs='+', type=Path)
    parser.add_argument('--term', action='append', required=True, type=str.lower)
    args = parser.parse_args()
    if len(args.archives) > 8 or len(args.term) > 16 or not all(
            re.fullmatch('[a-z0-9_./-]{1,64}', t) for t in args.term):
        parser.error('invalid input')
    archives = [scan(path, args.term) for path in args.archives]
    print(json.dumps({'scope': 'metadata only; runtime tint and rendering unknown; rights unchecked',
                      'archives': archives}, indent=2))
    return int(any('error' in a for a in archives))


if __name__ == '__main__':
    raise SystemExit(main())
