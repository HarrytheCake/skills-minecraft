"""Offline tests for the signed and unsigned stages of the video transfer."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-social-publish/scripts'))
import bilibili_upload as transfer


TOKEN = 'private+token/A=B&test'
INIT = {'upload_token': TOKEN}


def reply(status=200, raw=b'{"code":0}'):
    result = Mock(status=status)
    result.read.return_value = raw
    return result


class Transfer(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.video = Path(directory.name) / 'video.mp4'
        self.video.write_bytes(b'abcdxy')
        self.client = Mock()
        self.client.request.side_effect = [INIT, None]
        self.https = self.patched(transfer, 'HTTPSConnection')
        self.connection = self.https.return_value
        self.connection.getresponse.return_value = reply()
        self.sleep = self.patched(transfer.time, 'sleep')
        self.patched(transfer, 'PART_BYTES', 4)
        self.progress = Mock()

    def patched(self, host, name, *args):
        handle = patch.object(host, name, *args)
        self.addCleanup(handle.stop)
        return handle.start()

    def run_upload(self):
        return transfer.upload(self.client, self.video, progress=self.progress)

    def test_ordered_raw_bytes_and_signed_merge(self):
        self.assertEqual(self.run_upload(), TOKEN)
        init, complete = self.client.request.call_args_list
        self.assertEqual(init.args, ('POST', '/arcopen/fn/archive/video/init'))
        self.assertEqual(json.loads(init.kwargs['body']), {'name': 'video.mp4', 'utype': '0'})
        self.assertEqual(complete, call('POST', '/arcopen/fn/archive/video/complete',
                                        params={'upload_token': TOKEN}))
        self.assertEqual(self.progress.call_args_list, [call(4, 6), call(6, 6)])
        self.assertEqual(self.connection.request.call_count, 2)
        for index, request in enumerate(self.connection.request.call_args_list):
            self.assertEqual(self.https.call_args_list[index].args, ('openupos.bilivideo.com',))
            method, path = request.args
            self.assertEqual(method, 'POST')
            self.assertEqual(urlsplit(path).path, '/video/v2/part/upload')
            self.assertEqual(parse_qs(urlsplit(path).query), {'part_number': [str(index + 1)],
                                                              'upload_token': [TOKEN]})
            self.assertEqual(request.kwargs, {'body': [b'abcd', b'xy'][index],
                                              'headers': {'Content-Type': 'application/octet-stream'}})
        self.assertEqual(self.connection.close.call_count, 2)

    def test_exact_part_size_and_transient_retries(self):
        self.video.write_bytes(b'1234')
        self.connection.getresponse.side_effect = [OSError(TOKEN), reply(503), reply()]
        self.assertEqual(self.run_upload(), TOKEN)
        first, second, third = self.connection.request.call_args_list
        self.assertEqual(first, second)
        self.assertEqual(second, third)
        self.sleep.assert_has_calls([call(1), call(2)])
        self.progress.assert_called_once_with(4, 4)

    def test_retry_limit_prevents_merge(self):
        self.connection.getresponse.side_effect = [reply(), *[TimeoutError(TOKEN) for _ in range(3)]]
        with self.assertRaisesRegex(ValueError, 'part 2') as result:
            self.run_upload()
        self.assertNotIn(TOKEN, str(result.exception))
        self.assertEqual(self.connection.request.call_count, 4)
        self.client.request.assert_called_once()
        self.progress.assert_called_once_with(4, 6)

    def test_reject_redirect_malformed_or_negative_ack(self):
        for response in (reply(302), reply(400), reply(raw=TOKEN.encode()), reply(raw=b'{}'),
                         reply(raw=b'{"code":false}'), reply(raw=b'{"code":1,"message":"private"}'),
                         reply(raw=b'{"code":0}' + b' ' * transfer.MAX_REPLY)):
            with self.subTest(response=response):
                self.client.request.reset_mock()
                self.client.request.side_effect = [INIT]
                self.connection.request.reset_mock()
                self.connection.getresponse.return_value = response
                with self.assertRaises(ValueError) as result:
                    self.run_upload()
                self.assertNotIn('private', str(result.exception))
                self.client.request.assert_called_once()
                self.connection.request.assert_called_once()
                self.progress.assert_not_called()

    def test_invalid_init_response(self):
        self.client.request.side_effect = [None, {}, {'upload_token': ''}, {'upload_token': 123}]
        for _ in range(4):
            with self.assertRaises(ValueError):
                self.run_upload()
        self.https.assert_not_called()

    def test_empty_and_oversized_videos_do_not_initialize(self):
        self.patched(transfer, 'MAX_BYTES', 5)
        for content in (b'', b'123456'):
            self.video.write_bytes(content)
            with self.assertRaises(ValueError):
                self.run_upload()
        self.client.request.assert_not_called()

    def test_growth_prevents_merge(self):
        def grow(done, total):
            if done == total:
                with self.video.open('ab') as stream:
                    stream.write(b'!')
        with self.assertRaisesRegex(ValueError, 'changed'):
            transfer.upload(self.client, self.video, progress=grow)
        self.client.request.assert_called_once()

    def test_merge_failure_is_terminal(self):
        self.client.request.side_effect = [INIT, ValueError('merge failed')]
        with self.assertRaisesRegex(ValueError, 'merge failed'):
            self.run_upload()
        self.assertEqual(self.client.request.call_count, 2)
        self.assertEqual(self.connection.request.call_count, 2)


if __name__ == '__main__':
    unittest.main()
