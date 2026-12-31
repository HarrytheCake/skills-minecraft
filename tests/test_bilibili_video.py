"""Exercise the native CLI through both HTTP boundaries with fictional media and accounts."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

SKILL = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-social-publish'
sys.path.insert(0, str(SKILL / 'scripts'))
import video_post as video
import bilibili_video as bili
import bilibili_auth as auth
import bilibili_upload as transfer

REMOTE = 'BV0000000001'


class Native(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / 'staging'
        self.stage.mkdir()
        self.state = self.root / 'state'
        self.brief = self.stage / 'brief.json'
        self.data = json.loads((SKILL / 'video.example.json').read_text(encoding='utf-8'))
        self.target = self.data['bilibili']
        self.target.update(provider='open', visibility='public', account='demo_app_openid')
        (self.stage / self.data['video']).write_bytes(b'video bytes')
        self.target['cover'] = 'cover.png'
        self.cover = self.stage / 'cover.png'
        self.cover.write_bytes(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 960, 600))
        self.save()
        self.preview = self.root / 'review'
        self.requests = []
        self.moderation = {'state': -1, 'state_desc': 'review'}
        self.archive = {}
        self.openid = self.target['account']
        self.lose_reply = False
        self.part_code = 0
        for p in (patch.dict(os.environ, {'BILIBILI_CLIENT_ID': 'demo', 'BILIBILI_CLIENT_SECRET': 'dummy-secret',
                                         'BILIBILI_ACCESS_TOKEN': 'dummy-token'}, clear=True),
                  patch.object(auth, 'HTTPSConnection', self.connect),
                  patch.object(transfer, 'HTTPSConnection', self.connect),
                  patch.object(subprocess, 'run', side_effect=AssertionError('unexpected CLI fallback'))):
            p.start()
            self.addCleanup(p.stop)
        self.run_cmd('preview', self.brief, '--out', self.preview)
        self.job = json.loads((self.preview / 'bilibili.json').read_text(encoding='utf-8'))
        self.args = [self.brief, '--platform', 'bilibili', '--verified-account', self.openid,
                     '--approve', self.job['approval'], '--state', self.state]
        self.assertFalse(self.requests)

    def save(self):
        self.brief.write_text(json.dumps(self.data), encoding='utf-8')

    def run_cmd(self, *args, fails=False):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, 'argv', ['video_post.py', *map(str, args)]), redirect_stdout(out), redirect_stderr(err):
            if fails:
                with self.assertRaises(SystemExit) as exc:
                    video.main()
                self.assertEqual(exc.exception.code, 2)
            else:
                video.main()
        for secret in ('dummy-secret', 'dummy-token', 'private-upload-key'):
            self.assertNotIn(secret, out.getvalue() + err.getvalue())
        if fails or args[0] == 'preview':
            return err.getvalue()
        return json.loads(out.getvalue())

    def connect(self, host, **kwargs):
        test = self

        class Connection:
            status = 200

            def request(self, method, target, body=None, headers=None):
                url = urlsplit(target)
                test.requests.append((method, url.path))
                params = parse_qs(url.query)
                if host == 'openupos.bilivideo.com':
                    test.assertEqual(url.path, '/video/v2/part/upload')
                    test.assertEqual(headers, {'Content-Type': 'application/octet-stream'})
                    test.assertEqual(params, {'part_number': ['1'], 'upload_token': ['private-upload-key']})
                    test.assertEqual(body, b'video bytes')
                    self.response = {'code': test.part_code}
                    return
                test.assertEqual(host, 'member.bilibili.com')
                test.assertEqual(headers['Access-Token'], 'dummy-token')
                test.assertIn('Authorization', headers)
                path = url.path[len(bili.ROOT):]
                if url.path == auth.ACCOUNT:
                    data = {'openid': test.openid}
                elif path == 'type/list':
                    data = [{'id': 4, 'children': [{'id': 17, 'parent': 4, 'name': '游戏'}]}]
                elif path == 'cover/upload':
                    test.assertIn(b'name="file"', body)
                    test.assertIn(test.cover.read_bytes(), body)
                    test.assertTrue(headers['Content-Type'].startswith('multipart/form-data; boundary='))
                    data = {'url': 'https://archive.biliimg.com/bfs/archive/demo.png'}
                elif path == 'video/init':
                    test.assertEqual(json.loads(body)['utype'], '0')
                    data = {'upload_token': 'private-upload-key'}
                elif path in ('video/complete', 'add-by-utoken'):
                    test.assertEqual(params, {'upload_token': ['private-upload-key']})
                    data = None
                    if path == 'add-by-utoken':
                        test.archive = json.loads(body)
                        if test.lose_reply:
                            raise OSError('private-upload-key')
                        data = {'resource_id': REMOTE}
                elif path == 'view':
                    test.assertEqual(params, {'resource_id': [REMOTE]})
                    data = dict(test.archive, addit_info=test.moderation, resource_id=REMOTE, ptime=100)
                else:
                    test.fail('unexpected endpoint')
                self.response = {'code': 0, 'data': data}

            def getresponse(self):
                return self

            def read(self, limit):
                return json.dumps(self.response).encode()[:limit]

            def close(self):
                pass

        return Connection()

    def test_categories_and_preflight(self):
        self.assertEqual(self.run_cmd('categories', '--verified-account', self.openid), {'17': '游戏'})
        self.target['category_id'] = '4'
        self.save()
        self.args[-3] = video.prepare(self.brief)[1]['bilibili']['approval']
        self.assertIn('second-level', self.run_cmd('upload', *self.args, fails=True))
        self.assertTrue(all(method == 'GET' for method, _ in self.requests))

    def test_native_lifecycle(self):
        expected = {'status': 'pending', 'id': REMOTE}
        self.assertEqual(self.run_cmd('upload', *self.args), expected)
        self.assertEqual(self.requests, [('GET', auth.ACCOUNT), ('GET', bili.ROOT + 'type/list'),
                                       ('POST', bili.ROOT + 'cover/upload'), ('POST', bili.ROOT + 'video/init'),
                                       ('POST', '/video/v2/part/upload'), ('POST', bili.ROOT + 'video/complete'),
                                       ('POST', bili.ROOT + 'add-by-utoken')])
        self.assertEqual(self.archive, dict(title=self.target['title'], tid=17, copyright=1, no_reprint=1,
                                            tag=','.join(self.target['tags']), desc=self.job['post']['description'],
                                            cover='https://archive.biliimg.com/bfs/archive/demo.png'))
        self.assertEqual(self.run_cmd('upload', *self.args), expected)
        self.assertEqual(len(self.requests), 7)
        self.assertEqual(self.run_cmd('status', *self.args)['status'], 'pending')
        self.run_cmd('confirm', *self.args, '--confirm-id', REMOTE, fails=True)
        self.moderation.update(reject_reason='review failed')
        self.assertEqual(self.run_cmd('status', *self.args)['status'], 'rejected')
        self.moderation = {'state': 0}
        self.archive['tid'] = 99
        self.assertEqual(self.run_cmd('status', *self.args)['mismatches'], ['tid'])
        self.archive['tid'] = 17
        self.assertEqual(self.run_cmd('status', *self.args)['status'], 'published')
        self.assertEqual(self.run_cmd('confirm', *self.args, '--confirm-id', REMOTE)['status'], 'operator-confirmed')
        self.assertEqual(self.run_cmd('status', *self.args)['id'], REMOTE)
        self.assertEqual(self.requests.count(('POST', bili.ROOT + 'add-by-utoken')), 1)
        self.assertFalse(list(self.state.glob('*.pending')))
        for p in self.state.iterdir():
            self.assertNotIn(b'private-upload-key', p.read_bytes())

    def test_missing_identity_or_changed_media(self):
        self.run_cmd('upload', *self.args, '--biliup', 'wrong', fails=True)
        self.run_cmd('status', *self.args, fails=True)
        self.assertFalse(self.requests)
        self.openid = 'different'
        self.run_cmd('upload', *self.args, fails=True)
        self.assertEqual(self.requests, [('GET', auth.ACCOUNT)])
        self.cover.write_bytes(self.cover.read_bytes() + b'edit')
        self.run_cmd('upload', *self.args, fails=True)
        self.assertEqual(len(self.requests), 1)

    def test_interrupted_transfer_and_ambiguous_submission(self):
        self.part_code = 100
        self.run_cmd('upload', *self.args, fails=True)
        self.assertFalse(list(self.state.iterdir()))
        self.part_code = 0
        self.lose_reply = True
        self.run_cmd('upload', *self.args, fails=True)
        self.assertEqual(self.run_cmd('upload', *self.args), {'status': 'pending'})
        self.run_cmd('status', *self.args, fails=True)
        self.assertEqual(self.requests.count(('POST', bili.ROOT + 'add-by-utoken')), 1)

    def test_confirm_with_empty_id_never_submits(self):
        self.run_cmd('confirm', *self.args, '--confirm-id', '', fails=True)
        self.assertFalse(self.requests)
        self.run_cmd('upload', *self.args)
        count = len(self.requests)
        self.run_cmd('confirm', *self.args, '--confirm-id', '', fails=True)
        self.assertEqual(len(self.requests), count)

    def test_native_limits(self):
        for key, value in [('title', 'x' * 80), ('summary', 'x' * 249), ('tags', ['x' * 20] * 10),
                           ('cover', '../cover.png'), ('cover', None), ('provider', 'unknown')]:
            with self.subTest(key=key), patch.dict(self.target, {key: value}):
                self.save()
                with self.assertRaises(ValueError):
                    video.prepare(self.brief)
        self.cover.write_bytes(b'bad')
        self.save()
        with self.assertRaises(ValueError):
            video.prepare(self.brief)
        del self.target['cover']
        self.save()
        self.assertNotIn('cover', video.prepare(self.brief)[1]['bilibili']['post'])

    def test_standalone_video_without_release(self):
        self.data.pop('release_url')
        self.save()
        with self.assertRaises(ValueError):
            video.prepare(self.brief)
        self.data.pop('youtube')
        self.save()
        post = video.prepare(self.brief)[1]['bilibili']['post']
        self.assertNotIn('下载', post['description'])
        self.assertEqual(post['provider'], 'open')

    def test_dimensions(self):
        jpeg = b'\xff\xd8\xff\xe0\x00\x04AB\xff\xc2\x00\x08\x08\x02\x58\x03\xc0\x03'
        self.assertEqual(bili.dimensions(jpeg, '.jpg'), (960, 600))


if __name__ == '__main__':
    unittest.main()
