"""Export Lite or Full to an empty directory, with one folder per skill under skills/."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = {'mc-modding': './', 'mc-creator': './creator'}
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def plugin_skills(base, manifest):
    folders = {}
    paths = manifest.get('skills')
    if not isinstance(paths, list) or not paths:
        raise ValueError('expected a nonempty skills list')
    for value in paths:
        if not isinstance(value, str):
            raise ValueError('expected a skill path string')
        parts = PurePosixPath(value).parts
        if (len(parts) != 3 or parts[0] != 'skills' or not all(NAME.fullmatch(p) for p in parts)
                or value != './' + '/'.join(parts)):
            raise ValueError(f'invalid skill path: {value}')
        folder = base.joinpath(*parts)
        if folder.resolve() != folder or not (folder / 'SKILL.md').is_file():
            raise ValueError(f'missing or redirected skill: {value}')
        if folder.name in folders:
            raise ValueError(f'duplicate skill: {folder.name}')
        folders[folder.name] = folder
    return folders


def profile_skills(root, profile):
    names = {'lite': ('mc-modding',), 'full': tuple(PLUGINS)}[profile]
    skills = {}
    for name in names:
        base = root / PLUGINS[name]
        path = base / '.claude-plugin/plugin.json'
        manifest = json.loads(path.read_text(encoding='utf-8'))
        if manifest['name'] != name:
            raise ValueError(f'expected {name} in {path}')
        folders = plugin_skills(base, manifest)
        for skill, folder in folders.items():
            if skill in skills:
                raise ValueError(f'duplicate skill: {skill}')
            skills[skill] = folder
    return skills


def portable_files(folder):
    files = []
    for path in folder.rglob('*'):
        relative = path.relative_to(folder)
        if '__pycache__' in relative.parts or path.suffix in ('.pyc', '.pyo'):
            continue
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f'redirected skill content: {path}')
        if path.is_file():
            if path.name in ('.mcp.json', '.env') or (path.name == 'SKILL.md' and path.parent != folder):
                raise ValueError(f'unexpected file inside skill: {path}')
            files.append(relative)
    return files


def export(root, profile, out):
    skills = profile_skills(root, profile)
    out = out.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError('output must be a new or empty directory')
    files = {root / name: Path(name) for name in ('LICENSE', 'NOTICE')}
    for name, folder in skills.items():
        if out.is_relative_to(folder):
            raise ValueError('output cannot be inside a skill')
        for relative in portable_files(folder):
            files[folder / relative] = Path('skills') / name / relative
    out.mkdir(parents=True, exist_ok=True)
    for src, relative in files.items():
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with src.open('rb') as source, target.open('xb') as dest:
            shutil.copyfileobj(source, dest)
    return len(skills)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=['lite', 'full'])
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        count = export(ROOT, args.profile, args.out)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(f'{args.profile}: {count} skills in {args.out / "skills"}')


if __name__ == '__main__':
    main()
