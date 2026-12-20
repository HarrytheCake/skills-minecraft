"""Offline CLI contract for the dev client runner."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'skills/dev/mc-dev-client-test/scripts/smoke.py'


class ClientSmoke(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='client smoke ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / 'home'
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        self.adapter = self.root / 'dummy client.py'
        self.adapter.write_text(r'''
from pathlib import Path
import os, sys, time
Path(__file__).with_suffix('.started').touch()
mode, value = sys.argv[1:]
assert value == 'one argument'
game = Path(os.environ['MC_TEST_GAME_DIR'])
assert game.is_absolute() and game == Path.cwd() and game.name == 'game'
assert os.environ['MC_TEST_SIDE'] == 'client'
results = Path(os.environ['MC_TEST_RESULTS'])
assert results.is_absolute() and not results.exists()
run = 'old' if mode == 'stale' else os.environ['MC_TEST_RUN']
prefix = f'MC_TEST {run} client '
lines = [prefix + name + ' PASS' for name in ('active', 'inactive', 'reload', '3/3')]
if mode == 'malformed':
    lines.pop(1)
if mode == 'changed':
    with (game.parent / 'plan.json').open('ab') as stream:
        stream.write(b' ')
results.write_text('\n'.join(lines), encoding='utf-8')
print('private output', flush=True)
if mode == 'wait':
    ready = (game / 'ready').open('w')  # held until exit; blocks deletion on Windows
    print(os.getpid(), file=ready, flush=True)
    end = time.monotonic() + 20
    while not (game / 'stop').exists() and time.monotonic() < end:
        time.sleep(.05)
if mode == 'crash':
    sys.exit(7)
''', encoding='utf-8')

    def test_fresh_attempt_with_spaces_and_private_log(self):
        result = self.invoke(*self.command('attempt', 'ok', '--run'))
        self.assertEqual(result.returncode, 0, result.stderr)
        verdict = json.loads(result.stdout)
        self.assertEqual(verdict['status'], 'selftest-match')
        self.assertEqual(verdict['scope'], 'dev-classpath')
        log = self.root / 'attempt' / 'client.log'
        self.assertIn('private output', log.read_text())
        self.assertNotIn('private output', result.stdout + result.stderr)
        self.assertNotEqual(self.invoke(*self.command('attempt', 'ok', '--run')).returncode, 0)

    def assert_failed_attempt(self, result, mode, reason):
        folder = self.root / mode
        self.assertIn('private output', (folder / 'client.log').read_text())
        run = 'old' if mode == 'stale' else json.loads((folder / 'plan.json').read_text())['run']
        checks = ['active', 'inactive', 'reload', '3/3']
        if mode == 'malformed':
            checks.remove('inactive')
        self.assertEqual((folder / 'results.txt').read_text().splitlines(),
                         [f'MC_TEST {run} client {check} PASS' for check in checks])
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn('selftest-match', result.stdout)
        self.assertIn('error: ' + reason, result.stderr)
        self.assertEqual(list((self.home / '.mc-dev-client-test').iterdir()), [])

    @unittest.skipUnless(os.name == 'posix', 'SIGCHLD inheritance is POSIX only')
    def test_ignored_sigchld_cannot_hide_crash_after_pass(self):
        wrapper = ('import os, signal, sys; signal.signal(signal.SIGCHLD, signal.SIG_IGN); '
                   'os.execv(sys.argv[1], sys.argv[1:])')
        result = self.invoke(sys.executable, '-I', '-B', '-c', wrapper,
                             *self.command('crash', 'crash', '--run', '--timeout', '10'))
        self.assert_failed_attempt(result, 'crash', 'client exited with status 7')

    def test_timeout_stops_client_before_releasing_slot(self):
        result = self.invoke(*self.command('wait', 'wait', '--run', '--timeout', '3'))
        ready = self.root / 'wait/game/ready'
        try:
            pid = int(ready.read_text())
            if os.name == 'nt':
                ready.unlink()  # fails if the dummy still holds its open handle
            else:
                with self.assertRaises(ProcessLookupError):
                    os.kill(pid, 0)
        finally:
            (ready.parent / 'stop').touch()
        self.assert_failed_attempt(result, 'wait', 'client timeout')

    def test_bad_attempts_fail_closed_and_allow_retry(self):
        for mode, reason in [('crash', 'client exited with status 7'),
                             ('stale', 'wrong run, side'), ('malformed', 'wrong run, side'),
                             ('changed', 'attempt plan changed')]:
            with self.subTest(mode=mode):
                result = self.invoke(*self.command(mode, mode, '--run', '--timeout', '10'))
                self.assert_failed_attempt(result, mode, reason)
        retry = self.invoke(*self.command('retry', 'ok', '--run'))
        self.assertEqual(retry.returncode, 0, retry.stderr)

    def command(self, name='attempt', mode='ok', *options):
        # A Windows venv redirector would survive as a separate process boundary.
        python = sys._base_executable if os.name == 'nt' else sys.executable
        return [python, '-I', '-B', str(SCRIPT), '--out', str(self.root / name),
                '--checks', 'active', 'inactive', 'reload', *options, '--', python,
                '-I', '-B', str(self.adapter), mode, 'one argument']

    def invoke(self, *args):
        return subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=15)

    def test_two_slots_across_processes_then_reuse(self):
        clients = {}
        try:
            for name in ('first', 'second'):
                folder = self.root / name / 'game'
                clients[folder] = subprocess.Popen(self.command(name, 'wait', '--run'), env=self.env,
                                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            end = time.monotonic() + 8
            while not all((folder / 'ready').exists() for folder in clients):
                self.assertLess(time.monotonic(), end, 'clients did not both become ready')
                time.sleep(.05)
            third = self.invoke(*self.command('third', 'ok', '--run'))
            self.assertNotEqual(third.returncode, 0)
            self.assertIn('slot', third.stderr)
            self.assertFalse((self.root / 'third').exists())
        finally:
            for folder in clients:
                if folder.exists():
                    (folder / 'stop').touch()
            for client in clients.values():
                client.communicate(timeout=25)
        for client in clients.values():
            self.assertEqual(client.returncode, 0)
        retry = self.invoke(*self.command('third', 'ok', '--run'))
        self.assertEqual(retry.returncode, 0, retry.stderr)

    def test_rejects_unbounded_timeout_relative_command_and_batch(self):
        batch = self.root / 'empty.CMD'
        batch.touch()
        for option in ('0', '3601', 'nan'):
            self.assertNotEqual(self.invoke(*self.command('bad', 'ok', '--timeout', option)).returncode, 0)
        shell = shutil.which('cmd.exe' if os.name == 'nt' else 'sh')
        self.assertIsNotNone(shell)
        for exe in ('python', str(batch), str(shell)):
            command = self.command()
            command[command.index('--') + 1] = exe
            self.assertNotEqual(self.invoke(*command).returncode, 0)

    def test_preview_does_not_launch_or_write(self):
        result = self.invoke(*self.command())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['status'], 'preview')
        self.assertFalse((self.root / 'attempt').exists())
        self.assertFalse(list(self.home.iterdir()))
        self.assertFalse(self.adapter.with_suffix('.started').exists())

    def test_ambiguous_slots_are_not_reclaimed(self):
        slots = self.home / '.mc-dev-client-test'
        for number in (1, 2):
            (slots / f'slot-{number}').mkdir(parents=True)
        result = self.invoke(*self.command('attempt', 'ok', '--run'))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(list(slots.iterdir())), 2)
        self.assertFalse(self.adapter.with_suffix('.started').exists())
