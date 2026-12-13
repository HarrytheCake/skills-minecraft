"""Inspect local prerequisites or create a new Fabric project. No installs or build execution."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

TEMPLATES = Path(__file__).resolve().parent.parent / 'templates'
JAVA_KEYWORDS = set('''abstract assert boolean break byte case catch char class const continue
    default do double else enum extends final finally float for goto if implements import instanceof
    int interface long native new package private protected public return short static strictfp
    super switch synchronized this throw throws transient try void volatile while true false null'''.split())
DEVICES = re.compile(r'con|prn|aux|nul|com[1-9]|lpt[1-9]')


def properties(folder):
    lines = (folder / 'gradle.properties').read_text(encoding='utf-8').splitlines()
    return dict(line.strip().split('=', 1) for line in lines if line.strip() and not line.startswith('#'))


def installed_home(env, executable):
    if os.environ.get(env):
        return Path(os.environ[env])
    path = shutil.which(executable)
    return Path(path).resolve().parent.parent if path else None


def doctor(jdk, gradle, cache):
    pins = properties(TEMPLATES)
    java, version = pins['java_version'], pins['gradle_version']
    print(f"Fabric {pins['minecraft_version']} / Loader {pins['loader_version']} / Loom {pins['loom_version']}")
    release = jdk / 'release' if jdk else None
    exe = '.exe' if os.name == 'nt' else ''
    jdk_ok = (release and release.is_file() and
              all((jdk / 'bin' / (tool + exe)).is_file() for tool in ('java', 'javac')) and
              re.search(r'^JAVA_VERSION="' + re.escape(java) + r'(?:\.|\+|")',
                        release.read_text(encoding='utf-8'), re.MULTILINE))
    print(f'JDK {java}: ' + ('found' if jdk_ok else 'not confirmed; pass --jdk <JDK home>'))
    launcher = 'gradle.bat' if os.name == 'nt' else 'gradle'
    gradle_ok = (gradle and (gradle / 'bin' / launcher).is_file() and
                 (gradle / 'lib' / f'gradle-launcher-{version}.jar').is_file())
    print(f'Gradle {version}: ' + ('found' if gradle_ok else 'not confirmed; pass --gradle-home <distribution>'))
    if not gradle_ok and any(cache.glob(f'wrapper/dists/gradle-{version}-*/*/gradle-{version}/bin/{launcher}')):
        print('Matching wrapper cache candidate under GRADLE_USER_HOME/wrapper/dists; verify its origin first.')
    if not (jdk_ok and gradle_ok):
        raise ValueError('incomplete toolchain; no settings changed')
    print('PASS: files present only; confirm the launcher JVM with gradle --version')


def create(out, minecraft, mod_id, package, goal, check, control):
    pins = properties(TEMPLATES)
    if minecraft != pins['minecraft_version']:
        raise ValueError(f"this starter only targets Fabric {pins['minecraft_version']}")
    if (not re.fullmatch(r'[a-z][a-z0-9_]{1,63}', mod_id) or DEVICES.fullmatch(mod_id)
            or mod_id in {'fabric', 'fabricloader', 'minecraft', 'java'}):
        raise ValueError('choose a unique lowercase mod id (2–64 letters, digits or underscores; start with a letter)')
    parts = package.split('.')
    if len(parts) < 2 or parts[0] == 'java' or any(
            not re.fullmatch(r'[a-z][a-z0-9_]*', part) or part in JAVA_KEYWORDS or DEVICES.fullmatch(part)
            for part in parts):
        raise ValueError('expected a lowercase dotted Java package without reserved words or device names')
    brief = dict(goal=goal.strip(), positive=check.strip(), negative=control.strip())
    if not all(brief.values()) or brief['positive'] == brief['negative']:
        raise ValueError('provide a goal and distinct positive and negative gameplay checks')
    if out.is_symlink() or out.absolute() != out.resolve() or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        raise ValueError('choose a new or empty directory without redirects')

    files = {
        Path('feature.json'): json.dumps(brief, ensure_ascii=False, indent=2) + '\n',
        Path('.gitignore'): '.gradle/\nbuild/\nrun/\n.idea/\n*.iml\n.env\n',
    }
    for path in (Path('gradle.properties'), Path('settings.gradle'), Path('build.gradle'),
                 Path('src/main/resources/fabric.mod.json'), Path('src/main/java', *parts, 'Starter.java')):
        template = (TEMPLATES / path.name).read_text(encoding='utf-8')
        files[path] = (template.replace('@ID@', mod_id).replace('@PACKAGE@', package)
                       .replace('@NAME@', mod_id.replace('_', ' ').title()))
    out.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x', encoding='utf-8', newline='\n') as f:
            f.write(text)
    print(f'Created {mod_id} for Fabric {minecraft}; feature, wrapper, build and gameplay checks pending.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    probe = commands.add_parser('doctor')
    probe.add_argument('--jdk', type=Path)
    probe.add_argument('--gradle-home', type=Path)
    new = commands.add_parser('create')
    new.add_argument('out', type=Path)
    for key in ('minecraft', 'id', 'package', 'goal', 'check', 'control'):
        new.add_argument('--' + key, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'doctor':
            doctor(args.jdk or installed_home('JAVA_HOME', 'javac'),
                   args.gradle_home or installed_home('GRADLE_HOME', 'gradle'),
                   Path(os.environ.get('GRADLE_USER_HOME', Path.home() / '.gradle')))
        else:
            create(args.out, args.minecraft, args.id, args.package, args.goal, args.check, args.control)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
