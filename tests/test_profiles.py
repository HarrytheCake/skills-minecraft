"""Check profile boundaries in a two-skill marketplace and the real distribution."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import export_profile as profiles


class Profiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / 'out'
        (self.root / 'scripts').mkdir()
        for script in ('check_skills.py', 'export_profile.py'):
            shutil.copy(ROOT / 'scripts' / script, self.root / 'scripts')
        entries, links = [], []
        for name, source in profiles.PLUGINS.items():
            base = self.root / source
            folder = base / 'skills/beta' / name
            folder.mkdir(parents=True)
            skill = folder / 'SKILL.md'
            skill.write_text(f'---\nname: {name}\ndescription: Test\n---\n')
            links.append(f'[{name}]({skill.relative_to(self.root).as_posix()})')
            entries.append(dict(name=name, source=source, version='1'))
            for dest in ('.claude-plugin', '.antigravity-plugin'):
                (base / dest).mkdir()
                (base / dest / 'plugin.json').write_text(json.dumps(dict(
                    name=name, skills=[f'./skills/beta/{name}'], version='1')))
        self.market = self.root / '.claude-plugin/marketplace.json'
        self.market.write_text(json.dumps({'plugins': entries}))
        self.plugin = self.root / '.claude-plugin/plugin.json'
        (self.root / 'README.md').write_text('\n'.join(links))

    def check(self, error=None):
        result = subprocess.run([sys.executable, '-B', 'scripts/check_skills.py'], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, int(bool(error)), result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stdout)

    def test_marketplace_and_mirrors(self):
        self.check()
        data = json.loads(self.market.read_text())
        data['plugins'][1]['source'] = './'
        self.market.write_text(json.dumps(data))
        self.check('wrong source or version')
        (self.root / 'creator/.antigravity-plugin/plugin.json').unlink()
        self.check('differs from plugin.json')
        self.plugin.unlink()
        self.check('expected mc-modding')

    def test_frontmatter_keys_appear_once(self):
        skill = self.root / 'skills/beta/mc-modding/SKILL.md'
        skill.write_text('---\nname: mc-modding\ndescription: Test\nmetadata:\n  status: beta\n  name: nested\n---\n')
        self.check()
        for text, key in [('name: mc-modding\nname: other\ndescription: Test', 'name'),
                          ('name: mc-modding\ndescription: Test\ndescription: "Again"', 'description')]:
            with self.subTest(key=key):
                skill.write_text(f'---\n{text}\n---\n')
                self.check(f'skills/beta/mc-modding/SKILL.md: frontmatter key {key!r} appears more than once')

    def test_trigger_report_counts_names_and_descriptions_by_profile(self):
        skill = self.root / 'skills/beta/mc-modding/SKILL.md'
        skill.write_text('---\nname: mc-modding\ndescription: "测试: X"\n---\nNot a trigger.', encoding='utf-8')
        for profile, expected in [('lite', {'mc-modding': 15}),
                                  ('full', {'mc-modding': 15, 'mc-creator': 14})]:
            with self.subTest(profile=profile):
                result = subprocess.run([sys.executable, '-B', 'scripts/check_skills.py', '--triggers', profile],
                                        cwd=self.root, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith('{'), result.stdout)
                report = json.loads(result.stdout)
                self.assertEqual(report['profile'], profile)
                self.assertEqual(report['characters_by_skill'], expected)
                self.assertEqual(report['total_characters'], sum(expected.values()))

    def test_template_sources_cannot_embed_local_paths(self):
        template = self.root / 'skills/beta/mc-modding/templates'
        template.mkdir()
        for name in ('Probe.java', 'build.gradle', 'gradle.properties'):
            with self.subTest(name=name):
                path = template / name
                path.write_text('path = ' + 'X:' + '/private/example')
                self.check(name + ': line 1: an absolute local path')
                path.unlink()

    def test_install_cannot_activate_servers(self):
        (self.root / '.mcp.json').write_text('{}')
        self.check('MCP setup must be opt-in')

    def test_rejects_outside_or_duplicate_paths(self):
        data = json.loads(self.plugin.read_text())
        for path in ('./creator/skills/beta/mc-creator', './skills/../creator', './skills/beta/mc-modding'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.plugin.write_text(json.dumps(dict(data, skills=data['skills'] + [path])))
                profiles.export(self.root, 'lite', self.out)
        self.assertFalse(self.out.exists())

    def test_global_names(self):
        data = json.loads(self.plugin.read_text())
        data['skills'] = ['./skills/beta/mc-creator']
        self.plugin.write_text(json.dumps(data))
        (self.root / 'skills/beta/mc-modding').rename(self.root / 'skills/beta/mc-creator')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            profiles.export(self.root, 'full', self.out)

    def test_nonempty(self):
        with self.assertRaisesRegex(ValueError, 'empty'):
            profiles.export(self.root, 'lite', self.root)

    def test_export_ignores_generated_gradle_files(self):
        template = self.root / 'skills/beta/mc-modding/templates'
        template.mkdir()
        (template / 'build.gradle').write_text('plugins {}')
        for name in ['.gradle/cache.bin', 'build/reports/problems.html']:
            generated = template / name
            generated.parent.mkdir(parents=True)
            generated.write_bytes(b'local data')
        self.assertEqual(profiles.portable_files(template), [Path('build.gradle')])

    def test_export_contents(self):
        lite = {f.parent for f in (ROOT / 'skills').rglob('SKILL.md')}
        extra = {f.parent for f in (ROOT / 'creator/skills').rglob('SKILL.md')}
        self.assertTrue(extra)
        for profile, expected in [('lite', lite), ('full', lite | extra)]:
            out = self.out / profile
            measured = subprocess.check_output([sys.executable, ROOT / 'scripts/export_profile.py', profile, '--size'],
                                               cwd=self.root, text=True)
            self.assertFalse(out.exists())
            self.assertEqual(profiles.export(ROOT, profile, out), len(expected))
            size = sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
            self.assertIn(f'{profile}: {size} bytes,', measured)
            self.assertEqual({p.name for p in out.iterdir()}, {'skills', 'LICENSE', 'NOTICE'})
            self.assertEqual({p.name for p in (out / 'skills').iterdir()}, {p.name for p in expected})
            for folder in expected:
                dest = out / 'skills' / folder.name
                for src in folder.rglob('*'):
                    relative = src.relative_to(folder)
                    if set(relative.parts) & {'__pycache__', 'build', '.gradle'}:
                        self.assertFalse((dest / relative).exists())
                    elif src.is_file() and src.suffix not in ('.pyc', '.pyo'):
                        self.assertEqual(src.read_bytes(), (dest / relative).read_bytes())
            self.assertFalse(list(out.rglob('__pycache__')))
            self.assertFalse(list(out.rglob('.mcp.json')))
