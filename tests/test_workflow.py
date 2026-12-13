"""Run each checkpoint command in a new process against disposable local evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BETA = Path(__file__).resolve().parents[1] / 'skills/beta'
WORK = BETA / 'mc-workflow/scripts/workflow.py'
ENV = BETA / 'mc-environment/scripts/environment.py'


class LocalStudy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def run_script(self, script, *args, code=0, env=None):
        result = subprocess.run([sys.executable, '-I', script, *args], env=env, cwd=self.root, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertNotIn(b'Traceback', result.stderr)
            return result.stderr
        return json.loads(result.stdout)

    def flow(self, *args, code=0):
        return self.run_script(WORK, self.root, *args, code=code)

    def complete(self, stage):
        artifact = self.root / (stage + '.txt')
        if not artifact.exists():
            artifact.write_text('example ' + stage)
        inputs = []
        if stage == 'build':
            src = self.root / 'src'
            src.mkdir(exist_ok=True)
            (src / 'feature.java').write_text('example source')
            inputs = ['--input', 'src']
        return self.flow('record', stage, '--evidence', artifact.name, *inputs, '--tokens', '10', '--seconds', '3')

    def test_lite_rejects_creator_and_premature_completion(self):
        self.flow('init', '--profile', 'lite', '--include', 'video', code=2)
        self.assertFalse(list(self.root.iterdir()))
        state = self.flow('init', '--profile', 'lite')
        self.assertEqual(state['ready'], ['brief'])
        self.assertNotIn('capture', state['stages'])
        self.flow('init', '--profile', 'full', code=2)
        self.flow('record', 'release-preview', '--evidence', 'missing', code=2)
        self.flow('record', 'capture', '--blocked', 'tool', code=2)
        self.assertEqual(self.flow('status'), state)
        self.complete('brief')
        report = self.flow('record', 'environment', '--blocked', 'budget')
        self.assertEqual(report['stages']['environment'], 'blocked:budget')
        self.assertEqual(report['ready'], [])
        self.complete('environment')
        self.flow('record', 'build', '--evidence', 'brief.txt', code=2)
        for stage in ['build', 'gameplay', 'docs', 'release-preview']:
            report = self.complete(stage)
        self.assertTrue(report['preparation_recorded'])
        self.assertEqual(report['metrics'], dict(attempts=7, tokens=None, seconds=None))
        self.assertNotIn('published', report)

    def test_branch_invalidation_and_resume(self):
        self.flow('init', '--profile', 'full', '--include', 'guide', 'narration', 'thumbnail', 'post')
        stages = ['brief', 'environment', 'build', 'gameplay', 'docs', 'release-preview', 'guide', 'capture',
                  'edit', 'narration', 'thumbnail', 'media-review', 'post-preview']
        for stage in stages:
            report = self.complete(stage)
        self.assertTrue(report['preparation_recorded'])
        self.assertEqual(report['metrics'], dict(attempts=13, tokens=130, seconds=39))
        (self.root / 'narration.txt').write_text('new language')
        status = self.flow('status')
        self.assertEqual(status['ready'], ['narration'])
        self.assertEqual(status['stages']['post-preview'], 'stale')
        self.assertEqual(status['stages']['release-preview'], 'recorded')
        status = self.complete('narration')
        self.assertEqual(status['ready'], ['media-review'])
        self.assertEqual(status['stages']['thumbnail'], 'recorded')
        self.complete('media-review')
        self.complete('post-preview')
        (self.root / 'src/new.java').write_text('new feature')
        status = self.flow('status')
        self.assertEqual(status['ready'], ['build'])
        self.assertEqual(status['stages']['gameplay'], 'stale')
        self.assertEqual(status['stages']['release-preview'], 'stale')
        self.flow('record', 'docs', '--evidence', 'docs.txt', code=2)
        status = self.complete('build')
        self.assertEqual(status['ready'], ['gameplay'])
        self.assertEqual(status['stages']['capture'], 'waiting')
        (self.root / 'build.txt').unlink()
        self.assertEqual(self.flow('status')['ready'], ['build'])

    def test_rejects_unsafe_or_empty_evidence(self):
        initial = self.flow('init', '--profile', 'full', '--include', 'thumbnail')
        self.assertNotIn('capture', initial['stages'])
        (self.root / 'empty').touch()
        (self.root / '.env').write_text('not a real secret')
        for name in ['../escaped', '.mc-workflow.json', '.', '.env', 'empty', 'missing', str(self.root)]:
            self.flow('record', 'brief', '--evidence', name, code=2)
        self.assertEqual(self.flow('status'), initial)

    def test_budget_counts_only_missing_and_flags_unknowns(self):
        inventory = self.root / 'inputs.json'
        rows = [dict(name='cached', present=True, download=50, installed=150),
                dict(name='new', present=False, download=8, installed=12)]
        def measure(*args, code=0):
            inventory.write_text(json.dumps(rows))
            return self.run_script(ENV, 'budget', inventory, '--volume', '.', *args, code=code)
        result = measure('--scratch', '8', '--max-disk', '20', '--max-download', '8')
        self.assertEqual((result['cold_download'], result['total_installed']), (58, 162))
        self.assertEqual((result['additional_download'], result['peak_extra_disk']), (8, 20))
        self.assertEqual(measure('--scratch', '8', '--max-disk', '19', code=1)['incremental_budget'], 'over-budget')
        self.assertEqual(measure(code=1)['incremental_budget'], 'unknown')
        rows[1]['download'] = None
        self.assertEqual(measure('--scratch', '0', code=1)['incremental_budget'], 'unknown')
        rows[1]['present'] = True
        result = measure('--scratch', '0', '--max-download', '0')
        self.assertEqual(result['additional_download'], 0)
        self.assertIsNone(result['cold_download'])
        rows.append(rows[0])
        measure(code=2)
        rows.pop()
        rows[0]['download'] = -5
        measure(code=2)

    def test_toolchain_candidates_never_launched(self):
        jdk = self.root / 'jdk'
        gradle = self.root / 'wrapper/dists/gradle-9.1.0-bin/hash/gradle-9.1.0'
        for base in [jdk, gradle]:
            (base / 'bin').mkdir(parents=True)
        for name in ['java', 'javac']:
            (jdk / 'bin' / (name + ('.exe' if os.name == 'nt' else ''))).touch()
        (jdk / 'release').write_text('JAVA_VERSION="21.0.1"')
        (gradle / 'lib').mkdir()
        (gradle / 'bin' / ('gradle.bat' if os.name == 'nt' else 'gradle')).touch()
        (gradle / 'lib/gradle-launcher-9.1.0.jar').touch()
        env = dict(os.environ, PATH='', GRADLE_HOME='', GRADLE_USER_HOME=str(self.root), JAVA_HOME=str(jdk))
        args = ['doctor', '--java', '21', '--gradle', '9.1.0']
        result = self.run_script(ENV, *args, env=env)
        self.assertTrue(result['jdk_found'] and result['gradle_found'])
        self.assertFalse(result['launcher_verified'])
        self.assertNotIn('jdk_home', result)
        (jdk / 'release').write_text('JAVA_VERSION="210"')
        self.assertFalse(self.run_script(ENV, *args, '--jdk', jdk, env=env, code=1)['jdk_found'])
        self.run_script(ENV, 'doctor', '--java', '21', '--gradle', '../*', env=env, code=2)
