"""Offline cross-post rehearsal. No provider, CLI installation or real login required."""
from argparse import Namespace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-social-publish'
sys.path.insert(0, str(SKILL / 'scripts'))
import video_post as video


class Posts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / 'stage'
        self.stage.mkdir()
        self.brief = self.stage / 'brief.json'
        self.data = json.loads((SKILL / 'video.example.json').read_text(encoding='utf-8'))
        # Preserve the original implicit biliup route and its existing approval digests.
        self.data['bilibili'].pop('provider')
        self.data['bilibili']['visibility'] = 'public'
        self.mp4 = self.stage / self.data['video']
        self.mp4.write_bytes(b'fake video')
        self.jobs = self.prepare()
        self.cli = self.root / 'biliup'
        self.cli.touch()
        self.cookies = self.root / 'account.json'
        uid = self.data['bilibili']['account']
        self.cookies.write_text(json.dumps({'token_info': {'mid': int(uid)}, 'cookie_info': {
            'cookies': [{'name': 'DedeUserID', 'value': uid}]}}), encoding='utf-8')

    def prepare(self):
        self.brief.write_text(json.dumps(self.data), encoding='utf-8')
        return video.prepare(self.brief)[1]

    def args(self, platform):
        job = self.jobs[platform]
        bili = platform == 'bilibili'
        return Namespace(brief=self.brief, state=self.root / 'receipts', approve=job['approval'],
                         verified_account=job['post']['account'], platform=platform, confirm_id=None,
                         cookies=self.cookies if bili else None, biliup=self.cli if bili else None)

    def test_standalone_preview(self):
        folder = self.root / 'scripts'
        shutil.copytree(SKILL / 'scripts', folder)
        out = self.root / 'outputs'
        cmd = [sys.executable, '-IB', folder / 'video_post.py', 'preview', self.brief, '--out', out]
        result = subprocess.run(cmd, check=True, capture_output=True)
        self.assertEqual(result.stdout.count(b'not uploaded'), 2)
        for name, job in self.jobs.items():
            self.assertEqual(json.loads((out / (name + '.json')).read_text(encoding='utf-8')), job)
            description = (out / (name + '.txt')).read_bytes().decode()
            self.assertEqual(description, job['post']['description'])
            self.assertIn(self.data[name]['highlights'][0], description)
            self.assertIn(self.data['release_url'], description)
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertFalse((self.root / 'receipts').exists())

    @patch.object(video.youtube_video, 'upload', return_value='abc12345678')
    @patch.object(video.youtube_video, 'verify', return_value='dummy')
    @patch.object(video.subprocess, 'run')
    def test_two_destinations(self, run, verify, upload):
        for platform, remote in [('youtube', 'abc12345678'), ('bilibili', 'BV1234567890')]:
            args = self.args(platform)
            def send():
                return video.deliver(args, self.mp4, self.jobs[platform])
            self.assertEqual(send()['status'], 'pending')
            self.assertEqual(send()['status'], 'pending')
            args.confirm_id = remote
            self.assertEqual(send()['status'], 'operator-confirmed')
            args.confirm_id = None
            self.assertEqual(send()['id'], remote)
        verify.assert_called_once_with(self.data['youtube']['account'])
        upload.assert_called_once()
        run.assert_called_once()
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[:4], [str(self.cli), '--user-cookie', str(self.cookies), 'upload'])
        self.assertIn('--desc=' + self.jobs['bilibili']['post']['description'], cmd)
        self.assertIn('--title=' + self.data['bilibili']['title'], cmd)
        self.assertIn('--tag=' + ','.join(self.data['bilibili']['tags']), cmd)
        self.assertIn('--tid=17', cmd)
        self.assertIn('--no-reprint=1', cmd)
        self.assertIn('--copyright=1', cmd)
        self.assertNotIn('YOUTUBE_ACCESS_TOKEN', run.call_args.kwargs['env'])
        self.assertFalse(Path(cmd[-1]).exists())

    @patch.object(video.subprocess, 'run', side_effect=subprocess.TimeoutExpired('mock', 1))
    def test_ambiguous_and_edited(self, run):
        args = self.args('bilibili')
        job = self.jobs['bilibili']
        with self.assertRaisesRegex(ValueError, 'outcome unknown'):
            video.deliver(args, self.mp4, job)
        self.assertEqual(video.deliver(args, self.mp4, job)['status'], 'pending')
        self.data['bilibili']['title'] += '!'
        changed = self.prepare()['bilibili']
        with self.assertRaisesRegex(ValueError, 'review'):
            video.deliver(args, self.mp4, changed)
        args.approve = changed['approval']
        with self.assertRaisesRegex(ValueError, 'earlier submission'):
            video.deliver(args, self.mp4, changed)
        run.assert_called_once()

    @patch.object(video.subprocess, 'run')
    def test_wrong_login_media_change_and_unapproved_destination(self, run):
        args = self.args('bilibili')
        job = self.jobs['bilibili']
        args.approve = self.jobs['youtube']['approval']
        with self.assertRaisesRegex(ValueError, 'review'):
            video.deliver(args, self.mp4, job)
        args.approve = job['approval']
        self.mp4.write_bytes(b'changed after approval')
        with self.assertRaisesRegex(ValueError, 'video changed'):
            video.deliver(args, self.mp4, job)
        self.cookies.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'login'):
            video.deliver(args, self.mp4, job)
        self.assertFalse(list(args.state.glob('*.pending')))
        run.assert_not_called()

    @patch.object(video.youtube_video, 'verify', return_value='dummy')
    @patch.object(video.youtube_video, 'upload', return_value='abc12345678')
    def test_confirmation_cannot_replace_id(self, upload, verify):
        args = self.args('youtube')
        job = self.jobs['youtube']
        video.deliver(args, self.mp4, job)
        args.confirm_id = 'xyz12345678'
        with self.assertRaisesRegex(ValueError, 'video ID'):
            video.deliver(args, self.mp4, job)
        args.confirm_id = 'abc12345678'
        video.deliver(args, self.mp4, job)
        (args.state / (args.approve + '.json')).write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError):
            video.deliver(args, self.mp4, job)
        upload.assert_called_once()

    @patch.object(video.subprocess, 'run')
    def test_private_biliup(self, run):
        self.data['bilibili'].update(provider='biliup', visibility='private')
        old = self.args('bilibili')
        self.jobs = self.prepare()
        job = self.jobs['bilibili']
        with self.assertRaisesRegex(ValueError, 'review'):
            video.deliver(old, self.mp4, job)
        run.return_value.stdout = b'bvid: BV1234567890'
        args = self.args('bilibili')
        for _ in range(2):
            self.assertEqual(video.deliver(args, self.mp4, job), dict(status='pending', id='BV1234567890'))
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][4:6], ['--submit=web', '--is-only-self=1'])
        self.data['bilibili'].update(provider='open')
        with self.assertRaisesRegex(ValueError, 'visibility'):
            self.prepare()

    @patch.object(video.subprocess, 'run')
    def test_linked_video_is_not_the_new_id(self, run):
        self.data['bilibili']['summary'] += ' BV1111111111'
        self.jobs = self.prepare()
        run.return_value.stdout = b'desc: BV1111111111'
        self.assertEqual(video.deliver(self.args('bilibili'), self.mp4, self.jobs['bilibili']), {'status': 'pending'})

    def test_default_visibility_is_private(self):
        for destination in ('youtube', 'bilibili'):
            self.data[destination].pop('visibility')
        jobs = self.prepare()
        self.assertTrue(all(job['post']['visibility'] == 'private' for job in jobs.values()))

    def test_reject_unrepresentable_jobs(self):
        del self.data['youtube']
        self.assertEqual(list(self.prepare()), ['bilibili'])
        for key, value in [('visibility', 'unlisted'), ('tags', ['a,b']), ('no_reprint', 1),
                           ('cookies', 'login.json'), ('when', 'tomorrow')]:
            with self.subTest(key=key), patch.dict(self.data['bilibili'], {key: value}):
                with self.assertRaises(ValueError):
                    self.prepare()
        self.data['video'] = '../outside.mp4'
        with self.assertRaises(ValueError):
            self.prepare()


if __name__ == '__main__':
    unittest.main()
