"""Preview one tested Fabric jar or compare it with a saved release listing and independent download."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile


def hashes(path):
    sha256, sha512 = hashlib.sha256(), hashlib.sha512()
    with path.open('rb') as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b''):
            sha256.update(chunk)
            sha512.update(chunk)
    return sha256.hexdigest(), sha512.hexdigest()


def candidate(jar, tested, notes):
    if not re.fullmatch(r'[A-Za-z0-9_.+-]+\.jar', jar.name) or jar.name.endswith(('-sources.jar', '-javadoc.jar', '-dev.jar')):
        raise ValueError('choose a named runtime jar')
    if jar.is_symlink() or not jar.is_file():
        raise ValueError('expected a local runtime file')
    sha, sha512 = hashes(jar)
    if sha != tested['sha256']:
        raise ValueError('jar differs from tested build; test again')
    if not notes.strip():
        raise ValueError('empty release notes')
    with ZipFile(jar) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.getinfo('fabric.mod.json').file_size > 1024 * 1024:
            raise ValueError('ambiguous jar or oversized metadata')
        meta = json.loads(archive.read('fabric.mod.json'))
    if not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', meta['id']):
        raise ValueError('invalid mod ID')
    if meta['id'] != tested['id'] or meta['version'] != tested['version']:
        raise ValueError('mod ID or version differs from test record')
    sides = {'client': ['client'], 'server': ['server'], '*': ['client', 'server']}.get(meta.get('environment', '*'))
    checks = tested.get('checks')
    if not sides or not isinstance(checks, dict) or any(checks.get(s) != 'pass' for s in sides):
        raise ValueError('missing gameplay evidence for a required side')
    game = tested['minecraft']
    if not re.fullmatch(r'[A-Za-z0-9_.+-]+', game) or meta['depends']['minecraft'] not in (game, '=' + game):
        raise ValueError('requires the exact tested Minecraft pin; review ranges manually')
    if not re.fullmatch(r'[A-Za-z0-9_.+-]+', meta['version']):
        raise ValueError('expected a resolved version')
    return dict(id=meta['id'], version=meta['version'], loader='fabric', minecraft=game, file=jar.name,
                size=jar.stat().st_size, sha256=sha, sha512=sha512, notes_sha256=hashlib.sha256(notes).hexdigest())


def match(records, job):
    if not isinstance(records, list):
        raise ValueError('expected a saved release array')
    github = job['provider'] == 'github'
    project = job['project']
    target = job['tag'] if github else job['version']
    base = f'https://github.com/{project}/releases'
    hits = []
    for row in records:
        if not isinstance(row, dict):
            raise ValueError('malformed release record')
        if github:
            name = row['tag_name']
            if not isinstance(row['html_url'], str) or not row['html_url'].startswith(base + '/'):
                raise ValueError('different GitHub repository')
        else:
            name = row['version_number']
            if row['project_id'] != project:
                raise ValueError('different Modrinth project')
        if not isinstance(name, str) or not name:
            raise ValueError('missing tag or version')
        if name == target:
            hits.append(row)
    if not hits:
        return None
    if len(hits) != 1:
        raise ValueError('ambiguous version; reconcile before publishing')
    row = hits[0]
    if github:
        if row['draft'] is not False or row['prerelease'] is not False or row['html_url'] != f'{base}/tag/{target}':
            raise ValueError('existing draft, prerelease or different tag; do not upload again')
        files, key, url = row['assets'], 'name', row['html_url']
    else:
        if row['status'] != 'listed' or row['version_type'] != 'release':
            raise ValueError('existing non-public or non-release version; do not upload again')
        if row['game_versions'] != [job['minecraft']] or row['loaders'] != ['fabric']:
            raise ValueError('listed targets differ from the single tested target')
        if not re.fullmatch('[a-zA-Z0-9]+', row['id']):
            raise ValueError('invalid Modrinth version ID')
        files, key = row['files'], 'filename'
        url = f"https://modrinth.com/project/{project}/version/{row['id']}"
    options = [item for item in files if item[key] == job['file']]
    if len(options) != 1 or options[0]['size'] != job['size']:
        raise ValueError('missing, duplicate or differently sized release file')
    asset = options[0]
    if github:
        if asset['state'] != 'uploaded' or asset['browser_download_url'] != f"{base}/download/{target}/{job['file']}":
            raise ValueError('unavailable or mismatched GitHub asset')
        if asset.get('digest') is not None and asset['digest'] != 'sha256:' + job['sha256']:
            raise ValueError('different GitHub digest')
    elif asset['hashes']['sha512'] != job['sha512']:
        raise ValueError('different Modrinth digest')
    return url


def review(args):
    job = candidate(args.jar, json.loads(args.tested.read_bytes()), args.notes.read_bytes())
    if args.provider == 'github':
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', args.project, re.ASCII) or any(
                part in ('.', '..') for part in args.project.split('/')):
            raise ValueError('expected owner/repository')
        if not args.tag or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.+-]*', args.tag):
            raise ValueError('provide an exact GitHub tag')
        job['tag'] = args.tag
    elif not re.fullmatch('[a-zA-Z0-9]+', args.project) or args.tag:
        raise ValueError('use a Modrinth project ID without a GitHub tag')
    job.update(provider=args.provider, project=args.project)
    digest = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
    result = dict(candidate=job, preview_sha256=digest, status='preview-only')
    if args.preview_sha256 and args.preview_sha256 != digest:
        raise ValueError('preview changed; review the candidate again')
    if args.snapshot:
        url = match(json.loads(args.snapshot.read_bytes()), job)
        result['status'] = 'not-found-in-snapshot'
        if url:
            result.update(status='already-listed-do-not-upload', url=url)
    if args.download:
        if 'url' not in result or not args.preview_sha256:
            raise ValueError('need a matching listing and original preview digest')
        if args.download.is_symlink() or args.download.samefile(args.jar) or hashes(args.download)[0] != job['sha256']:
            raise ValueError('need separate downloaded bytes matching the tested artifact')
        result['status'] = 'listing-and-download-match'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jar', type=Path)
    parser.add_argument('--tested', type=Path, required=True)
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--provider', choices=('github', 'modrinth'), required=True)
    parser.add_argument('--project', required=True)
    parser.add_argument('--tag')
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--preview-sha256')
    parser.add_argument('--download', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(review(args), indent=2))
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
