"""Offline launcher fixtures: no installed games, launcher accounts or credentials."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


BASE = Path(__file__).resolve().parents[1] / 'skills/beta'
ENV = BASE / 'mc-environment/scripts/environment.py'
PACK = BASE / 'mc-inspect/scripts/inspect_pack.py'
TEXTURES = PACK.with_name('inspect_textures.py')


class Launchers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.game = self.root / 'custom game'
        self.game.mkdir()
        self.launcher = self.root / 'PrismLauncher-portable'
        self.instance = self.launcher / 'instances' / 'PrivateTest'
        self.prism = self.instance / '.minecraft'
        (self.prism / 'mods').mkdir(parents=True)
        (self.instance / 'instance.cfg').touch()
        self.components = self.instance / 'mmc-pack.json'
        self.components.write_text(json.dumps({'components': [
            {'uid': 'net.minecraft', 'version': '1.20.4'},
            {'uid': 'net.fabricmc.fabric-loader', 'version': '0.16.0'}]}))
        self.official = self.root / 'official'
        self.base = self.version('1.20.4')
        self.out = self.root / 'report'

    def version(self, name, **fields):
        path = self.official / 'versions' / name / (name + '.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(id=name, **fields)))
        return path

    def jar(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('assets/minecraft/models/item/mock.json', '{}')
            z.writestr('assets/minecraft/textures/item/mock.png', b'fixture')

    def cli(self, script, *args, fail=False, **env):
        run = subprocess.run([sys.executable, '-I', '-B', script, *args], cwd=self.root,
                             capture_output=True, text=True, env=dict(os.environ, **env))
        self.assertEqual(run.returncode != 0, fail, run.stderr)
        self.assertNotIn('Traceback', run.stderr)
        if fail and script == PACK and args[0] == 'check':
            self.assertEqual(run.returncode, 1)
            self.assertTrue(run.stdout.startswith('STALE:'), run.stderr)
        return run.stderr if fail else run.stdout

    def report(self, game, *args):
        text = self.cli(PACK, game, '--out', self.out, *args)
        self.assertNotIn('PrivateTest', text)
        self.assertNotIn('custom game', text)
        return json.loads((self.out / 'pack-report.json').read_text())

    def test_bounded_and_private(self):
        deep = self.root / 'unrelated' / 'MultiMC' / 'instances' / 'other'
        deep.mkdir(parents=True)
        (deep / 'instance.cfg').touch()
        text = self.cli(ENV, 'find-instances', '--portable-root', self.root, '--root', self.official,
                        '--root', self.root / 'missing')
        self.assertNotIn('PrivateTest', text)
        self.assertNotIn(str(self.root), text)
        rows = json.loads(text)['coverage']
        self.assertEqual(sum(len(r['matches']) for r in rows), 2)
        self.assertTrue(any('missing' in r['status'] for r in rows))
        self.assertIn('PrivateTest', self.cli(ENV, 'find-instances', '--instances-dir', self.instance.parent,
                                             '--show-paths'))
        self.cli(ENV, 'find-instances', fail=True)

    def test_truncated_scope(self):
        parent = self.root / 'many'
        parent.mkdir()
        for i in range(257):
            (parent / str(i)).touch()
        output = self.cli(ENV, 'find-instances', '--portable-root', parent)
        self.assertTrue(json.loads(output)['coverage'][0]['truncated'])

    def test_standard_fixture(self):
        (self.root / '.minecraft').mkdir()
        (self.root / '.minecraft/launcher_profiles.json').write_text('not parsed')
        (self.root / 'Library/Application Support/minecraft/versions').mkdir(parents=True)
        text = self.cli(ENV, 'find-instances', '--standard', HOME=str(self.root), APPDATA=str(self.root),
                        USERPROFILE=str(self.root), XDG_DATA_HOME=str(self.root))
        self.assertIn('possible Java launcher root', text)

    def test_missing_pins(self):
        message = self.cli(ENV, 'doctor', '--project', self.game, fail=True)
        self.assertIn('--java', message)
        self.assertIn('--gradle', message)

    def test_prism_and_plain(self):
        self.jar(self.launcher / 'libraries/com/mojang/minecraft/1.20.4/minecraft-1.20.4-client.jar')
        for path in (self.instance, self.prism):
            report = self.report(path)
            self.assertIn('minecraft:mock', report['items'])
            self.assertEqual(report['pack']['loader'], 'fabric')
        (self.game / 'mods').mkdir()
        self.assertIsNone(self.report(self.game)['pack']['minecraft'])
        (self.instance / 'minecraft').mkdir()
        self.cli(PACK, self.instance, fail=True)
        self.components.write_text('{"components":[{"uid":"net.minecraft","version":"../bad"}]}')
        self.cli(PACK, self.prism, fail=True)

    def test_marked_instance_wins_over_stray_mods(self):
        (self.instance / 'mods').mkdir()
        self.jar(self.launcher / 'libraries/com/mojang/minecraft/1.20.4/minecraft-1.20.4-client.jar')
        report = self.report(self.instance)
        self.assertEqual(report['pack']['loader'], 'fabric')
        self.assertIn('minecraft:mock', report['items'])
        (self.instance / 'minecraft').mkdir()
        self.cli(PACK, self.instance, fail=True)

    def test_unlistable_inputs_never_create_or_validate_reports(self):
        deny = """
