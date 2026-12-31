"""Bilibili Open Platform signing, web consent and refresh tests. All HTTPS calls are mocked."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-social-publish/scripts'))
import bilibili_auth as auth


class BilibiliAuth(unittest.TestCase):
    def setUp(self):
        mock = patch.object(auth, 'HTTPSConnection')
        self.conn = mock.start()
        self.addCleanup(mock.stop)
        self.response = self.conn.return_value.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{"code":0}'
        self.client = auth.Client('fictional-id', 'fictional-private', 'fictional-access')
        self.request = self.conn.return_value.request
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.token = Path(directory.name) / 'token.json'
        self.callback = 'https://example.org/callback'
        env = patch.dict(os.environ, {'BILIBILI_CLIENT_ID': 'fictional-id',
                                      'BILIBILI_CLIENT_SECRET': 'fictional-private',
                                      'BILIBILI_ACCESS_TOKEN': '',
                                      'BILIBILI_TOKEN_FILE': str(self.token),
                                      'BILIBILI_REDIRECT_URI': self.callback})
        env.start()
        self.addCleanup(env.stop)

    @patch.object(auth.time, 'time', return_value=1230000000)
    @patch.object(auth.secrets, 'token_hex', return_value='nonce')
    def test_signed_post(self, nonce, clock):
        token = 'part+two/three='
        body = b'{"video":true}'
        self.client.request('POST', auth.ARCHIVE + 'add-by-utoken', params={'upload_token': token}, body=body)
        self.assertEqual(self.conn.call_args.args[0], 'member.bilibili.com')
        args, kwargs = self.request.call_args
        self.assertEqual(args, ('POST', '/arcopen/fn/archive/add-by-utoken?upload_token=part%2Btwo%2Fthree%3D'))
        self.assertEqual(kwargs['body'], body)
        self.assertEqual(kwargs['headers']['Authorization'],
                         '25119d86d3671c6922a00552da231e11c557f70057ad11bf951d11037863c2f2')
        self.assertEqual(kwargs['headers']['Access-Token'], 'fictional-access')

    def test_empty_and_cover_body_hash(self):
        self.assertIsNone(self.client.request('POST', auth.ARCHIVE + 'video/complete'))
        self.client.request('POST', auth.ARCHIVE + 'cover/upload', body=b'file',
                            content_type='multipart/form-data; boundary=abc')
        self.client.request('GET', auth.ARCHIVE + 'type/list')
        for _, kwargs in self.request.call_args_list:
            self.assertEqual(kwargs['headers']['x-bili-content-md5'], 'd41d8cd98f00b204e9800998ecf8427e')
        self.assertEqual(len({call.kwargs['headers']['x-bili-signature-nonce']
                              for call in self.request.call_args_list}), 3)

    def test_application_openid_only(self):
        self.response.read.return_value = b'{"code":0,"data":{"openid":"approved","name":"other"}}'
        self.client.verify('approved')
        self.assertEqual(self.request.call_args.args, ('GET', '/arcopen/fn/user/account/info'))
        with self.assertRaises(ValueError):
            self.client.verify('other')
        for invalid in (b'{"code":false}', b'{"code":0,"data":{"uid":42}}', b'{}', b'invalid'):
            self.response.read.return_value = invalid
            with self.assertRaises(ValueError):
                self.client.verify('42')

    def test_failures_redact_and_never_retry(self):
        for status, body in ((307, b''), (200, b'{"code":127001,"message":"secret"}'),
                             (200, b'{"code":0,"data":"secret invalid')):
            self.request.reset_mock()
            self.response.status = status
            self.response.read.return_value = body
            with self.assertRaises(ValueError) as err:
                self.client.request('POST', auth.ARCHIVE + 'video/init', params={'token': 'secret'})
            self.assertNotIn('secret', str(err.exception))
            self.request.assert_called_once()
        self.request.side_effect = OSError('secret')
        with self.assertRaisesRegex(ValueError, 'connection failed') as err:
            self.client.account()
        self.assertNotIn('secret', str(err.exception))
        with self.assertRaises(ValueError):
            self.client.request('GET', 'https://example.org/')

    @patch.object(auth.secrets, 'token_urlsafe', return_value='opaque')
    def test_refuse_bad_callback(self, nonce):
        for value in ('https://example.org/other?code=code&state=opaque',
                      self.callback + '?code=code&state=wrong', self.callback + '?code=code',
                      self.callback + '?code=code&state=opaque&code=other'):
            with self.assertRaises(ValueError), patch.object(auth, 'getpass', return_value=value), redirect_stdout(StringIO()):
                auth.authorize()
        self.conn.assert_not_called()
        self.assertFalse(self.token.exists())

    @patch.object(auth.secrets, 'token_urlsafe', return_value='opaque')
    def test_web_consent_and_rotation(self, nonce):
        with redirect_stdout(StringIO()) as log:
            self.response.read.return_value = (b'{"code":0,"data":{"access_token":"user-token",'
                                               b'"refresh_token":"next-token","expires_in":4000000000}}')
            with patch.object(auth, 'getpass', return_value=self.callback + '?code=code%2B1&state=opaque'):
                auth.authorize()
            self.assertIn('https://account.bilibili.com/pc/account-pc/auth/oauth?', log.getvalue())
            self.assertIn('gourl=https%3A%2F%2Fexample.org%2Fcallback', log.getvalue())
            self.assertEqual(self.conn.call_args.args[0], 'api.bilibili.com')
            method, target = self.request.call_args.args
            path, query = target.split('?', 1)
            self.assertEqual((method, path), ('POST', '/x/account-oauth2/v1/token'))
            self.assertIsNone(self.request.call_args.kwargs['body'])
            form = parse_qs(query)
            self.assertEqual(form['code'], ['code+1'])
            self.assertEqual(form['grant_type'], ['authorization_code'])
            self.assertEqual(form['client_secret'], ['fictional-private'])
            self.assertEqual(auth.Client.from_env()._token, 'user-token')
            if os.name == 'posix':
                self.assertFalse(self.token.stat().st_mode & 0o077)
            with self.assertRaises(ValueError):
                auth.authorize()
            self.response.read.return_value = (b'{"code":0,"data":{"access_token":"second-token",'
                                               b'"refresh_token":"replacement","expires_in":4000000000}}')
            auth.authorize(refresh=True)
            method, target = self.request.call_args.args
            path, query = target.split('?', 1)
            self.assertEqual((method, path), ('POST', '/x/account-oauth2/v1/refresh_token'))
            self.assertIsNone(self.request.call_args.kwargs['body'])
            self.assertEqual(parse_qs(query)['refresh_token'], ['next-token'])
            self.assertEqual(auth.Client.from_env()._token, 'second-token')
            self.assertEqual(json.loads(self.token.read_text())['refresh_token'], 'replacement')
            self.response.status = 500
            with self.assertRaises(ValueError):
                auth.authorize(refresh=True)
            self.assertEqual(auth.Client.from_env()._token, 'second-token')
            self.assertEqual(list(self.token.parent.iterdir()), [self.token])
            self.assertNotIn('next-token', log.getvalue())
            self.assertNotIn('user-token', log.getvalue())
            self.assertNotIn('fictional-private', log.getvalue())

    def test_access_token_source(self):
        os.environ['BILIBILI_ACCESS_TOKEN'] = 'injected'
        with self.assertRaises(ValueError):
            auth.Client.from_env()
        del os.environ['BILIBILI_TOKEN_FILE']
        self.assertEqual(auth.Client.from_env()._token, 'injected')
        os.environ['BILIBILI_ACCESS_TOKEN'] = 'token\r\nfoo'
        with self.assertRaises(ValueError):
            auth.Client.from_env()


if __name__ == '__main__':
    unittest.main()
