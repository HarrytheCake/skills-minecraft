import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / 'evals/zero-shot/compare.py'


def record(arm):
    return {
        'arm': arm, 'isolation': 'clean', 'quality': 'passed',
        'match': dict.fromkeys('task rubric agent model settings machine tools permissions cache limits'.split(), 'private-id'),
        'stages': [
            {'id': 'private-stage', 'gate': 'passed', 'wall_ms': 100,
             'calls': [[20, 40, 10, 10], [5, 0, 0, 5], [0, 5, 0, 5]],
             'retries': 1, 'failed_attempts': 1, 'human_ms': 20, 'skipped_checks': 0, 'interventions': 0},
            {'id': 'verify', 'gate': 'passed', 'wall_ms': 200,
             'calls': [[70, 10, 10, 10]], 'retries': 0, 'skipped_checks': 0, 'interventions': 0},
        ],
    }


class TrialCompare(unittest.TestCase):
    def setUp(self):
        self.base = record('baseline')
        self.profile = record('lite')

    def compare(self, invalid=False):
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / f'private-{i}.json' for i in range(2)]
            for path, data in zip(files, [self.base, self.profile]):
                path.write_text(json.dumps(data), encoding='utf-8')
            run = subprocess.run([sys.executable, '-I', '-B', CLI, *files], cwd=tmp,
                                 capture_output=True, text=True)
        self.assertNotIn('private-', run.stdout + run.stderr)
        self.assertEqual(run.returncode, 2 if invalid else 0, run.stderr)
        if invalid:
            self.assertEqual(run.stderr.strip(), 'invalid record')
        else:
            return json.loads(run.stdout)

    def test_counts_cache_retry_and_helper_once_not_concurrent_time(self):
        self.profile['stages'][0]['calls'].append([10, 0, 0, 10])
        self.profile['stages'][0]['wall_ms'] = 40
        result = self.compare()
        self.assertEqual(result['scope'], 'pilot')
        self.assertEqual(result['verdict'], 'matched')
        stage = result['stages'][0]
        self.assertEqual(stage['baseline']['tokens'], 100)
        self.assertEqual(stage['baseline']['cache_read'], 45)
        self.assertEqual(stage['token_savings_pct'], -20)
        total = result['overall']
        self.assertEqual(total['baseline']['tokens'], 200)
        self.assertEqual(total['baseline']['retries'], 1)
        self.assertEqual(total['baseline']['wall_ms'], 300)
        self.assertEqual(total['token_savings_pct'], -10)
        self.assertEqual(total['time_savings_pct'], 20)

    def test_missing_metrics_propagate_independently_and_zero_has_no_ratio(self):
        self.base['stages'][0].update(calls=[], wall_ms=0, human_ms=0)
        self.profile['stages'][1]['calls'][0][2] = None
        result = self.compare()
        for metric in ('token_savings_pct', 'time_savings_pct'):
            self.assertIsNone(result['stages'][0][metric])
        overall = result['overall']
        self.assertIsNone(overall['profile']['tokens'])
        self.assertIsNone(overall['profile']['human_ms'])
        self.assertIsNone(overall['token_savings_pct'])
        self.assertEqual(overall['time_savings_pct'], -50)
        self.profile['stages'][1]['calls'] = None
        self.assertIsNone(self.compare()['overall']['profile']['tokens'])

    def test_only_confirmed_uncoached_arms_complete(self):
        self.base['first_input'] = self.profile['first_input'] = 100
        stage = self.profile['stages'][1]
        stage['approvals'] = 2
        self.assertEqual(self.compare()['verdict'], 'matched')
        for fields in ({'interventions': 1}, {'interventions': None}, {}):
            with self.subTest(fields=fields):
                stage.pop('interventions', None)
                stage.update(fields)
                result = self.compare()
                self.assertEqual(result['overall']['profile']['completion'], 0)
                self.assertEqual(result['overall']['profile']['interventions'], fields.get('interventions'))
                self.assertEqual(result['verdict'], 'completion_only')
                self.assertIsNone(result['first_input_delta'])
                for pair in result['stages'] + [result['overall']]:
                    self.assertIsNone(pair['token_savings_pct'])
                    self.assertIsNone(pair['time_savings_pct'])

    def test_each_wait_fits_elapsed_time_even_if_waits_overlap(self):
        stage = self.base['stages'][0]
        stage.update(setup_ms=100, build_ms=90, human_ms=90)
        self.assertEqual(self.compare()['verdict'], 'matched')
        stage['wall_ms'] = None
        self.assertIsNone(self.compare()['overall']['time_savings_pct'])
        stage.update(wall_ms=0, setup_ms=None, build_ms=None, human_ms=None)
        for key in ('setup_ms', 'build_ms', 'human_ms'):
            with self.subTest(key=key):
                stage[key] = 1
                self.compare(invalid=True)
            stage[key] = None

    def test_rejects_bad_records_without_echoing_private_values(self):
        for key, value in [('wall_ms', -1), ('build_ms', float('inf')), ('retries', True),
                           ('calls', [[1, 2, 3, float('nan')]]), ('calls', [[-1, 2, 3, 4]]),
                           ('calls', [[1, 2, 3]]), ('gate', 'private-status'), ('id', 'verify'),
                           ('private-extra', 0)]:
            with self.subTest(key=key, value=value):
                self.base = record('baseline')
                self.base['stages'][0][key] = value
                self.compare(invalid=True)
        self.base = record('baseline')
        del self.base['match']['permissions']
        self.compare(invalid=True)

    def test_first_input_delta_only_with_matched_probe(self):
        self.profile['arm'] = 'full'
        self.base['first_input'] = 500
        self.assertIsNone(self.compare()['first_input_delta'])
        self.profile['first_input'] = 650
        self.assertEqual(self.compare()['first_input_delta'], 150)

    def test_completion_only_for_unmatched_or_unsuccessful_pair(self):
        for section, key, value in [('match', 'cache', 'warm'), ('match', 'rubric', 'other'),
                                    ('stage', 'id', 'other'), ('stage', 'gate', 'blocked'),
                                    ('stage', 'skipped_checks', 1), ('arm', 'quality', 'failed'),
                                    ('arm', 'isolation', 'contaminated'), ('arm', 'isolation', 'unreviewed')]:
            with self.subTest(key=key, value=value):
                self.base = record('baseline')
                self.base['first_input'] = self.profile['first_input'] = 100
                target = {'match': self.base['match'], 'stage': self.base['stages'][1], 'arm': self.base}
                target[section][key] = value
                result = self.compare()
                self.assertEqual(result['verdict'], 'completion_only')
                self.assertIsNone(result['first_input_delta'])
                if key == 'gate':
                    self.assertEqual(result['overall']['baseline']['completion'], 0)
                    self.assertEqual(result['overall']['profile']['completion'], 1)
                for pair in result['stages'] + [result['overall']]:
                    self.assertIsNone(pair['token_savings_pct'])
                    self.assertIsNone(pair['time_savings_pct'])
