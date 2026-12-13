"""Compile a Loader-only starter in a temporary folder and check its packaged resources. Not a release build."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_starter import check, expanded_metadata
from scaffold import TEMPLATES, properties


def smoke(project, loader):
    project = project.resolve(strict=True)
    main = project / 'src/main'
    for file in main.rglob('*'):
        if file.is_symlink() or file.resolve() != file:
            raise ValueError('redirected starter content')
    pins, metadata = expanded_metadata(project)
    target = properties(TEMPLATES)
    if any(pins[key] != target[key] for key in ('minecraft_version', 'java_version', 'loader_version')):
        raise ValueError('use the project build for other targets')
    with ZipFile(loader) as jar:
        info = json.loads(jar.read('fabric.mod.json'))
        if info['id'] != 'fabricloader' or info['version'] != pins['loader_version']:
            raise ValueError('expected the pinned Fabric Loader jar')
        jar.getinfo('net/fabricmc/api/ModInitializer.class')
    sources = sorted((main / 'java').rglob('*.java'))
    compiler = shutil.which('javac')
    if not compiler or not sources:
        raise ValueError('need javac on PATH and Java sources in src/main/java')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        classes = folder / 'classes'
        classes.mkdir()
        subprocess.run([compiler, '-proc:none', '--release', pins['java_version'], '-encoding', 'UTF-8',
                        '-classpath', str(loader.resolve()), '-d', str(classes), *map(str, sources)],
                       cwd=folder, timeout=90, check=True)
        artifact = folder / 'smoke.jar'
        resources = main / 'resources'
        with ZipFile(artifact, 'x') as jar:
            jar.writestr('fabric.mod.json', json.dumps(metadata))
            for base in (classes, resources):
                for path in sorted(base.rglob('*')):
                    if path.is_file() and path != resources / 'fabric.mod.json':
                        if path.suffix == '.json':
                            json.loads(path.read_bytes())
                        jar.write(path, path.relative_to(base).as_posix())
        result = check(project, artifact)
        return dict(id=result['id'], minecraft=result['minecraft'], sources=len(sources),
                    scope='temporary compile and package only', gradle_verified=False, gameplay_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--loader', type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(smoke(args.project, args.loader)))
    except (OSError, KeyError, ValueError, TypeError, BadZipFile, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
