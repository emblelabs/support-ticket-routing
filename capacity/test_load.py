"""Offline checks. From the repository root run python3 -B -m unittest discover -s capacity."""

import csv
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import subprocess
import sys
import unittest

import load

HERE = Path(__file__).resolve().parent


class CapacityTests(unittest.TestCase):
    def test_small_queues_by_enumeration(self):
        # Enumerate every placement of disagreements in the flagged arrival order.
        for size in range(9):
            for bad in range(size + 1):
                orders = list(combinations(range(size), bad))
                for limit in range(bad + 3):
                    chances = []
                    for slots in range(size + 2):
                        # One additional disagreement is automatic in every order.
                        totals = [1 + sum(i >= slots for i in order) for order in orders]
                        chance = Fraction(sum(t <= limit for t in totals), len(orders))
                        chances.append(chance)
                        self.assertEqual(load.releasing(size, bad, 1, slots, limit),
                                         (Fraction(sum(totals), len(orders)), chance))
                    for goal in (1, 50, 95, 100):
                        target = Fraction(goal, 100)
                        expected = next((n for n, p in enumerate(chances) if p >= target), None)
                        self.assertEqual(load.minimum_reviews(size, bad, 1, limit, goal), expected)

    def test_decide_on_arrival(self):
        arrivals = iter([(9, .1), (3, .5), (5, .4)])
        stream = load.decisions(arrivals, 1, .5)
        self.assertEqual(next(stream), (1, 9, 'review'))
        self.assertEqual(next(arrivals), (3, .5))  # the stream did not look ahead
        self.assertEqual(next(stream)[2], 'overflow')
        self.assertEqual(list(load.decisions([(1, .5), (2, .1)], 1, .5)),
                         [(1, 1, 'automatic'), (2, 2, 'review')])

    def test_no_rounded_certainty_and_invalid_limit_rejected(self):
        self.assertTrue(load.percent(Fraction(1, 10**12)).startswith('<'))
        self.assertTrue(load.percent(Fraction(10**12-1, 10**12)).startswith('>'))
        self.assertEqual(load.percent(Fraction(1)), '100%')
        self.assertEqual(load.percent(Fraction(0)), '0%')
        bad = subprocess.run([sys.executable, '-B', HERE/'load.py', '--limit', '-1', '--csv'],
                             capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertFalse(bad.stdout)

    def test_mean_is_not_a_probability_floor(self):
        mean, chance = load.releasing(684, 253, 39, 655, 50)
        self.assertLess(mean, 50)
        self.assertAlmostEqual(float(chance), .6245990182794917)
        self.assertEqual(load.minimum_reviews(684, 253, 39, 50), 663)
        for slots, reaches in ((662, False), (663, True)):
            p = load.releasing(684, 253, 39, slots, 50)[1]
            self.assertEqual(p >= Fraction(95, 100), reaches)
        self.assertIsNone(load.minimum_reviews(684, 253, 39, 38))

    def test_fixed_predictions_and_every_saved_row(self):
        with (HERE.parent / 'results/decisions.csv').open(encoding='utf-8', newline='') as f:
            rows = {int(r['test_row']): r for r in csv.DictReader(f) if r['method'] == 'linear'}
        self.assertEqual(len(rows), 3080)
        for slots, assigned, extra, released_wrong in (
                (0, 0, 684, 292), (400, 400, 284, 146), (600, 600, 84, 71),
                (684, 684, 0, 39), (700, 684, 0, 39)):
            counts, wrong, trace = load.queue(rows, slots=slots, seed=42)
            self.assertEqual(counts, {'automatic': 2396, 'review': assigned, 'overflow': extra})
            self.assertEqual((wrong['automatic'], sum(wrong.values())), (39, 292))
            self.assertEqual(wrong['automatic'] + wrong['overflow'], released_wrong)
            self.assertEqual(len(trace), extra)
        data = subprocess.check_output([sys.executable, '-B', HERE / 'load.py', '--csv'], text=True)
        self.assertEqual(data, (HERE / 'overflow.csv').read_text(encoding='utf-8'))

    def test_bad_inputs(self):
        for bad in (-1, 1.5, True, None):
            for index in range(5):
                values = [10, 4, 1, 3, 2]
                values[index] = bad
                with self.assertRaises(ValueError):
                    load.releasing(*values)
        with self.assertRaises(ValueError):
            load.releasing(3, 4, 0, 3, 1)
        for goal in (0, 101, False):
            with self.assertRaises(ValueError):
                load.minimum_reviews(10, 4, 1, 2, goal)


if __name__ == '__main__':
    unittest.main()
