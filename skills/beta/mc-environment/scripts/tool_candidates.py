"""Locate candidate toolchain files without executing them."""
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


def locate(java, version, jdk=None, gradle_home=None, require_javap=False):
    jdks = [jdk] if jdk else java_homes()
    gradles = [gradle_home] if gradle_home else gradle_homes(version)
    javap = 'bin/javap.exe' if os.name == 'nt' else 'bin/javap'
    jdk = next((home for home in jdks if matches_jdk(home, java)
                and (not require_javap or (home / javap).is_file())), None)
    gradle = next((home for home in gradles if matches_gradle(home, version)), None)
    return jdk, gradle, bool(jdk and (jdk / javap).is_file())
