"""Offline Full distribution rehearsal. Run directly for a simulated receipt summary.

Only the copied skill and this local fake run. All raw state is disposable; the
summary is deliberately not a social_post receipt or a usable delivery job.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'creator/skills/beta/mc-social-publish'

# A separate process per action. Its ledger is independent of the helper's state.
ADAPTER = '''
import hashlib, json, sys
from pathlib import Path
root = Path(__file__).parent
request = json.load(sys.stdin)
post = request['post']
action = request['action']
account = post['account']
assert post['platform'] == 'simulation' and account in ('kiln', 'forge')
ledger = root / account
with (root / 'calls').open('a') as stream:
    print(account, action, file=stream)
phase = (root / 'phase').read_text()
if action == 'check':
    print(json.dumps(dict(platform='simulation', account=account, ready=phase != 'offline')))
elif action == 'publish':
    for item in post['media']:
        data = (Path(request['media_dir']) / item['name']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == item['sha256']
    with ledger.open('x') as stream:
        json.dump(post, stream)
    if phase == 'lost-reply':
        sys.exit(1)  # accepted, process stopped before returning a reply
    print('{}')
elif action == 'status':
    assert post == json.loads(ledger.read_text())
    if phase == 'unknown':
        print('{}')
    elif phase == 'tagged':
        print(json.dumps(dict(key=request['key'], status='published', id='fake', simulation_only=True)))
    else:
        print(json.dumps(dict(key=request['key'], status=phase, id='SIMULATION-' + account)))
'''


class Distribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.skill = shutil.copytree(SKILL, self.root / SKILL.name, ignore=shutil.ignore_patterns('__pycache__'))
        self.adapter = self.root / 'simulation.py'
        self.adapter.write_text(ADAPTER, encoding='utf-8')
        self.state = self.root / 'simulation-only'
        self.stage = self.root / 'staging'
        self.stage.mkdir()
        self.clip = self.stage / 'tour.mp4'
        self.clip.write_bytes(b'simulated flythrough, not playable media')
        (self.stage / 'tour.srt').write_bytes(b'1\n00:00:00,000 --> 00:00:01,000\nKiln active\n')
        self.now = dict(platform='simulation', account='kiln', visibility='public', when='now',
                        text='Kiln tour 1.2', release_url='https://example.invalid/releases/1.2',
                        media=['tour.mp4', 'tour.srt'])
        self.later = dict(self.now, account='forge', visibility='private', when='2035-06-15T12:00:00+08:00',
                          text='熔炉演示：预览版')

    def invoke(self, data, *args, error=None):
        job = self.stage / (data['account'] + '.json')
        job.write_text(json.dumps(data), encoding='utf-8')
        result = subprocess.run([sys.executable, '-IB', 'scripts/social_post.py', job, *args],
                                cwd=self.skill, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr or result.stdout)
        if error:
            self.assertIn(error.encode(), result.stderr)
        else:
            return result.stdout.decode('utf-8')

    def preview(self, data):
        raw, key = self.invoke(data).split('Preview only. SHA256: ')
        post = dict(data, media=[dict(name=name, sha256=hashlib.sha256((self.stage / name).read_bytes()).hexdigest())
                                 for name in data['media']])
        self.assertEqual(json.loads(raw), post)
        self.assertEqual(key.strip(), hashlib.sha256(json.dumps(post, sort_keys=True).encode()).hexdigest())
        return key.strip()

    def attempt(self, data, key, phase, error=None):
        (self.root / 'phase').write_text(phase)
        raw = self.invoke(data, '--state', self.state, '--approve', key, '--adapter', self.adapter, error=error)
        if raw:
            return json.loads(raw)

    def calls(self):
        return (self.root / 'calls').read_text().splitlines()

    def test_two_destinations(self):
        first, second = self.preview(self.now), self.preview(self.later)
        self.attempt(self.later, first, 'published', 'approval')
        self.assertFalse((self.root / 'calls').exists())
        self.attempt(self.now, first, 'offline', 'not ready')
        self.assertFalse(self.state.exists())  # preflight failed; safe to retry after repair
        self.attempt(self.now, first, 'accepted', 'accepted')
        self.attempt(self.now, first, 'moderating', 'moderating')
        self.assertFalse(list(self.state.glob('*.json')))
        self.attempt(self.later, second, 'lost-reply', 'adapter failed')
        self.attempt(self.later, second, 'unknown', 'unconfirmed')
        self.assertEqual(len(list(self.state.glob('*.pending'))), 2)
        self.assertFalse(list(self.state.glob('*.json')))
        scheduled = self.attempt(self.later, second, 'scheduled')
        self.assertEqual(scheduled, dict(key=second, status='scheduled', id='SIMULATION-forge'))
        for data, key in ((self.now, first), (self.later, second)):
            receipt = self.attempt(data, key, 'published')
            self.assertEqual(receipt, dict(key=key, status='published', id='SIMULATION-' + data['account']))
            self.assertEqual(json.loads((self.state / (key + '.json')).read_text()), receipt)
            calls = self.calls()
            self.assertEqual(self.attempt(data, key, 'offline'), receipt)
            self.assertEqual(self.calls(), calls)
            self.assertEqual(calls.count(data['account'] + ' publish'), 1)
            observed = json.loads((self.root / data['account']).read_text())
            self.assertEqual(hashlib.sha256(json.dumps(observed, sort_keys=True).encode()).hexdigest(), key)
            if __name__ == '__main__':
                print(json.dumps(dict(simulation_only=True, preview_sha256=key, simulated_id=receipt['id'],
                                      simulated_outcome=receipt['status'], simulated_preview=observed,
                                      submissions=calls.count(data['account'] + ' publish'), live_delivery=False)))

    def test_changed_preview(self):
        key = self.preview(self.now)
        for change in [dict(account='forge'), dict(platform='other'), dict(visibility='private'),
                       dict(when=self.later['when']), dict(text='Edited'), dict(media=['tour.mp4']),
                       dict(release_url='https://example.invalid/2')]:
            with self.subTest(change=change):
                self.attempt(dict(self.now, **change), key, 'published', 'approval')
        self.clip.write_bytes(b'new cut')
        self.attempt(self.now, key, 'published', 'approval')
        self.assertFalse((self.root / 'calls').exists())

    def test_edit_cannot_bypass_uncertain_attempt(self):
        key = self.preview(self.now)
        self.attempt(self.now, key, 'lost-reply', 'adapter failed')
        changed = dict(self.now, text='Corrected caption')
        self.attempt(changed, self.preview(changed), 'published', 'reconcile')
        self.assertEqual(self.calls(), ['kiln check', 'kiln publish'])
        self.assertEqual(self.attempt(self.now, key, 'published')['id'], 'SIMULATION-kiln')
        self.assertEqual(self.calls().count('kiln publish'), 1)

    def denied_state(self, data, route):
        deny = """
