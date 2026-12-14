"""Add-on intake and self-test handoffs using disposable, offline artifacts."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

SKILLS = Path(__file__).resolve().parents[1] / 'skills'
INSPECT = SKILLS / 'beta/mc-inspect/scripts/inspect_api.py'
COMPARE = SKILLS / 'beta/mc-scaffold/scripts/check_addon.py'
DOCTOR = SKILLS / 'beta/mc-environment/scripts/environment.py'
SELFTEST = SKILLS / 'dev/mc-dev-client-test/scripts/selftest.py'
COMPAT = SKILLS / 'dev/mc-mod-compat/scripts/compat_check.py'


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def cli(self, script, *args, error=None):
        run = subprocess.run([sys.executable, '-I', script, *args], cwd=self.root, capture_output=True)
        self.assertEqual(run.returncode, 2 if error else 0, run.stderr + run.stdout)
        if error:
            self.assertNotIn(b'Traceback', run.stderr)
            self.assertIn(error.encode(), run.stderr)
        elif script == COMPAT:
            return run.stdout.decode()
        elif run.stdout:
            return json.loads(run.stdout)

    def fml(self, name, deps, loader='neoforge', classes=None):
        text = f'[[mods]]\nmodId="{name}"\nversion="${{file.jarVersion}}"\n'
        for mod, kind, spec in deps:
            text += f'[[dependencies."{name}"]]\nmodId="{mod}"\nversionRange="{spec}"\n'
            text += f'type="{kind}"\n' if loader == 'neoforge' else 'mandatory=true\n'
        with ZipFile(self.root / (name + '.jar'), 'w') as z:
            z.writestr('META-INF/MANIFEST.MF', 'Implementation-Version: 3.2.1\r\n')
            z.writestr('META-INF/' + ('neoforge.' if loader == 'neoforge' else '') + 'mods.toml', text)
            for path, data in (classes or {}).items():
                z.writestr(path, data)

    def test_required_host_target_and_built_metadata(self):
        common = [('minecraft', 'required', '[1.21.1]'), ('neoforge', 'required', '[21.1.100,)')]
        self.fml('engine', common, classes={'example/StressApi.class': b'fixture'})
        self.cli(INSPECT, 'engine.jar', '--mod', 'engine', '--search', 'stress', '--out', 'engine.json')
        facts = json.loads((self.root / 'engine.json').read_bytes())
        self.assertEqual(facts['classes'], ['example.StressApi'])
        self.assertEqual(facts['version'], '3.2.1')
        self.assertNotIn(str(self.root), json.dumps(facts))
        self.cli(INSPECT, 'engine.jar', '--out', 'engine.json', error='exist')
        self.cli(INSPECT, 'engine.jar', '--mod', 'other', error='wrong host')
        base = ['--host-report', 'engine.json', '--host-jar', 'engine.jar', '--host-id', 'engine',
                '--loader', 'neoforge', '--minecraft', '1.21.1', '--loader-version']
        self.cli(COMPARE, *base, '21.1.99', error='incompatible neoforge')
        args = base + ['21.1.100']
        self.assertEqual(self.cli(COMPARE, *args)['status'], 'host-target-match')
        self.cli(COMPARE, *args, '--require-class', 'example.StressApi', error='declaration')
        for i, wrong, issue in [(7, 'fabric', 'loader'), (9, '26.1.2', 'minecraft')]:
            changed = args.copy()
            changed[i] = wrong
            self.cli(COMPARE, *changed, error=issue)
        extra = ['--addon-id', 'addon', '--addon-jar', 'addon.jar', '--addon-report', 'addon.json']
        for kind, spec, error in [('optional', '[3,4)', 'required'), ('required', '[1,3.2.1)', 'incompatible'),
                                  ('required', '[1,2),[3,4)', 'manual'), ('required', '[3, 4)', None)]:
            self.fml('addon', common + [('engine', kind, spec)])
            data = self.cli(INSPECT, 'addon.jar')
            (self.root / 'addon.json').write_text(json.dumps(data))
            result = self.cli(COMPARE, *args, *extra, error=error)
        self.assertEqual(result['status'], 'addon-metadata-match')
        self.assertFalse(result['gameplay_verified'])
        (self.root / 'engine.jar').write_bytes(b'changed')
        self.cli(COMPARE, *args, error='changed')

    def test_shared_dependencies_do_not_conceal_missing_host(self):
        common = [('minecraft', 'required', '[1.20.1]'), ('forge', 'required', '[47,)')]
        self.fml('engine', common, loader='forge', classes={'pkg/engine/Api.class': b''})
        name = b'pkg/engine/Api'
        reference = struct.pack('>IHHHBH', 0xcafebabe, 0, 61, 3, 1, len(name)) + name + b'\x07\x00\x01'
        for required in [False, True]:
            deps = common + ([('engine', 'required', '[3,4)')] if required else [])
            self.fml('addon', deps, loader='forge', classes={'pkg/addon/Main.class': reference})
            report = self.cli(COMPAT, 'addon.jar', '--mods', '.')
            self.assertEqual('uses engine' in report, not required, report)
        host = self.cli(INSPECT, 'engine.jar')
        self.assertEqual(host['loader'], 'forge')
        self.assertEqual(host['dependencies']['forge']['kind'], 'required')

    def test_fabric_host_and_ambiguous_jar(self):
        with ZipFile(self.root / 'mod.jar', 'w') as z:
            z.writestr('fabric.mod.json', json.dumps(dict(id='engine', version='2.0+build.1',
                       depends=dict(minecraft='1.20.1', fabricloader='>=0.16.0'))))
        self.cli(INSPECT, 'mod.jar', '--out', 'mod.json')
        args = ['--host-report', 'mod.json', '--host-jar', 'mod.jar', '--host-id', 'engine',
                '--loader', 'fabric', '--loader-version', '0.17.2', '--minecraft']
        self.assertEqual(self.cli(COMPARE, *args, '1.20.1')['status'], 'host-target-match')
        self.cli(COMPARE, *args, '1.21.1', error='minecraft')
        with ZipFile(self.root / 'mod.jar', 'a') as z:
            z.writestr('META-INF/mods.toml', '')
        self.cli(INSPECT, 'mod.jar', error='one supported')

    def test_read_real_java_signatures_without_class_initialization(self):
        exe = '.exe' if os.name == 'nt' else ''
        homes = [Path(os.environ['JAVA_HOME'])] if os.getenv('JAVA_HOME') else []
        if shutil.which('javap'):
            homes.append(Path(shutil.which('javap')).resolve().parents[1])
        if os.name == 'nt' and os.getenv('ProgramFiles'):
            homes.extend((Path(os.environ['ProgramFiles']) / 'Java').glob('jdk-*'))
        jdk = next((p for p in homes if all((p / 'bin' / (tool + exe)).is_file() for tool in ('javac', 'javap'))), None)
        if not jdk:
            self.skipTest('need a local JDK with javap')
        (self.root / 'Api.java').write_text('package example; public class Api { static { if (true) throw new Error(); } '
                                            'protected int capacity() { return 1; } private int hidden; }')
        subprocess.run([jdk / 'bin' / ('javac' + exe), '-proc:none', '-d', '.', 'Api.java'], cwd=self.root, check=True)
        self.fml('engine', [], classes={'example/Api.class': (self.root / 'example/Api.class').read_bytes()})
        result = self.cli(INSPECT, 'engine.jar', '--class', 'example.Api', '--jdk', jdk)
        declarations = result['signatures']['example.Api']
        self.assertIn('protected int capacity();', declarations)
        self.assertNotIn('hidden', str(declarations))
        self.cli(INSPECT, 'engine.jar', '--class', '../Api', '--jdk', jdk, error='qualified')

    def test_project_pins_and_launcher_report(self):
        for name in ('java', 'javac', 'javap', 'gradle'):
            suffix = ('.bat' if name == 'gradle' else '.exe') if os.name == 'nt' else ''
            (self.root / 'bin').mkdir(exist_ok=True)
            (self.root / 'bin' / (name + suffix)).touch()
        (self.root / 'lib').mkdir()
        (self.root / 'lib/gradle-launcher-8.14.3.jar').touch()
        (self.root / 'release').write_text('JAVA_VERSION="21.0.4"')
        (self.root / 'gradle.properties').write_text('java_version=21\n')
        props = self.root / 'gradle/wrapper/gradle-wrapper.properties'
        props.parent.mkdir(parents=True)
        props.write_text('distributionUrl=https\\://services.gradle.org/distributions/gradle-8.14.3-bin.zip')
        args = ['doctor', '--project', '.', '--require-javap', '--jdk', '.', '--gradle-home', '.']
        self.assertTrue(self.cli(DOCTOR, *args)['javap_found'])
        self.cli(DOCTOR, *args, '--java', '17', error='pins')
        self.cli(DOCTOR, *args, '--gradle', '8.7', error='wrapper')
        (self.root / 'version.txt').write_text('Gradle 8.14.3\nLauncher JVM: 17.0.4\n')
        args += ['--version-report', 'version.txt']
        self.cli(DOCTOR, *args, error='launcher JVM')
        result = self.cli(DOCTOR, *args, '--launcher-java', '17')
        self.assertTrue(result['version_report_match'])
        self.assertFalse(result['launcher_verified'])
        props.write_text('distributionUrl=https://example.invalid/gradle-8.14.3-bin.zip')
        self.cli(DOCTOR, *args, error='wrapper')

    def test_fresh_side_specific_artifact_bound_selftest(self):
        for name in ['addon.jar', 'host.jar']:
            (self.root / name).write_bytes(name.encode())
        jars = ['--jar', 'addon.jar', '--host', 'host.jar']
        start = ['begin', 'plan.json', '--side', 'client', '--checks', 'active', 'inactive', *jars]
        run = self.cli(SELFTEST, *start)['run']
        self.cli(SELFTEST, *start, error='exist')
        prefix = f'MC_TEST {run} client '
        lines = [prefix + case + ' PASS' for case in ['inactive', 'active', '2/2']]
        good = '\n'.join(lines)
        results = self.root / 'result.txt'
        verify = ['verify', 'plan.json', *jars, '--results', 'result.txt', '--exit-code']
        for bad in [good.replace(run, 'old'), good.replace('client', 'server'), good.replace('inactive', 'active'),
                    good.replace('PASS', 'FAIL', 1), lines[-1], good + '\n' + lines[0], good.replace('2/2', '1/1')]:
            results.write_text(bad)
            self.cli(SELFTEST, *verify, '0', error='wrong run')
        results.write_text(good)
        self.cli(SELFTEST, *verify, '1', error='runner')
        result = self.cli(SELFTEST, *verify, '0')
        self.assertEqual(result['status'], 'selftest-match')
        self.assertEqual(result['jar_sha256'], hashlib.sha256(b'addon.jar').hexdigest())
        (self.root / 'host.jar').write_bytes(b'new')
        self.cli(SELFTEST, *verify, '0', error='changed')