import runpy, sys
from pathlib import Path
folder = Path(sys.argv.pop(1))
def deny(event, args):
    if event in ('os.scandir', 'os.listdir') and Path(args[0]) == folder:
        raise PermissionError('listing denied')
sys.addaudithook(deny)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        folders = ['mods', 'global_packs/required', 'datapacks/example/data/mod',
                   'kubejs/startup_scripts/sub', 'local/kubejs/export/sub', 'config/ftbquests/quests/chapters']
        for folder in folders:
            (self.game / folder).mkdir(parents=True)
        self.report(self.game)  # even empty folders must be listable
        other = self.root / 'other'
        for folder in folders:
            for args in [(self.game, '--out', other), ('check', self.out, self.game)]:
                with self.subTest(folder=folder, checking=args[0] == 'check'):
                    run = subprocess.run([sys.executable, '-IB', '-c', deny, self.game / folder, PACK, *args],
                                         cwd=self.root, capture_output=True, text=True)
                    self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                    self.assertNotIn('Traceback', run.stderr)
                    if args[0] == 'check':
                        self.assertTrue(run.stdout.startswith('STALE:'))
                    else:
                        self.assertFalse((other / 'pack-report.json').exists())

    def test_redirected_mods_cannot_look_like_empty_inputs(self):
        self.report(self.prism)
        mods = self.prism / 'mods'
        mods.rmdir()
        self.jar(self.game / 'fixture.jar')
        if sys.platform == 'win32':
            subprocess.run(['cmd', '/d', '/c', 'mklink', '/J', mods, self.game], check=True, capture_output=True)
        else:
            mods.symlink_to(self.game)
        self.cli(PACK, 'check', self.out, self.prism, fail=True)
        self.cli(PACK, self.prism, '--out', self.out, fail=True)

    def test_required_report_containers(self):
        original = self.report(self.prism)
        for key in ('items', 'fluids', 'tags', 'recipes', 'mods', 'disabled_jars', 'notes', 'quests', 'export'):
            with self.subTest(key=key):
                report = original.copy()
                del report[key]
                (self.out / 'pack-report.json').write_text(json.dumps(report))
                self.cli(PACK, 'check', self.out, self.prism, fail=True)
        for tags in ({'fluid': {}}, {'item': {}, 'fluid': []}):
            with self.subTest(tags=tags):
                (self.out / 'pack-report.json').write_text(json.dumps(dict(original, tags=tags)))
                self.cli(PACK, 'check', self.out, self.prism, fail=True)

    def test_selected_version_custom_game_and_freshness(self):
        self.jar(self.base.with_suffix('.jar'))
        parent = self.version('intermediate', inheritsFrom='1.20.4')
        selected = self.version('modded', inheritsFrom=parent.stem,
                                libraries=[{'name': 'net.fabricmc:fabric-loader:0.16.0'}])
        flags = ['--official-version', selected]
        report = self.report(self.game, *flags)
        self.assertEqual(report['pack']['minecraft'], '1.20.4')
        self.assertEqual(report['pack']['loader_version'], '0.16.0')
        self.assertIn('minecraft:mock', report['items'])
        self.assertIn('minecraft', self.cli(TEXTURES, 'list', self.game, *flags))
        self.assertIn('FRESH', self.cli(PACK, 'check', self.out, self.game, *flags))
        self.cli(PACK, 'check', self.out, self.game, '--official-version', self.base, fail=True)
        vanilla = self.report(self.official, '--official-version', self.base)
        self.assertIsNone(vanilla['pack']['loader'])
        self.assertIn('minecraft:mock', vanilla['items'])

    def test_no_guessing(self):
        (self.official / 'mods').mkdir()
        (self.official / 'launcher_profiles.json').write_text('not parsed')
        self.assertIsNone(self.report(self.official)['pack']['minecraft'])
        for parent in ('missing', 'modded', '../escape', 'latest-release'):
            file = self.version('modded', inheritsFrom=parent)
            self.cli(PACK, self.game, '--official-version', file, fail=True)
        file = self.version('modded', inheritsFrom='1.20.4', libraries=[
            {'name': 'net.fabricmc:fabric-loader:1'}, {'name': 'net.neoforged:neoforge:2'}])
        self.cli(PACK, self.game, '--official-version', file, fail=True)
        self.cli(PACK, self.game, '--official-version', self.base, '--official-version', file, fail=True)
        self.cli(PACK, self.game, '--official-version', self.official / 'launcher_profiles.json', fail=True)

    def test_rejects_competing_launcher_evidence_in_a_direct_game_folder(self):
        for script, prefix in [(PACK, ()), (TEXTURES, ('list',))]:
            with self.subTest(script=script):
                self.cli(script, *prefix, self.prism, '--official-version', self.base, fail=True)

    def test_mod_assets_cannot_stand_in_for_the_vanilla_baseline(self):
        self.jar(self.game / 'mods/replacements.jar')
        message = self.cli(TEXTURES, self.game, '--mod', 'minecraft', '--jars-only', fail=True)
        self.assertIn('vanilla baseline unavailable', message)
        self.assertIn('minecraft', self.cli(TEXTURES, 'list', self.game))
        self.assertNotIn('minecraft', self.cli(TEXTURES, 'list', self.game, '--jars-only'))

    def test_unreadable_vanilla_baseline_does_not_report_success(self):
        jar = self.base.with_suffix('.jar')
        jar.write_bytes(b'not a jar')
        for fixture in ('invalid archive', 'no readable textures'):
            with self.subTest(fixture=fixture):
                if fixture == 'no readable textures':
                    self.jar(jar)
                message = self.cli(TEXTURES, self.game, '--official-version', self.base,
                                   '--mod', 'minecraft', '--jars-only', '--out', self.out, fail=True)
                self.assertIn('vanilla baseline unavailable', message)
                self.assertFalse(self.out.exists())

    def test_installing_or_removing_the_vanilla_jar_invalidates_a_report(self):
        flags = ['--official-version', self.base]
        jar = self.base.with_suffix('.jar')
        self.report(self.game, *flags)
        self.jar(jar)
        self.cli(PACK, 'check', self.out, self.game, *flags, fail=True)
        self.assertIn('minecraft:mock', self.report(self.game, *flags)['items'])
        jar.unlink()
        self.cli(PACK, 'check', self.out, self.game, *flags, fail=True)

    def test_same_size_replacement_and_pack_edits_require_new_inspection(self):
        jar = self.game / 'mods/input.jar'
        self.jar(jar)
        self.report(self.game)
        old = jar.stat()
        with zipfile.ZipFile(jar, 'w') as z:
            z.writestr('assets/minecraft/models/item/new1.json', '{}')
            z.writestr('assets/minecraft/textures/item/new1.png', b'fixture')
        self.assertEqual(jar.stat().st_size, old.st_size)
        os.utime(jar, ns=(old.st_atime_ns, old.st_mtime_ns))
        self.cli(PACK, 'check', self.out, self.game, fail=True)
        for relative, text in [('kubejs/startup_scripts/items.js', 'StartupEvents.registry("item", e => e.create("mock"))'),
                               ('local/kubejs/export/registries/items.json', '["mock:runtime"]'),
                               ('config/ftbquests/quests/chapters/start.snbt', '{quests: []}'),
                               ('datapacks/example/data/mock/recipe/test.json', '{}')]:
            with self.subTest(source=relative):
                self.report(self.game)
                path = self.game / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
                self.cli(PACK, 'check', self.out, self.game, fail=True)
        self.report(self.game)
        (self.game / 'options.txt').write_text('unrelated')
        self.assertIn('FRESH', self.cli(PACK, 'check', self.out, self.game))

    def test_old_report_without_content_hash_requires_new_inspection(self):
        (self.game / 'mods').mkdir()
        report = self.report(self.game)
        report['report_version'] = 1
        report['pack'].pop('inputs_sha256', None)
        (self.out / 'pack-report.json').write_text(json.dumps(report))
        self.cli(PACK, 'check', self.out, self.game, fail=True)

    def test_incomplete_reports_are_stale_without_a_traceback(self):
        (self.game / 'mods').mkdir()
        original = self.report(self.game)
        for text in ['{', '[]', json.dumps(dict(original, pack=None)),
                     json.dumps(dict(original, pack={k: v for k, v in original['pack'].items() if k != 'created'}))]:
            with self.subTest(length=len(text)):
                (self.out / 'pack-report.json').write_text(text)
                self.cli(PACK, 'check', self.out, self.game, fail=True)

    def test_missing_vanilla_jar(self):
        selected = self.version('modded', inheritsFrom='1.20.4', libraries=[{'name': 'net.neoforged:neoforge:20.4'}])
        self.jar(selected.with_suffix('.jar'))
        report = self.report(self.game, '--official-version', selected)
        self.assertEqual(report['pack']['loader'], 'neoforge')
        self.assertTrue(any('vanilla client jar not found' in note for note in report['notes']))
        self.assertNotIn('minecraft:mock', report['items'])
        self.cli(TEXTURES, self.game, '--mod', 'minecraft', '--jars-only', '--official-version', selected, fail=True)
