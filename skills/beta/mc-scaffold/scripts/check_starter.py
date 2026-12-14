"""Check a starter's built jar against its project and optionally a previously tested SHA-256."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from scaffold import properties


def digest(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(65536), b''):
        result.update(block)
    return result.hexdigest()


def expanded_metadata(project):
    pins = properties(project)
    resources = project / 'src/main/resources'
    text = (resources / 'fabric.mod.json').read_text(encoding='utf-8')
    for key in ('version', 'minecraft', 'java', 'loader'):
        prop = 'mod_version' if key == 'version' else key + '_version'
        text = text.replace('@' + key + '@', pins[prop])
    metadata = json.loads(text)
    if metadata['version'] != pins['mod_version'] or metadata['depends']['minecraft'] != pins['minecraft_version']:
        raise ValueError('source metadata disagrees with project pins')
    if metadata['depends']['fabricloader'] != '>=' + pins['loader_version'] or metadata['depends']['java'] != '>=' + pins['java_version']:
        raise ValueError('loader or Java dependency differs from starter pins')
    return pins, metadata


def check(project, jar, expected=None):
    pins, metadata = expanded_metadata(project)
    resources = project / 'src/main/resources'
    entries = metadata['entrypoints']['main']
    if not isinstance(entries, list) or not entries or not all(isinstance(e, str) and e for e in entries):
        raise ValueError('expected starter main classes')
    with jar.open('rb') as stream, ZipFile(stream) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('duplicate jar entries')
        if archive.getinfo('fabric.mod.json').file_size > 1024 * 1024 or json.loads(archive.read('fabric.mod.json')) != metadata:
            raise ValueError('built metadata differs from project')
        for entry in entries:
            with archive.open(entry.replace('.', '/') + '.class') as cls:
                header = cls.read(10)
                if len(header) != 10 or header[:4] != bytes.fromhex('cafebabe'):
                    raise ValueError('invalid main class header')
                if int.from_bytes(header[6:8], 'big') > 44 + int(pins['java_version']):
                    raise ValueError('main class requires a newer Java runtime')
        extra = {name for name in names if name.startswith(('data/', 'assets/')) and not name.endswith('/')}
        for path in resources.rglob('*'):
            if path.is_symlink() or path.resolve() != path.absolute():
                raise ValueError('redirected project resource')
            name = path.relative_to(resources).as_posix()
            if not path.is_file() or name == 'fabric.mod.json':
                continue
            if archive.getinfo(name).file_size != path.stat().st_size:
                raise ValueError(f'wrong size: {name}')
            with archive.open(name) as built, path.open('rb') as source:
                if digest(built) != digest(source):
                    raise ValueError(f'stale resource: {name}')
            extra.discard(name)
        if extra:
            raise ValueError(f'unexpected packaged resource: {min(extra)}')
        stream.seek(0)
        sha = digest(stream)
    if expected is not None and sha != expected.lower():
        raise ValueError('jar differs from the tested SHA-256')
    return dict(id=metadata['id'], version=metadata['version'], minecraft=pins['minecraft_version'], sha256=sha)


def wrapper(project, expected_jar, expected_zip):
    if not all(isinstance(s, str) and re.fullmatch('[0-9a-fA-F]{64}', s) for s in (expected_jar, expected_zip)):
        raise ValueError('supply both official SHA-256 values')
    base = project / 'gradle/wrapper'
    version = properties(project)['gradle_version']
    if not re.fullmatch(r'\d+(?:\.\d+){1,2}', version):
        raise ValueError('expected stable Gradle version')
    fields = {}
    for line in (base / 'gradle-wrapper.properties').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.lstrip().startswith(('#', '!')):
            continue
        key, sep, value = line.partition('=')
        if not sep or not re.fullmatch('[a-zA-Z0-9.]+', key) or key in fields or value.endswith('\\'):
            raise ValueError('expected unique, single-line wrapper properties')
        fields[key] = value.replace('\\:', ':')
    if fields['distributionUrl'] != f'https://services.gradle.org/distributions/gradle-{version}-bin.zip':
        raise ValueError('unexpected Gradle distribution URL')
    if fields.get('distributionSha256Sum', '').lower() != expected_zip.lower():
        raise ValueError('missing or incorrect distributionSha256Sum')
    with (base / 'gradle-wrapper.jar').open('rb') as stream:
        if digest(stream) != expected_jar.lower():
            raise ValueError('wrapper jar SHA-256 mismatch')
    return {'wrapper_pin_match': True, 'gradle': version}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('jar', type=Path, nargs='?')
    parser.add_argument('--sha256')
    parser.add_argument('--wrapper-sha256')
    parser.add_argument('--distribution-sha256')
    args = parser.parse_args()
    try:
        result = {}
        if args.wrapper_sha256 or args.distribution_sha256:
            result.update(wrapper(args.project, args.wrapper_sha256, args.distribution_sha256))
        if args.jar:
            result.update(check(args.project, args.jar, args.sha256))
        elif not result or args.sha256:
            parser.error('supply a built jar or both wrapper checksums')
        print(json.dumps(result))
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
