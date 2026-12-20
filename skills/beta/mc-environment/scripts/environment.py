"""Inventory local build candidates or estimate a selected toolchain's footprint. No installs or network access."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from tool_candidates import locate


def pin(path, key):
    text = path.read_text(encoding='utf-8')
    values = re.findall(r'(?m)^[ \t]*' + key + r'[ \t]*=[ \t]*([^\n]*)$', text)
    if len(values) > 1:
        raise ValueError(f'duplicate {key}')
    return values[0].strip() if values else None


def project_pins(project, java, gradle):
    if project:
        if not project.is_dir():
            raise ValueError('expected an existing project folder')
        props = project / 'gradle.properties'
        wrapper = project / 'gradle/wrapper/gradle-wrapper.properties'
        if props.is_file():
            j = pin(props, 'java_version')
            g = pin(props, 'gradle_version')
            if (j and java is not None and int(j) != java) or (g and gradle and g != gradle):
                raise ValueError('requested toolchain differs from project pins')
            java, gradle = int(j) if j else java, g or gradle
        if wrapper.is_file():
            url = (pin(wrapper, 'distributionUrl') or '').replace('\\:', ':')
            match = re.fullmatch(r'https://services\.gradle\.org/distributions/gradle-(\d+(?:\.\d+){1,2})-(?:bin|all)\.zip', url)
            if not match or (gradle and match[1] != gradle):
                raise ValueError('unexpected or conflicting wrapper distribution; inspect manually')
            gradle = match[1]
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,2}', gradle or '') or not java or java <= 0:
        raise ValueError('read project or starter pins first: supply --java MAJOR and --gradle EXACT.VERSION or --project with both pins')
    return java, gradle


def doctor(args):
    java, version = project_pins(args.project, args.java, args.gradle)
    jdk, gradle, has_javap = locate(java, version, args.jdk, args.gradle_home, args.require_javap)
    report = dict(java_major=java, gradle_version=version, jdk_found=bool(jdk),
                  javap_found=has_javap, gradle_found=bool(gradle), launcher_verified=False)
    if args.version_report:
        text = args.version_report.read_text(encoding='utf-8-sig')
        builds = re.findall(r'^Gradle (\S+)[ \t]*$', text, re.M)
        runtimes = re.findall(r'^(?:Launcher JVM|JVM):[ \t]+(\d+)(?=[. +\-]|$)', text, re.M)
        expected = java if args.launcher_java is None else args.launcher_java
        if expected < 1 or builds != [version] or runtimes != [str(expected)]:
            raise ValueError('Gradle version or launcher JVM missing, ambiguous or mismatched')
        report.update(launcher_java=int(runtimes[0]), version_report_match=True)
    elif args.launcher_java is not None:
        raise ValueError('--launcher-java needs --version-report')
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
    find = commands.add_parser('find-instances', help='look for local launcher markers in selected locations')
    find.add_argument('--standard', action='store_true', help='platform defaults only')
    find.add_argument('--fixed-drives', action='store_true', help='Windows: portable candidates at fixed drive roots')
    find.add_argument('--root', type=Path, action='append', default=[], help='launcher root, instance or game folder')
    find.add_argument('--instances-dir', type=Path, action='append', default=[], help='custom MultiMC instance list')
    find.add_argument('--portable-root', type=Path, action='append', default=[], help='parent of portable launchers')
    find.add_argument('--show-paths', action='store_true', help='private local inspection only')
    check = commands.add_parser('doctor', help='find exact build tool candidates without launching them')
    check.add_argument('--project', type=Path, help='read literal Java and Gradle pins and the wrapper URL')
    check.add_argument('--java', type=int)
    check.add_argument('--gradle')
    check.add_argument('--require-javap', action='store_true')
    check.add_argument('--version-report', type=Path, help='compare saved gradle --version output')
    check.add_argument('--launcher-java', type=int, help='if the launcher differs from the compiler JDK')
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
        if args.action == 'find-instances':
            from instances import discover
            report, ok = discover(args), True
        elif args.action == 'doctor':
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
