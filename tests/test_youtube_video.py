"""Exercise the HTTP boundary using fake connections only."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'creator/skills/beta/mc-social-publish/scripts'))
import youtube_video as yt

CHANNEL = 'UCmock'
SESSION = 'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=secret'
TOKEN = 'offline-test'


def response(code, data=None, url=SESSION):
    result = Mock(status=code)
    result.read.return_value = json.dumps(data).encode()
    result.getheader.return_value = url
    return result


class YouTube(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.video = Path(temp.name) / 'clip.mp4'
        self.video.write_bytes(b'fixture')
        self.post = dict(title='Test', description='\u6d4b\u8bd5\nline', category_id='20',
                         tags=['test'], visibility='unlisted', made_for_kids=False,
                         synthetic_media=True, notify_subscribers=False, account=CHANNEL)
        env = patch.dict(os.environ, YOUTUBE_ACCESS_TOKEN=TOKEN)
        env.start()
        self.addCleanup(env.stop)
        network = patch.object(yt, 'HTTPSConnection')
        self.https = network.start()
        self.addCleanup(network.stop)
        self.connection = self.https.return_value

    def test_upload_stream_and_metadata(self):
        self.connection.getresponse.side_effect = [
            response(200, {'items': [{'id': CHANNEL}]}), response(200), response(201, {'id': 'id_12345678'})]
        def capture(method, path, body, headers):
            self.assertEqual(headers['Authorization'], 'Bearer ' + TOKEN)
            if method == 'GET':
                self.assertEqual(path, '/youtube/v3/channels?part=id&mine=true')
            elif method == 'POST':
                self.assertIn('uploadType=resumable&part=snippet,status&notifySubscribers=false', path)
                self.assertEqual(headers['X-Upload-Content-Length'], '7')
                self.assertEqual(json.loads(body), {
                    'snippet': {'title': 'Test', 'description': self.post['description'],
                                'categoryId': '20', 'tags': ['test']},
                    'status': {'privacyStatus': 'unlisted', 'containsSyntheticMedia': True,
                               'selfDeclaredMadeForKids': False}})
            else:
                self.assertEqual(method, 'PUT')
                self.assertEqual('https://www.googleapis.com' + path, SESSION)
                self.assertEqual(headers['Content-Length'], '7')
                self.assertEqual(headers['Content-Type'], 'video/mp4')
                self.assertEqual(body.read(), b'fixture')
        self.connection.request.side_effect = capture
        token = yt.verify(CHANNEL)
        self.assertEqual(yt.upload(self.post, self.video, token), 'id_12345678')
        self.assertEqual(self.connection.request.call_count, 3)
        self.assertEqual(self.connection.close.call_count, 3)
        for call in self.https.call_args_list:
            self.assertEqual(call.args, ('www.googleapis.com',))

    def test_private_upload_200(self):
        self.connection.getresponse.side_effect = [response(200), response(200, {'id': 'id_12345678'})]
        self.assertEqual(yt.upload(dict(self.post, visibility='private'), self.video, TOKEN), 'id_12345678')
        init = self.connection.request.call_args_list[0]
        self.assertEqual(json.loads(init.kwargs['body'])['status']['privacyStatus'], 'private')
        self.assertEqual(self.connection.request.call_count, 2)

    def test_wrong_or_ambiguous_channel(self):
        for data in ({}, {'items': [{'id': 'other'}]}, {'items': [{'id': CHANNEL}, {}]},
                     {'items': [{'id': CHANNEL}], 'nextPageToken': 'more'}):
            self.connection.getresponse.return_value = response(200, data)
            with self.assertRaises(ValueError):
                yt.verify(CHANNEL)

    def test_missing_or_invalid_secret(self):
        for token in ('', 'header\ninjection'):
            os.environ['YOUTUBE_ACCESS_TOKEN'] = token
            with self.assertRaises(ValueError):
                yt.verify(CHANNEL)
        self.https.assert_not_called()

    def test_untrusted_sessions_and_redirects(self):
        for reply in (response(302), response(200, url=''), response(200, url=SESSION.replace('https', 'http')),
                      response(200, url=SESSION.replace('.com', '.com.evil.invalid')),
                      response(200, url=SESSION.replace('videos', 'other')),
                      response(200, url=SESSION.replace('www.', 'other@www.'))):
            self.connection.reset_mock()
            self.connection.getresponse.return_value = reply
            with self.assertRaisesRegex(ValueError, '^((?!secret).)*$'):
                yt.upload(self.post, self.video, TOKEN)
            self.assertEqual(self.connection.request.call_count, 1)

    def test_ambiguous_transfer_never_retried(self):
        for result in (response(308), response(201, {}), OSError(SESSION + TOKEN)):
            self.connection.reset_mock()
            self.connection.getresponse.side_effect = [response(200), result]
            with self.assertRaises(ValueError) as error:
                yt.upload(self.post, self.video, TOKEN)
            self.assertEqual(self.connection.request.call_count, 2)
            self.assertNotIn(TOKEN, str(error.exception))
            self.assertNotIn('secret', str(error.exception))


if __name__ == '__main__':
    unittest.main()
