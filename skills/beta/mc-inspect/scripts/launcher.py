"""Resolve one local game folder and its selected version. Never open launcher profiles."""
import json
from pathlib import Path
import re


COMPONENTS = {'net.minecraftforge': 'forge', 'net.neoforged': 'neoforge',
              'net.neoforged.neoforge': 'neoforge', 'net.fabricmc.fabric-loader': 'fabric',
              'org.quiltmc.quilt-loader': 'quilt'}
LIBRARIES = {'net.fabricmc:fabric-loader': 'fabric', 'org.quiltmc:quilt-loader': 'quilt',
             'net.minecraftforge:forge': 'forge', 'net.minecraftforge:fmlloader': 'forge',
             'net.neoforged:neoforge': 'neoforge'}


def identifier(value):
    if not isinstance(value, str) or value.endswith('.') or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_+.-]{0,127}', value):
        raise ValueError('expected an exact local version ID, not a path or alias')
    return value


def metadata(file):
    if file.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('oversized launcher metadata')
    data = json.loads(file.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('expected a version object')
    return data


def result(game, loaders):
    if len(loaders) > 1:
        raise ValueError('conflicting loader metadata; confirm the selected version')
    loader, version = next(iter(loaders), (None, None))
    return {'minecraft': game, 'loader': loader, 'loader_version': version}


def versions(instance):
    try:
        return read_versions(instance)
    except (OSError, json.JSONDecodeError, UnicodeError) as exc:
        raise SystemExit('missing or unreadable version metadata; check the selected version and parents') from exc
    except (TypeError, AttributeError) as exc:
        raise SystemExit('malformed launcher metadata') from exc
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


def read_versions(instance):
    if not instance:
        return result(None, set())
    if instance.is_file():
        return official(instance)
    file = instance / 'mmc-pack.json'
    games, loaders = set(), set()
    if file.is_file():
        for component in metadata(file).get('components', []):
            uid = component.get('uid')
            if uid == 'net.minecraft':
                games.add(identifier(component.get('version')))
            elif uid in COMPONENTS:
                loaders.add((COMPONENTS[uid], identifier(component.get('version'))))
    if len(games) > 1:
        raise ValueError('conflicting Minecraft components')
    return result(next(iter(games), None), loaders)


def official(file):
    root = file.parent.parent
    current = identifier(file.parent.name)
    if root.name != 'versions' or file.name != current + '.json':
        raise ValueError('select versions/<id>/<id>.json, not a launcher profile')
    seen, loaders = set(), set()
    for _ in range(12):
        path = root / current / (current + '.json')
        if current in seen or path.resolve() != path:
            raise ValueError('cyclic or redirected version chain')
        seen.add(current)
        data = metadata(path)
        if data.get('id') != current:
            raise ValueError('version ID does not match its directory')
        for library in data.get('libraries', []):
            parts = library.get('name', '').split(':')
            key = ':'.join(parts[:2])
            if key in LIBRARIES:
                if len(parts) < 3:
                    raise ValueError('missing loader version')
                loaders.add((LIBRARIES[key], identifier(parts[2])))
        if 'inheritsFrom' not in data:
            if not re.fullmatch(r'\d+(?:\.\d+){1,2}(?:-(?:rc|pre|snapshot)[-\d]+)?|\d{2}w\d{2}[a-z]', current):
                raise ValueError('unconfirmed vanilla base; select a concrete installed game version')
            return result(current, loaders)
        current = identifier(data['inheritsFrom'])
    raise ValueError('version chain too deep')


def vanilla_jar(instance, mc):
    if not instance or not mc:
        return None
    identifier(mc)
    if instance.is_file():
        jar = instance.parent.parent / mc / (mc + '.jar')
        return jar if jar.resolve() == jar and jar.is_file() else None
    for root in (instance.parent.parent, instance.parent):
        jar = root / 'libraries/com/mojang/minecraft' / mc / f'minecraft-{mc}-client.jar'
        if jar.is_file():
            return jar
    return None


def selection(argv):
    if '--official-version' not in argv:
        return None
    i = argv.index('--official-version')
    if argv.count('--official-version') != 1 or i + 1 >= len(argv):
        raise SystemExit('select exactly one --official-version versions/<id>/<id>.json')
    return argv[i + 1]


def game_dir(path, selected=None):
    folder = Path(path).resolve()
    markers = ('instance.cfg', 'mmc-pack.json')
    parent = folder.parent
    in_instance = folder.name in ('minecraft', '.minecraft') and any((parent / n).is_file() for n in markers)
    prism = any((folder / n).is_file() for n in markers)
    if selected is not None:
        file = Path(selected).absolute()
        if (in_instance or prism or not folder.is_dir() or not file.is_file()
                or file.parent.parent.name != 'versions' or file.name != file.parent.name + '.json'):
            raise SystemExit('confirm the game folder and installed official version file')
        return folder, file
    if in_instance and folder.is_dir():
        return folder, parent
    if not prism and (folder / 'mods').is_dir():
        return folder, None
    choices = [folder / sub for sub in ('minecraft', '.minecraft')
               if (folder / sub / 'mods').is_dir() or (prism and (folder / sub).is_dir())]
    if len(choices) != 1:
        raise SystemExit('confirm a single game folder; for official installations add --official-version')
    return choices[0], folder
