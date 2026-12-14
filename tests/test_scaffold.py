"""Offline checks for empty-folder intake, generation and first-jar handoff."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/beta/mc-scaffold/scripts'
sys.path.insert(0, str(SCRIPTS))
import scaffold


class Scaffold(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / 'new mod'
        self.jar = self.root / 'fixture.jar'
        self.pins = scaffold.properties(scaffold.TEMPLATES)
        self.brief = dict(minecraft=self.pins['minecraft_version'], id='gravel_press', package='dev.example.gravel',
                          goal='砂砾 → 燧石', check='two slots give flint', control='one slot gives nothing')

    def cli(self, *args, error=None, script='scaffold.py'):
        result = subprocess.run([sys.executable, SCRIPTS / script, *args], cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stdout + result.stderr)
        if error:
            self.assertIn(error.encode(), result.stderr)
        return result.stdout

    def generate(self, error=None, **changes):
        args = [item for k, v in dict(self.brief, **changes).items() for item in ('--' + k, v)]
        return self.cli('create', self.out, *args, error=error)

    def test_probe_inspects_files_without_running_tools(self):
        home = self.root / 'toolchain'
        (home / 'bin').mkdir(parents=True)
        (home / 'lib').mkdir()
        for name in ('java.exe', 'javac.exe', 'gradle.bat') if os.name == 'nt' else ('java', 'javac', 'gradle'):
            (home / 'bin' / name).touch()
        args = ['doctor', '--jdk', home, '--gradle-home', home]
        self.cli(*args, error='incomplete')
        (home / 'release').write_text('JAVA_VERSION="' + self.pins['java_version'] + '.0.1"\n')
        self.cli(*args, error='incomplete')
        (home / 'lib' / ('gradle-launcher-' + self.pins['gradle_version'] + '.jar')).touch()
        self.assertIn(b'PASS: files present only', self.cli(*args))
        (home / 'release').write_text('JAVA_VERSION="8"')
        self.cli(*args, error='incomplete')

    def test_generation_is_standalone_and_keeps_prose_out_of_build_files(self):
        self.out.mkdir()
        goal = self.brief['goal'] + ' ${example} @version@'
        self.generate(goal=goal)
        self.assertEqual(json.loads((self.out / 'feature.json').read_bytes())['goal'], goal)
        main = self.out / 'src/main'
        java = (main / 'java/dev/example/gravel/Starter.java').read_text()
        self.assertIn('package dev.example.gravel;', java)
        self.assertIn('"gravel_press"', java)
        meta = json.loads((main / 'resources/fabric.mod.json').read_bytes())
        self.assertEqual(meta['entrypoints']['main'], ['dev.example.gravel.Starter'])
        self.assertEqual(meta['id'], self.brief['id'])
        for name in ['build.gradle', 'settings.gradle', 'gradle.properties']:
            data = (self.out / name).read_text()
            self.assertNotIn('@ID@', data)
            self.assertNotIn('@PACKAGE@', data)
            self.assertNotIn('${example}', data)
        self.generate(error='empty directory')
        self.assertEqual(json.loads((self.out / 'feature.json').read_bytes())['goal'], goal)

    def test_rejects_invalid_input_before_creating_files(self):
        for package in ['../../escape', 'class.example', 'dev.con', 'java.invalid', "x.y'", 'dev..example']:
            self.generate(error='package', package=package)
        for mod in ['a', 'Upper', 'aux', 'minecraft', 'a/b', "x';"]:
            self.generate(error='mod id', id=mod)
        self.generate(error='only targets', minecraft='unknown')
        self.generate(error='distinct', control=self.brief['check'])
        self.assertFalse(self.out.exists())

    def test_redirected_destination(self):
        real = self.root / 'real'
        real.mkdir()
        try:
            self.out.symlink_to(real, target_is_directory=True)
        except OSError:
            self.skipTest('symlinks unavailable')
        self.generate(error='redirects')
        self.assertFalse(list(real.iterdir()))

    def fixture(self, include_class=True, version=None):
        resources = self.out / 'src/main/resources'
        meta = json.loads((resources / 'fabric.mod.json').read_bytes())
        meta['version'] = version or self.pins['mod_version']
        meta['depends'] = dict(minecraft=self.pins['minecraft_version'], java='>=' + self.pins['java_version'],
                               fabricloader='>=' + self.pins['loader_version'])
        self.resource = resources / 'data/gravel_press/recipe/flint.json'
        self.resource.parent.mkdir(parents=True, exist_ok=True)
        self.resource.write_bytes(b'{}')
        with ZipFile(self.jar, 'w') as jar:
            jar.writestr('fabric.mod.json', json.dumps(meta))
            jar.write(self.resource, self.resource.relative_to(resources))
            if include_class:
                jar.writestr('dev/example/gravel/Starter.class', bytes.fromhex('cafebabe000000410002'))

    def verify(self, *args, error=None):
        return self.cli(self.out, self.jar, *args, error=error, script='check_starter.py')

    def test_artifact_identity_and_resource_drift(self):
        self.generate()
        self.fixture()
        sha = hashlib.sha256(self.jar.read_bytes()).hexdigest()
        verdict = json.loads(self.verify('--sha256', sha))
        self.assertEqual(verdict['sha256'], sha)
        self.assertEqual(verdict['id'], self.brief['id'])
        self.verify('--sha256', '0' * 64, error='differs from the tested')
        self.resource.write_bytes(b'[]')
        self.verify(error='stale resource')

    def test_stale_packaged_file_and_incompatible_bytecode(self):
        self.generate()
        self.fixture()
        with ZipFile(self.jar, 'a') as jar:
            jar.writestr('data/gravel_press/recipe/removed.json', '{}')
        self.verify(error='unexpected packaged resource')
        self.fixture(include_class=False)
        with ZipFile(self.jar, 'a') as jar:
            jar.writestr('dev/example/gravel/Starter.class', bytes.fromhex('cafebabe000000ff0002'))
        self.verify(error='newer Java runtime')

    def test_wrapper_pins_are_independent_and_mandatory(self):
        self.generate()
        folder = self.out / 'gradle/wrapper'
        folder.mkdir(parents=True)
        jar = folder / 'gradle-wrapper.jar'
        jar.write_bytes(b'fixture')
        sha = hashlib.sha256(jar.read_bytes()).hexdigest()
        args = [self.out, '--wrapper-sha256', sha, '--distribution-sha256', 'a' * 64]
        prop = folder / 'gradle-wrapper.properties'
        url = 'distributionUrl=https\\://services.gradle.org/distributions/gradle-' + self.pins['gradle_version'] + '-bin.zip\n'
        config = url + 'distributionSha256Sum=' + 'a' * 64 + '\n'
        prop.write_text(config)
        self.assertTrue(json.loads(self.cli(*args, script='check_starter.py'))['wrapper_pin_match'])
        prop.write_text(url)
        self.cli(*args, script='check_starter.py', error='distributionSha256Sum')
        prop.write_text(config + url)
        self.cli(*args, script='check_starter.py', error='unique')
        prop.write_text(config.replace('services.gradle.org', 'example.invalid'))
        self.cli(*args, script='check_starter.py', error='URL')
        prop.write_text(config)
        jar.write_bytes(b'unexpected')
        self.cli(*args, script='check_starter.py', error='mismatch')

    def test_compile_probe_rejects_wrong_loader_before_compile(self):
        self.generate()
        with ZipFile(self.jar, 'x') as z:
            z.writestr('fabric.mod.json', json.dumps(dict(id='fabricloader', version='wrong')))
        self.cli(self.out, '--loader', self.jar, error='pinned Fabric Loader', script='starter_smoke.py')

    def test_wrong_version_and_missing_class(self):
        self.generate()
        self.fixture(version='0.0.0')
        self.verify(error='metadata differs')
        self.fixture(include_class=False)
        self.verify(error='Starter.class')