import runpy, sys
from pathlib import Path
state = Path(sys.argv.pop(1))
def deny(event, args):
    if event in ('os.scandir', 'os.listdir') and Path(args[0]) == state:
        raise PermissionError('state denied')
sys.addaudithook(deny)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        edited = self.preview(data)
        run = subprocess.run([sys.executable, '-IB', '-c', deny, self.state, 'scripts/social_post.py',
                              self.stage / 'kiln.json', '--state', self.state, '--approve', edited, *route],
                             cwd=self.skill, capture_output=True, timeout=20)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn(b'state denied', run.stderr)
        self.assertFalse((self.state / (edited + '.pending')).exists())

    def test_unlistable_new_state_cannot_reserve(self):
        data = dict(self.now, provider='aitoearn-global', title='Clip', media=['tour.mp4'])
        self.denied_state(data, ['--verified-account', 'kiln', '--handoff'])

    def test_unlistable_state_blocks_new_custom_and_provider_keys(self):
        key = self.preview(self.now)
        self.attempt(self.now, key, 'lost-reply', 'adapter failed')
        for data, route in [(dict(self.now, text='Edited'), ['--adapter', self.adapter]),
                            (dict(self.now, provider='aitoearn-global', title='Clip', media=['tour.mp4']),
                             ['--verified-account', 'kiln', '--handoff'])]:
            with self.subTest(route=route[0]):
                self.denied_state(data, route)
                self.assertEqual(self.calls(), ['kiln check', 'kiln publish'])

    def test_legacy_pending_marker(self):
        key = self.preview(self.now)
        self.attempt(self.now, key, 'lost-reply', 'adapter failed')
        (self.state / (key + '.pending')).write_bytes(b'')  # old marker has no destination
        other = self.preview(self.later)
        self.attempt(self.later, other, 'published', 'reconcile')
        self.attempt(self.now, key, 'published')
        self.attempt(self.later, other, 'scheduled')
        self.assertEqual(self.calls().count('kiln publish'), 1)

    def test_untrusted_receipt(self):
        key = self.preview(self.now)
        self.attempt(self.now, key, 'tagged', 'unconfirmed')
        receipt = self.state / (key + '.json')
        self.assertFalse(receipt.exists())
        for invalid in [dict(key='other', status='published', id='wrong'),
                        dict(key=key, status='published', id='fake', simulation_only=True),
                        dict(key=key, status='accepted', id='pending')]:
            receipt.write_text(json.dumps(invalid))
            self.attempt(self.now, key, 'published', 'receipt')
        self.assertEqual(self.calls().count('kiln publish'), 1)

    def test_schedule_to_publication(self):
        data = dict(self.later, provider='aitoearn-global', title='Kiln', media=['tour.mp4'])
        key = self.preview(data)
        args = ['--state', self.state, '--approve', key]
        result = self.invoke(data, *args, '--verified-account', data['account'], '--handoff')
        self.assertEqual(json.loads(result)['status'], 'reserved')  # local only, no MCP client
        args += ['--confirmed']
        self.assertEqual(json.loads(self.invoke(data, *args, 'scheduled', 'SIMULATION-job'))['status'], 'scheduled')
        self.invoke(data, *args, 'published', 'different', error='ID')
        self.assertEqual(json.loads(self.invoke(data, *args, 'published', 'SIMULATION-job'))['status'], 'published')


if __name__ == '__main__':
    unittest.main()
