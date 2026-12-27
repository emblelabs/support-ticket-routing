"""Offline tests for the sampling calculator. Run python3 -B -m unittest test_audit."""
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import json
import unittest

import audit


class SampleTest(unittest.TestCase):
    def test_exhaustive_draws(self):
        # Label the first m items as mismatches. List every unordered sample.
        for n in range(1, 10):
            for m in range(n + 1):
                probabilities = []
                for k in range(n + 1):
                    sets = list(combinations(range(n), k))
                    hits = sum(any(i < m for i in sample) for sample in sets)
                    probabilities.append(Fraction(hits, len(sets)))
                    self.assertEqual(audit.detect(n, m, k), probabilities[-1])
                for target in (Fraction(1, 5), Fraction(2, 3), Fraction(19, 20), 1):
                    expected = next((i for i, p in enumerate(probabilities) if p >= target), None)
                    self.assertEqual(audit.minimum_sample(n, m, target), expected)

    def test_benchmark(self):
        for n, expected in ((2702, 153), (2709, 154)):
            self.assertEqual(audit.minimum_sample(n, 109), 72)
            self.assertEqual(audit.minimum_sample(n, 51), expected)
            self.assertLess(audit.detect(n, 109, 71), Fraction(19, 20))
            self.assertGreaterEqual(audit.detect(n, 109, 72), Fraction(19, 20))
        self.assertAlmostEqual(float(1 - audit.detect(2702, 109, 20)), 0.43757586701576)

    def test_remaining_checks_and_lost_cards(self):
        source = Path(__file__).resolve().parent.parent / "results" / "decisions.csv"
        pool = [r for r in audit.routing_rows(source.read_bytes())
                if r["action"] == "route" and r["seen_in_training"] == "0"]
        lost = {int(r["test_row"]) for r in pool
                if r["reference"] == "lost_or_stolen_card" and r["proposed"] != r["reference"]}
        self.assertEqual(lost, {468, 477})
        n = len(pool)
        first = audit.detect(n, 109, 20)
        full = audit.detect(n, 109, 29)
        extra = audit.detect(n - 20, 109, 9)
        self.assertEqual(first + (1 - first) * extra, full)
        self.assertEqual(f"{float(extra):.2%}", "31.20%")
        self.assertEqual(f"{float(audit.detect(n, len(lost), 29)):.2%}", "2.14%")

    def test_limits(self):
        self.assertEqual(audit.minimum_sample(100, 1, 0.95), 95)
        self.assertEqual(audit.minimum_sample(100, 1, 1), 100)
        self.assertEqual(audit.minimum_sample(100, 100), 1)
        self.assertIsNone(audit.minimum_sample(100, 0))
        self.assertEqual(audit.detect(42, 0, 42), 0)
        for case in ((0, 0, 0), (1, 2, 1), (3, -1, 1), (4, 1, 5), (2, 1, -1),
                     (4.5, 3, 2), (True, 1, 1), (4, 2, 1.5)):
            with self.assertRaises(ValueError):
                audit.detect(*case)
        for target in (0, -1, 1.2, True, float("nan")):
            with self.assertRaises(ValueError):
                audit.minimum_sample(5, 2, target)

    def test_integrity_and_filter(self):
        with self.assertRaises(ValueError):
            audit.routing_rows(b"changed")
        rows = [
            dict(action="route", seen_in_training="1", reference="A", proposed="A"),
            dict(action="route", seen_in_training="0", reference="B", proposed="A"),
            dict(action="review", seen_in_training="0", reference="A", proposed="B"),
        ]
        self.assertEqual(audit.counts(rows, exclude_overlap=False), (2, 1, 1))
        self.assertEqual(audit.counts(rows, exclude_overlap=True), (1, 1, 1))

    def test_notebook_matches_source(self):
        root = Path(__file__).parent
        if not (root / "sample-size.ipynb").exists():
            self.skipTest("Notebook not installed alongside this module")
        cells = json.loads((root / "sample-size.ipynb").read_text(encoding="utf-8"))["cells"]
        code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
        original = (root / "audit.py").read_text(encoding="utf-8")
        for part in original[original.index("from fractions"):].split('if __name__ ==')[0].split("\n\n\nimport csv"):
            self.assertIn(part.strip(), code)


if __name__ == "__main__":
    unittest.main()
