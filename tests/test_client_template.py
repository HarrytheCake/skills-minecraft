"""Compile a test-only client and verify its output without a loader or game."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills/dev/mc-dev-client-test'
PROBE = r'''
import java.nio.file.Path;
import java.time.Duration;

class Probe {
    static int tick, closes;
    static void delay(String phase) {
        System.out.println("entered " + phase);
        try {
            Thread.sleep(700);
        } catch (InterruptedException e) {
            throw new AssertionError(e);
        }
    }
    public static void main(String[] args) throws Exception {
        String mode = args.length == 0 ? "normal" : args[0];
        if (mode.equals("restart")) {
            try {
                main(new String[]{"negative"});
                throw new AssertionError("expected failure");
            } catch (AssertionError failure) {
                if (!"inactive".equals(failure.getMessage())) throw failure;
            }
            closes = 0;
            main(new String[]{"normal"});
            return;
        }
        Duration limit = mode.equals("timeout") ? Duration.ofNanos(1)
            : mode.startsWith("late") ? Duration.ofMillis(500) : Duration.ofSeconds(30);
        var test = ClientSelfTest.start(Path.of("."), limit, () -> {
            closes++;
            if (mode.equals("late close")) delay("close");
        },
            new ClientSelfTest.Check("active", () -> tick >= 2, () -> tick == 2),
            new ClientSelfTest.Check("inactive", () -> true, () -> !mode.equals("negative") || tick > 3),
            new ClientSelfTest.Check(mode.equals("duplicate") ? "active" : "reload",
                () -> {
                    if (tick < 6) return false;
                    if (mode.equals("late wait")) {
                        delay("wait");
                        return false;
                    }
                    if (mode.equals("late ready")) delay("ready");
                    return true;
                }, () -> {
                    if (mode.equals("late ready")) throw new AssertionError("late assertion started");
                    if (mode.equals("late assertion")) delay("assertion");
                    if (mode.equals("error")) throw new IllegalStateException("entity");
                    return tick == 6;
                }));
        if (test.isEmpty()) {
            System.out.println("disabled");
            return;
        }
        if (mode.equals("collision")) java.nio.file.Files.writeString(Path.of("results.txt"), "old");
        try {
            int last = mode.equals("missing") ? 5 : mode.equals("late wait") ? 6 : 8;
            for (tick = 1; tick <= last; tick++) test.get().tick();
        } catch (Throwable failure) {
            for (tick++; tick <= 8; tick++) test.get().tick();
            if (closes != 1) throw new AssertionError("close count");
            throw failure;
        }
        if (closes != 1) throw new AssertionError("close count");
    }
}
'''


class ClientTemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.classes = Path(tmp.name).resolve()
        cls.env = {k: v for k, v in os.environ.items() if not k.upper().startswith('MC_TEST_')
                   and k.upper() not in ('CLASSPATH', 'JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS',
                                         'JDK_JAVA_OPTIONS', 'JDK_JAVAC_OPTIONS')}
        for tool in ('javac', 'java'):
            if not shutil.which(tool):
                raise unittest.SkipTest('requires JDK 17+ on PATH')
            version = subprocess.run([tool, '-version'], env=cls.env, cwd=cls.classes,
                                     capture_output=True, text=True, timeout=20)
            major = re.search(r'(?:javac |version ")(\d+)', version.stdout + version.stderr)
            if not major or int(major[1]) < 17:
                raise unittest.SkipTest(f'{tool} requires version 17+')
        (cls.classes / 'Probe.java').write_text(PROBE, encoding='utf-8')
        subprocess.run(['javac', '--release', '17', '-d', '.', SKILL / 'templates/ClientSelfTest.java',
                        'Probe.java'], cwd=cls.classes, env=cls.env, check=True, timeout=30)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name).resolve()
        self.results = self.game / 'results.txt'
        begin = self.protocol('begin', 'plan.json', '--side', 'client', '--checks',
                              'active', 'inactive', 'reload')
        self.attempt = dict(MC_TEST_RUN=json.loads(begin.stdout)['run'], MC_TEST_SIDE='client',
                            MC_TEST_RESULTS=str(self.results), MC_TEST_GAME_DIR=str(self.game))

    def protocol(self, *args):
        return subprocess.run([sys.executable, '-I', '-B', SKILL / 'scripts/selftest.py', *args],
                              cwd=self.game, env=self.env, text=True, stdout=subprocess.PIPE,
                              check=True, timeout=20)

    def probe(self, *args):
        return subprocess.run(['java', '-cp', self.classes, 'Probe', *args], cwd=self.game,
                              env={**self.env, **self.attempt}, capture_output=True, text=True, timeout=20)

    def test_disabled_without_attempt(self):
        self.attempt.clear()
        result = self.probe()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'disabled')
        self.assertFalse(self.results.exists())

    def test_invalid_attempt_refused_before_checks(self):
        for key, value in [('MC_TEST_RUN', 'A' * 32), ('MC_TEST_SIDE', 'server'),
                           ('MC_TEST_GAME_DIR', '.'), ('MC_TEST_GAME_DIR', str(self.classes)),
                           ('MC_TEST_RESULTS', 'results.txt'), ('MC_TEST_RUN', None)]:
            with self.subTest(key=key, value=value):
                original = self.attempt.pop(key)
                if value is not None:
                    self.attempt[key] = value
                result = self.probe()
                self.attempt[key] = original
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('IllegalArgumentException', result.stderr)
                self.assertFalse(self.results.exists())

    def test_no_summary_on_failure_or_incomplete_sequence(self):
        for mode, message in [('negative', 'inactive'), ('error', 'entity'), ('missing', 'close count'),
                              ('timeout', 'timeout'), ('duplicate', 'IllegalArgumentException')]:
            with self.subTest(mode=mode):
                self.results = self.game / (mode + '.txt')
                self.attempt['MC_TEST_RESULTS'] = str(self.results)
                result = self.probe(mode)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse(self.results.exists())

    def test_failed_run_cannot_restart_in_same_jvm(self):
        result = self.probe('restart')
        self.assertNotEqual(result.returncode, 0, 'replacement attempt succeeded')
        self.assertIn('IllegalStateException: client attempt already started', result.stderr)
        self.assertFalse(self.results.exists())

    def test_reload_deadline_includes_wait_and_final_callbacks(self):
        for phase in ('wait', 'ready', 'assertion', 'close'):
            with self.subTest(phase=phase):
                results = self.game / (phase + '.txt')
                self.attempt['MC_TEST_RESULTS'] = str(results)
                result = self.probe('late ' + phase)
                self.assertIn('entered ' + phase, result.stdout)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('AssertionError: timeout: reload', result.stderr)
                self.assertFalse(results.exists())

    def test_exclusive_even_if_file_appears_mid_attempt(self):
        result = self.probe('collision')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('FileAlreadyExistsException', result.stderr)
        self.assertEqual(self.results.read_bytes(), b'old')

    def test_foreground_runner_binds_java_results_to_each_attempt(self):
        env = dict(self.env, HOME=str(self.game), USERPROFILE=str(self.game))
        java = Path(shutil.which('java')).resolve()
        checks = ['active', 'inactive', 'reload']
        runs = set()
        for mode in ('negative', 'normal'):
            out = self.game / mode
            result = subprocess.run(
                [sys.executable, '-I', '-B', SKILL / 'scripts/smoke.py', '--out', out,
                 '--checks', *checks, '--timeout', '15', '--run', '--', java, '-cp', self.classes,
                 'Probe', mode], cwd=self.game, env=env, capture_output=True, text=True, timeout=25)
            plan = json.loads((out / 'plan.json').read_bytes())
            self.assertNotIn(plan['run'], runs)
            runs.add(plan['run'])
            self.assertFalse(list((self.game / '.mc-dev-client-test').iterdir()))
            results = out / 'results.txt'
            if mode == 'negative':
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('AssertionError: inactive', (out / 'client.log').read_text('utf-8'))
                self.assertFalse(results.exists())
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
                verdict = json.loads(result.stdout)
                self.assertEqual(verdict['status'], 'selftest-match')
                self.assertEqual(verdict['scope'], 'dev-classpath')
                self.assertEqual(verdict['run'], plan['run'])
                self.assertEqual(results.read_text('utf-8').splitlines(), [
                    f"MC_TEST {plan['run']} client {name} PASS" for name in checks + ['3/3']])

    def test_waits_again_after_reload_and_verifies(self):
        result = self.probe()
        self.assertEqual(result.returncode, 0, result.stderr)
        verified = self.protocol('verify', 'plan.json', '--results', self.results,
                                 '--exit-code', str(result.returncode))
        self.assertEqual(json.loads(verified.stdout)['status'], 'selftest-match')
