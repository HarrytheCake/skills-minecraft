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
