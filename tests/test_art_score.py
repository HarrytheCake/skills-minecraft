"""The art comparison's reveal step checks every blind ranking before it scores or writes anything."""
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'evals/art/score.py'
KEY = {'item_one': {'X': 'B', 'Y': 'C', 'Z': 'A'}, 'block_two': {'X': 'C', 'Y': 'A', 'Z': 'B'}}


class Reveal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        (self.work / 'blind-key.json').write_text(json.dumps(KEY), encoding='utf-8')
        self.result = self.work / 'ranks-revealed.json'

    def reveal(self, ranks):
        (self.work / 'ranks.json').write_text(json.dumps(ranks), encoding='utf-8')
        return subprocess.run([sys.executable, '-I', SCRIPT, 'reveal', self.work, self.work / 'ranks.json'],
                              capture_output=True, text=True, encoding='utf-8')

    def test_every_permutation_scores_two_one_zero(self):
        for order in map(''.join, permutations('XYZ')):
            for given in (order, order.lower()):
                with self.subTest(order=given):
                    res = self.reveal({'item_one': given, 'block_two': 'XYZ'})
                    self.assertEqual(res.returncode, 0, res.stderr)
                    saved = json.loads(self.result.read_text(encoding='utf-8'))
                    expected = ''.join(KEY['item_one'][x] for x in order)
                    self.assertEqual(saved['per_task'], {'item_one': expected, 'block_two': 'CAB'})
                    points = {'C': 2, 'A': 1, 'B': 0}
                    for i, c in enumerate(expected):
                        points[c] += 2 - i
                    self.assertEqual(saved['points'], points)

    def test_invalid_rankings_refused_and_result_kept(self):
        self.result.write_text('earlier result', encoding='utf-8')
        for ranks, task in [({'item_one': 'XYZ', 'block_two': 'XXZ'}, 'block_two'), ({'item_one': 'XY'}, 'item_one'),
                            ({'item_one': 'XYQ'}, 'item_one'), ({'item_one': 'XYZZ'}, 'item_one'),
                            ({'item_one': 'X Y Z'}, 'item_one'), ({'item_one': 3}, 'item_one'),
                            ({'item_one': 'XYZ', 'block_two': 'XYZ', 'gui_three': 'XYZ'}, 'gui_three'),
                            ({'item_one': 'XYZ'}, 'block_two'), ({}, 'item_one, block_two')]:
            with self.subTest(ranks=ranks):
                res = self.reveal(ranks)
                self.assertNotEqual(res.returncode, 0)
                self.assertIn(task, res.stderr)
                self.assertEqual(self.result.read_text(encoding='utf-8'), 'earlier result')


if __name__ == '__main__':
    unittest.main()
