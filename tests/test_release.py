"""Release checks use fabricated records, without accounts or network access."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/beta/mc-release/scripts/release_check.py'


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.jar = self.root / 'demo.jar'
        with ZipFile(self.jar, 'x') as z:
            z.writestr('fabric.mod.json', json.dumps(dict(id='demo', version='1.0', depends=dict(minecraft='1.21'))))
        self.data = self.jar.read_bytes()
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.tested = dict(id='demo', version='1.0', minecraft='1.21', sha256=self.sha,
                           checks=dict(client='pass', server='pass'))
        (self.root / 'notes.md').write_text('First release')
        (self.root / 'copy.jar').write_bytes(self.data)
        self.base = 'https://github.com/demo/mod/releases'
        self.github = dict(tag_name='v1.0', html_url=self.base + '/tag/v1.0', draft=False, prerelease=False,
                           assets=[dict(name='demo.jar', size=len(self.data), state='uploaded', digest='sha256:' + self.sha,
                                        browser_download_url=self.base + '/download/v1.0/demo.jar')])
        self.modrinth = dict(id='abc', project_id='123', version_number='1.0', status='listed', version_type='release',
                             game_versions=['1.21'], loaders=['fabric'], files=[dict(filename='demo.jar', size=len(self.data),
                             hashes=dict(sha512=hashlib.sha512(self.data).hexdigest()))])

    def invoke(self, *args, snapshot=None, github=False, error=None):
        (self.root / 'tested.json').write_text(json.dumps(self.tested))
        dest = ['github', '--project', 'demo/mod', '--tag', 'v1.0'] if github else ['modrinth', '--project', '123']
        if snapshot is not None:
            (self.root / 'snapshot.json').write_text(json.dumps(snapshot))
            args = [*args, '--snapshot', 'snapshot.json']
        res = subprocess.run([sys.executable, '-I', SCRIPT, self.jar, '--tested', 'tested.json', '--notes', 'notes.md',
                              '--provider', *dest, *args], cwd=self.root, capture_output=True)
        self.assertEqual(res.returncode, 2 if error else 0, res.stderr)
        if error:
            self.assertIn(error.encode(), res.stderr)
            return
        return json.loads(res.stdout)

    def test_github_preview_and_independent_comparison(self):
        preview = self.invoke(github=True)
        self.assertEqual(preview['status'], 'preview-only')
        args = ['--preview-sha256', preview['preview_sha256']]
        self.invoke(*args, error='preview changed')
        self.assertEqual(self.invoke(*args, github=True, snapshot=[])['status'], 'not-found-in-snapshot')
        self.invoke(*args, '--download', 'demo.jar', github=True, snapshot=[self.github], error='separate')
        result = self.invoke(*args, '--download', 'copy.jar', github=True, snapshot=[self.github])
        self.assertEqual(result['status'], 'listing-and-download-match')
        self.invoke(github=True, snapshot=[dict(self.github, draft=True)], error='draft')
        self.github['assets'][0]['digest'] = 'sha256:' + '0'*64
        self.invoke(github=True, snapshot=[self.github], error='different GitHub digest')
        (self.root / 'notes.md').write_text('Changed')
        self.invoke(*args, github=True, error='preview changed')

    def test_modrinth_reconcile(self):
        matching = self.invoke(snapshot=[self.modrinth])
        self.assertEqual(matching['status'], 'already-listed-do-not-upload')
        args = ['--preview-sha256', matching['preview_sha256'], '--download', 'copy.jar']
        self.assertEqual(self.invoke(*args, snapshot=[self.modrinth])['status'], 'listing-and-download-match')
        (self.root / 'copy.jar').write_bytes(b'different')
        self.invoke(*args, snapshot=[self.modrinth], error='separate')
        self.invoke(snapshot=[self.modrinth]*2, error='ambiguous')
        for update, why in [({'project_id':'other'}, 'different Modrinth project'), ({'status':'processing'}, 'non-public'),
                            ({'game_versions':['1.21','1.22']}, 'differ'), ({'loaders':['forge']}, 'differ')]:
            self.invoke(snapshot=[dict(self.modrinth, **update)], error=why)
        self.modrinth['files'][0]['hashes']['sha512'] = '0'*128
        self.invoke(snapshot=[self.modrinth], error='different Modrinth digest')

    def test_unverified_build_not_accepted(self):
        self.tested['checks'].pop('server')
        self.invoke(error='required side')
        self.tested['checks'] = dict(client='pass', server='pass')
        self.tested['minecraft'] = '1.22'
        self.invoke(error='exact tested Minecraft')
        self.jar.write_bytes(self.data + b'changed')
        self.invoke(error='differs from tested')


BOTH = 'side="BOTH"'


def mods_toml(mod, version, loader, deps):
    """FML metadata with each dependency as (id, range) or (id, range, side line); required, common by default."""
    flag = 'mandatory=true' if loader == 'forge' else 'type="required"'
    rows = [f'[[dependencies.{mod}]]\nmodId="{dep}"\n{flag}\nversionRange="{spec}"\n{(rest or [BOTH])[0]}\n'
            for dep, spec, *rest in deps]
    return f'modLoader="javafml"\nlicense="Apache-2.0"\n[[mods]]\nmodId="{mod}"\nversion="{version}"\n' + ''.join(rows)


class ForgeAddon(unittest.TestCase):
    """A Forge or NeoForge add-on is checked against the exact host jar it was tested with."""

    def build(self, loader='neoforge', host_range='[1.2.0]', extra=None, host_side=BOTH):
        """host_side is the add-on's whole side line for its host dependency ('' leaves it out)."""
        descriptor = 'META-INF/neoforge.mods.toml' if loader == 'neoforge' else 'META-INF/mods.toml'
        base = [('minecraft', '[1.21.1]'), (loader, '[21.1.200,)')]
        for path, mod, version, deps, files in [
                (self.host, 'gearbox', '1.2.0', base, {'com/example/gearbox/Gear.class': b'x'}),
                (self.jar, 'demo_addon', '1.0.0', base + [('gearbox', host_range, host_side)], extra or {})]:
            path.unlink(missing_ok=True)
            with ZipFile(path, 'x') as z:
                z.writestr(descriptor, mods_toml(mod, version, loader, deps))
                for name, data in files.items():
                    z.writestr(name, data)
        self.tested = dict(id='demo_addon', version='1.0.0', minecraft='1.21.1', loader=loader, loader_version='21.1.265',
                           sha256=hashlib.sha256(self.jar.read_bytes()).hexdigest(),
                           host_sha256=hashlib.sha256(self.host.read_bytes()).hexdigest(),
                           checks=dict(client='pass', server='pass'))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.jar, self.host = self.root / 'demo_addon-1.0.0.jar', self.root / 'gearbox-1.2.0.jar'
        (self.root / 'notes.md').write_text('First release')
        self.build()

    def invoke(self, *args, host=True, snapshot=None, error=None):
        (self.root / 'tested.json').write_text(json.dumps(self.tested))
        if host:
            args = [*args, '--host', self.host.name]
        if snapshot is not None:
            (self.root / 'snapshot.json').write_text(json.dumps(snapshot))
            args = [*args, '--snapshot', 'snapshot.json']
        res = subprocess.run([sys.executable, '-I', SCRIPT, self.jar.name, '--tested', 'tested.json', '--notes', 'notes.md',
                              '--provider', 'modrinth', '--project', '123', *args], cwd=self.root, capture_output=True)
        self.assertEqual(res.returncode, 2 if error else 0, res.stderr)
        if error:
            self.assertIn(error.encode(), res.stderr)
            return
        return json.loads(res.stdout)

    def test_neoforge_and_forge_previews_name_the_host(self):
        for loader in ('neoforge', 'forge'):
            self.build(loader)
            job = self.invoke()['candidate']
            self.assertEqual((job['loader'], job['host'], job['host_version']), (loader, 'gearbox', '1.2.0'))
            self.assertEqual(job['host_sha256'], self.tested['host_sha256'])

    def test_listing_must_name_the_tested_loader(self):
        data = self.jar.read_bytes()
        row = dict(id='abc', project_id='123', version_number='1.0.0', status='listed', version_type='release',
                   game_versions=['1.21.1'], loaders=['neoforge'], files=[dict(filename=self.jar.name, size=len(data),
                   hashes=dict(sha512=hashlib.sha512(data).hexdigest()))])
        self.assertEqual(self.invoke(snapshot=[row])['status'], 'already-listed-do-not-upload')
        self.invoke(snapshot=[dict(row, loaders=['fabric'])], error='differ')

    def test_untested_host_or_unsafe_metadata_refused(self):
        self.invoke(host=False, error='needs --host')
        self.host.write_bytes(self.host.read_bytes() + b'changed')
        self.invoke(error='host differs from the tested host')
        for host_range, why in [('[1.3.0,)', 'incompatible gearbox version'), ('[1.2,2.0)', None)]:
            self.build(host_range=host_range)
            self.invoke(error=why) if why else self.invoke()
        self.build(extra={'META-INF/jarjar/gearbox-1.2.0.jar': b'x'})
        self.invoke(error='never bundle the host')
        self.build(extra={'com/example/gearbox/Gear.class': b'x'})
        self.invoke(error='overlapping host classes')
        self.build()
        self.tested['checks'].pop('server')
        self.invoke(error='required side')

    def test_host_side_read_from_bare_and_quoted_keys(self):
        for loader in ('forge', 'neoforge'):
            for key in ('side', '"side"', "'side'", ' "side" '):
                for value in ('CLIENT', 'SERVER', 'BOTH'):
                    with self.subTest(loader=loader, key=key, value=value):
                        self.build(loader, host_side=f'{key}="{value}"')
                        if value == 'BOTH':
                            self.assertEqual(self.invoke()['candidate']['host'], 'gearbox')
                        else:
                            self.invoke(error='expected required common dependency: gearbox')

    def test_omitted_host_side_defaults_to_both(self):
        for loader in ('forge', 'neoforge'):
            with self.subTest(loader=loader):
                self.build(loader, host_side='')
                self.assertEqual(self.invoke()['candidate']['host'], 'gearbox')

    def test_unreadable_dependency_keys_refused(self):
        for loader in ('forge', 'neoforge'):
            for line, why in [('side.value="BOTH"', 'dotted key'), ('"side".x="BOTH"', 'dotted key'),
                              ('side="BOTH"\n"side"="CLIENT"', 'duplicate mod field'),
                              ('"si\\u0064e"="CLIENT"', 'unreadable metadata key'),
                              ('= "CLIENT"', 'unreadable metadata key')]:
                with self.subTest(loader=loader, line=line):
                    self.build(loader, host_side=line)
                    self.invoke(error=why)

    def rewrite(self, old, new):
        """Replace text in the add-on's neoforge.mods.toml and record the new jar's digest as tested."""
        with ZipFile(self.jar) as z:
            toml = z.read('META-INF/neoforge.mods.toml').decode()
        self.assertIn(old, toml)
        self.jar.unlink()
        with ZipFile(self.jar, 'x') as z:
            z.writestr('META-INF/neoforge.mods.toml', toml.replace(old, new))
        self.tested['sha256'] = hashlib.sha256(self.jar.read_bytes()).hexdigest()

    def test_quoted_mod_id_and_multiline_arrays_are_read(self):
        self.build()
        self.rewrite('modId="gearbox"', '"modId"="gearbox"')
        self.assertEqual(self.invoke()['candidate']['host'], 'gearbox')
        self.build()
        self.rewrite('license="Apache-2.0"\n', 'license="Apache-2.0"\nauthors=[\n  "A [x]", # one\n  "B"\n]\n')
        self.assertEqual(self.invoke()['candidate']['host'], 'gearbox')
        self.build()
        self.rewrite('modId="gearbox"\n', '')
        self.invoke(error='dependency without modId')

    def test_optional_host_is_not_an_add_on(self):
        self.build()
        self.rewrite('modId="gearbox"\ntype="required"', 'modId="gearbox"\ntype="optional"')
        self.invoke(error='expected required common dependency: gearbox')

    def test_fabric_jar_takes_no_host(self):
        self.jar.unlink()
        with ZipFile(self.jar, 'x') as z:
            z.writestr('fabric.mod.json', json.dumps(dict(id='demo_addon', version='1.0.0', depends=dict(minecraft='1.21.1'))))
        self.tested['sha256'] = hashlib.sha256(self.jar.read_bytes()).hexdigest()
        self.invoke(error='only for Forge or NeoForge')
        self.assertEqual(self.invoke(host=False)['candidate']['loader'], 'fabric')
