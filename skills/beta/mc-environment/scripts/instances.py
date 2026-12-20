"""Bounded launcher discovery. Check layout markers, never profile contents."""
import os
from pathlib import Path
import stat
import sys


LIMIT = 256


def standard_roots():
    home = Path.home()
    if sys.platform == 'win32':
        data = Path(os.environ.get('APPDATA') or home / 'AppData/Roaming')
        yield data / '.minecraft'
    elif sys.platform == 'darwin':
        data = home / 'Library/Application Support'
        yield data / 'minecraft'
    else:
        data = Path(os.environ.get('XDG_DATA_HOME') or home / '.local/share')
        yield home / '.minecraft'
        yield home / '.var/app/org.prismlauncher.PrismLauncher/data/PrismLauncher'
    yield data / 'PrismLauncher'
    yield data / 'MultiMC'


def fixed_drives():
    if sys.platform == 'win32':
        import ctypes
        kernel = ctypes.windll.kernel32
        mask = kernel.GetLogicalDrives()
        for i in range(26):
            root = chr(65 + i) + ':/'
            if mask & (1 << i) and kernel.GetDriveTypeW(root) == 3:
                yield Path(root)


def redirected(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400


def children(root, row):
    with os.scandir(root) as entries:
        for i, item in enumerate(entries):
            if i == LIMIT:
                row['truncated'] = True
                break
            yield Path(item.path)


def discover(args):
    rows, seen = [], set()

    def probe(root, kind):
        if (kind, root.absolute()) in seen:
            return
        seen.add((kind, root.absolute()))
        row = dict(scope=kind, status='checked', matches=[])
        rows.append(row)
        if args.show_paths:
            row['root'] = str(root.absolute())

        def match(layout, folder):
            item = {'layout': layout}
            if args.show_paths:
                item['path'] = str(folder.absolute())
            row['matches'].append(item)

        try:
            if redirected(root):
                row['status'] = 'skipped link'
            elif not root.is_dir():
                row['status'] = 'not a directory'
            elif kind == 'portable parent':
                for folder in children(root, row):
                    if folder.name.lower().startswith(('prism', 'multimc', '.minecraft', 'minecraft')):
                        probe(folder, 'portable candidate')
            elif (root / 'instance.cfg').is_file() or (root / 'mmc-pack.json').is_file():
                match('MultiMC family', root)
            elif (root / 'versions').is_dir() or any((root / name).is_file() for name in (
                    'launcher_profiles.json', 'launcher_profiles_microsoft_store.json')):
                match('possible Java launcher root', root)
            elif (root / 'mods').is_dir():
                match('game folder', root)
            elif (root / 'instances').is_dir() or root.name.lower() == 'instances' or kind == 'instance list':
                base = root if kind == 'instance list' or not (root / 'instances').is_dir() else root / 'instances'
                if redirected(base):
                    row['status'] = 'skipped link'
                    return
                for folder in children(base, row):
                    if redirected(folder):
                        row['skipped_links'] = row.get('skipped_links', 0) + 1
                    elif (folder / 'instance.cfg').is_file() or (folder / 'mmc-pack.json').is_file():
                        match('MultiMC family', folder)
        except FileNotFoundError:
            row['status'] = 'missing or disappeared'
        except OSError:
            row['status'] = 'inaccessible or incomplete'

    for kind, roots in [('explicit', args.root), ('instance list', args.instances_dir),
                        ('standard', standard_roots() if args.standard else []),
                        ('portable parent', args.portable_root),
                        ('portable parent', fixed_drives() if args.fixed_drives else [])]:
        for root in roots:
            probe(root, kind)
    if not rows:
        raise ValueError('choose --root, --instances-dir, --standard, --portable-root or available Windows --fixed-drives')
    return {'coverage': rows, 'limit_per_directory': LIMIT,
            'limits': 'Requested roots only. No recursive drive search or profile reads. Portable names: Prism*, MultiMC*, Minecraft*, .minecraft*. Custom, nested and redirected locations may be missed.'}
