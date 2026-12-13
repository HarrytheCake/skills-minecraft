"""Inventory local build candidates or estimate a selected toolchain's footprint. No installs or network access."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys


def java_homes():
    if os.getenv('JAVA_HOME'):
        yield Path(os.environ['JAVA_HOME'])
    javac = shutil.which('javac')
    if javac:
        yield Path(javac).resolve().parent.parent
    bases = [Path.home() / '.jdks']
    if os.name == 'nt':
        if os.getenv('ProgramFiles'):
            bases.append(Path(os.environ['ProgramFiles']) / 'Java')
    elif sys.platform == 'darwin':
        for root in (Path('/Library'), Path.home() / 'Library'):
            yield from (root / 'Java/JavaVirtualMachines').glob('*/Contents/Home')
    else:
        bases.append(Path('/usr/lib/jvm'))
    for base in bases:
        yield from sorted(base.glob('*'))


def gradle_homes(version):
    if os.getenv('GRADLE_HOME'):
        yield Path(os.environ['GRADLE_HOME'])
    launcher = shutil.which('gradle')
    if launcher:
        yield Path(launcher).resolve().parent.parent
    cache = Path(os.environ.get('GRADLE_USER_HOME') or Path.home() / '.gradle')
    yield from sorted(cache.glob(f'wrapper/dists/gradle-{version}-*/*/gradle-{version}'))


def matches_jdk(home, major):
    exe = '.exe' if os.name == 'nt' else ''
    if not all((home / 'bin' / (name + exe)).is_file() for name in ('java', 'javac')):
        return False
    try:
        text = (home / 'release').read_text(encoding='utf-8')
    except OSError:
        return False
    return bool(re.search(r'^JAVA_VERSION="' + re.escape(str(major)) + r'(?:[.+\-"])', text, re.MULTILINE))


def matches_gradle(home, version):
    launcher = 'gradle.bat' if os.name == 'nt' else 'gradle'
    return ((home / 'bin' / launcher).is_file() and (home / 'lib' / f'gradle-launcher-{version}.jar').is_file())


def doctor(args):
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,2}', args.gradle) or args.java <= 0:
        raise ValueError('specify a Java major and an exact stable Gradle version')
    jdks = [args.jdk] if args.jdk else java_homes()
    gradles = [args.gradle_home] if args.gradle_home else gradle_homes(args.gradle)
    jdk = next((home for home in jdks if matches_jdk(home, args.java)), None)
    gradle = next((home for home in gradles if matches_gradle(home, args.gradle)), None)
    report = dict(java_major=args.java, gradle_version=args.gradle, jdk_found=bool(jdk),
                  gradle_found=bool(gradle), launcher_verified=False)
    if args.show_paths:
        report['jdk_home'] = str(jdk.resolve()) if jdk else None
        report['gradle_home'] = str(gradle.resolve()) if gradle else None
    return report, bool(jdk and gradle)


def footprint(items, scratch, free, download_limit, disk_limit):
    if not isinstance(items, list) or not items:
        raise ValueError('expected a nonempty list of selected components')
    names = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {'name', 'present', 'download', 'installed'}:
            raise ValueError('each component needs name, present, download and installed')
        name = item['name']
        if not isinstance(name, str) or not name.strip() or name.strip().casefold() in names:
            raise ValueError('list each shared component exactly once')
        names.add(name.strip().casefold())
        if type(item['present']) is not bool:
            raise ValueError('present must be true or false')
        for key in ('download', 'installed'):
            value = item[key]
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError('sizes must be nonnegative integer bytes or null')
    if any(n is not None and n < 0 for n in (scratch, download_limit, disk_limit)):
        raise ValueError('limits and temporary space must be nonnegative bytes')
    missing = [item for item in items if not item['present']]

    def total(rows, key):
        sizes = [item[key] for item in rows]
        return None if None in sizes else sum(sizes)

    download = total(missing, 'download')
    additional = total(missing, 'installed')
    peak = additional + scratch if additional is not None and scratch is not None else None
    limit = free if disk_limit is None else min(free, disk_limit)
    min_peak = sum(row['installed'] or 0 for row in missing) + (scratch or 0)
    min_transfer = sum(row['download'] or 0 for row in missing)
    if min_peak > limit or (download_limit is not None and min_transfer > download_limit):
        verdict = 'over-budget'
    elif peak is None or download is None:
        verdict = 'unknown'
    else:
        verdict = 'fits'
    return dict(units='bytes', cold_download=total(items, 'download'), total_installed=total(items, 'installed'),
                additional_download=download, additional_installed=additional, peak_extra_disk=peak,
                free_disk=free, missing_count=len(missing), incremental_budget=verdict)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    check = commands.add_parser('doctor', help='find exact build tool candidates without launching them')
    check.add_argument('--java', type=int, required=True)
    check.add_argument('--gradle', required=True)
    check.add_argument('--jdk', type=Path)
    check.add_argument('--gradle-home', type=Path)
    check.add_argument('--show-paths', action='store_true', help='private local inspection only')
    budget = commands.add_parser('budget', help='compare a component list with incremental limits in bytes')
    budget.add_argument('inventory', type=Path)
    budget.add_argument('--volume', required=True, type=Path, help='existing folder on the target volume')
    budget.add_argument('--scratch', type=int, help='peak temporary bytes including retained installers')
    budget.add_argument('--max-download', type=int)
    budget.add_argument('--max-disk', type=int)
    args = parser.parse_args()
    try:
        if args.action == 'doctor':
            report, ok = doctor(args)
        else:
            if not args.volume.is_dir():
                raise ValueError('choose an existing target folder')
            report = footprint(json.loads(args.inventory.read_bytes()), args.scratch, shutil.disk_usage(args.volume).free,
                               args.max_download, args.max_disk)
            ok = report['incremental_budget'] == 'fits'
        print(json.dumps(report))
        return 0 if ok else 1
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    sys.exit(main())
