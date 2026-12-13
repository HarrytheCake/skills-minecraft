"""Local protocol checks with simulated hosts; no real account or network requests."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BETA = Path(__file__).resolve().parents[1] / 'creator/skills/beta'
sys.path.insert(0, str(BETA / 'mc-cinematics/scripts'))
sys.path.insert(0, str(BETA / 'mc-social-publish/scripts'))
import check_editor
import social_post


class IntegrationPackaging(unittest.TestCase):
    def test_examples_and_credits(self):
        editor = BETA / 'mc-cinematics/editor.example.json'
        social = BETA / 'mc-social-publish/aitoearn.example.json'
        self.assertEqual(json.loads(editor.read_text())['mcpServers']['ic-editor'],
                         {'command': 'ic-editor-mcp', 'args': []})
        sites = json.loads(social.read_text())['mcpServers']
        for site, region in [('aitoearn-cn', 'cn'), ('aitoearn-global', 'ai')]:
            self.assertEqual(sites[site], dict(type='http', url=f'https://aitoearn.{region}/api/ai/agent/mcp'))
        root = BETA.parents[2]
        for file in [root / 'NOTICE', *root.glob('README*.md')]:
            credits = file.read_text(encoding='utf-8')
            for repo in ('SanZiNEO/ImmersiveCinematics', 'SanZiNEO/ImmersiveCinematicsEditor',
                         'yikart/AiToEarn', 'dreammis/social-auto-upload'):
                self.assertIn(f'https://github.com/{repo})', credits, file.name)


class CinematicBridge(unittest.TestCase):
    def test_context_only(self):
        with patch('check_editor.http.client.HTTPConnection') as transport:
            conn = transport.return_value
            response = conn.getresponse.return_value
            response.status = 200

            def reply(size):
                verb, path, body, headers = conn.request.call_args.args
                self.assertEqual((verb, path), ('POST', '/v1/call'))
                self.assertEqual(headers['Authorization'], 'Bearer test-only')
                data = json.loads(body)
                self.assertEqual(data['method'], 'editor_context')
                self.assertEqual(data['params'], {})
                info = dict(host='electron', methods=['script_read'], workspace=None, document=None)
                return json.dumps(dict(version=1, requestId=data['requestId'], ok=True, result=info))

            response.read.side_effect = reply
            host, missing = check_editor.check('http://127.0.0.1:3000', 'test-only')
            transport.assert_called_once_with('127.0.0.1', 3000, timeout=5)
            self.assertEqual(host, 'electron')
            self.assertNotIn('script_read', missing)
            self.assertIn('script_save', missing)
            conn.close.assert_called_once()

    def test_no_redirect_or_foreign_host(self):
        with patch('check_editor.http.client.HTTPConnection') as transport:
            for url in ['http://example.org', 'http://127.0.0.1@other', 'http://127.0.0.1/path', 'http://127.0.0.1:0']:
                with self.assertRaises(ValueError):
                    check_editor.check(url, 'test-only')
            transport.assert_not_called()
            response = transport.return_value.getresponse.return_value
            response.status = 302
            with self.assertRaises(ValueError):
                check_editor.check('http://127.0.0.1', 'test-only')
            transport.return_value.request.assert_called_once()


class ProviderJobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        self.sau = root / 'sau'
        self.sau.touch()
        self.state = root / 'receipts'
        self.job = root / 'staging/post.json'
        self.job.parent.mkdir()
        self.clip = self.job.with_name('clip.mp4')
        self.clip.write_bytes(b'approved footage')
        self.data = dict(provider='sau', title='Tank & pipe', account='demo', platform='youtube',
                         visibility='public', when='now', release_url='https://example.org/release',
                         media=['clip.mp4'], text='Shown in game')
        process = patch('social_post.subprocess.run')
        self.run_command = process.start()
        self.addCleanup(process.stop)

    def invoke(self, *options, approve=None):
        self.job.write_text(json.dumps(self.data))
        argv = ['social_post.py', str(self.job), *map(str, options)]
        if approve:
            argv += ['--state', str(self.state), '--approve', approve, '--verified-account', 'demo']
        output = io.StringIO()
        with patch.object(sys, 'argv', argv), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            social_post.main()
        return output.getvalue()

    def key(self):
        return self.invoke().split('SHA256: ')[1].strip()

    def test_sau_submission_once(self):
        key = self.key()
        self.run_command.assert_not_called()
        result = self.invoke('--sau', self.sau, approve=key)
        self.assertEqual(json.loads(result)['status'], 'pending')
        self.assertIn('do not upload again', self.invoke('--sau', self.sau, approve=key))
        self.assertEqual(self.run_command.call_count, 2)
        check, upload = self.run_command.call_args_list
        self.assertEqual(check.args[0][1:], ['youtube', 'check', '--account=demo'])
        argv = upload.args[0]
        self.assertIn('--title=Tank & pipe', argv)
        self.assertIn('--desc=Shown in game\n\nhttps://example.org/release', argv)
        self.assertIn('--visibility=public', argv)
        self.assertFalse(upload.kwargs.get('shell'))
        self.assertIn('operator-confirmed', self.invoke('--confirmed', 'published', 'demo-id', approve=key))
        self.assertIn('demo-id', self.invoke('--sau', self.sau, approve=key))
        self.assertEqual(self.run_command.call_count, 2)

    def test_sau_reject_unsupported(self):
        for bad in [dict(platform='tiktok'), dict(platform='bilibili'), dict(account='../other'),
                    dict(visibility='private'), dict(when='2030-07-18T15:00:00Z'), dict(media=[])]:
            with self.subTest(bad=bad), patch.dict(self.data, bad), self.assertRaises(SystemExit):
                self.invoke()
        self.run_command.assert_not_called()

    def test_failure_before_and_after_submission(self):
        key = self.key()
        failure = subprocess.CalledProcessError(1, 'test')
        self.run_command.side_effect = [failure, None, failure]
        with self.assertRaises(SystemExit):
            self.invoke('--sau', self.sau, approve=key)
        self.assertFalse(self.state.exists())
        with self.assertRaises(SystemExit):
            self.invoke('--sau', self.sau, approve=key)
        self.assertIn('pending', self.invoke('--sau', self.sau, approve=key))
        self.assertEqual(self.run_command.call_count, 3)

    def test_aitoearn_reservation_is_not_an_upload(self):
        self.data.update(provider='aitoearn-cn', visibility='private')
        key = self.key()
        for change in [dict(provider='aitoearn-global'), dict(title='changed'), dict(account='another')]:
            with patch.dict(self.data, change), self.assertRaises(SystemExit):
                self.invoke('--handoff', approve=key)
        self.assertFalse(self.state.exists())
        self.assertIn('reserved', self.invoke('--handoff', approve=key))
        self.assertIn('pending', self.invoke('--handoff', approve=key))
        self.run_command.assert_not_called()
        self.assertFalse(list(self.state.glob('*.json')))

    def test_approval_required_and_correct_route(self):
        key = self.key()
        self.assertIn('Preview only', self.invoke('--sau', self.sau))
        for action in [('--handoff',), ('--adapter', 'other.py'), ('--confirmed', 'published', 'post')]:
            with self.assertRaises(SystemExit):
                self.invoke(*action, approve=key)
        self.run_command.assert_not_called()
        self.assertFalse(self.state.exists())
