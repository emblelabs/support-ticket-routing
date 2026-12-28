import csv
from pathlib import Path
import unittest
from score import check, classify

ROOT = Path(__file__).resolve().parent


class BuyerReview(unittest.TestCase):
    def setUp(self):
        with (ROOT / "example.csv").open(encoding="utf8", newline="") as f:
            self.rows = {row["case"]: row for row in csv.DictReader(f)}

    def test_real_export(self):
        self.assertEqual({key for key, row in check(ROOT / "example.csv").items()
                          if row[0] != "pass"}, {"shortened"})
        self.assertEqual({s for s, _ in check(ROOT / "example.csv", True).values()}, {"pass"})
        self.assertEqual({s for s, _ in check(ROOT / "blank.csv").values()}, {"unknown"})

    def test_preconditions(self):
        for change in (dict(tasks_a="1"), dict(tasks_b="0"), dict(posts="2"),
                       dict(first_ids="17|22"), dict(first_complete="0"), dict(second_ids="77"),
                       dict(second_ids="-", second_complete="0"), dict(connector_edits="1")):
            self.assertEqual(classify(dict(self.rows["clean"], **change), True)[0], "review")
        self.assertEqual(classify(dict(self.rows["annotated"], note_kept="no"))[0], "review")
        self.assertEqual(classify(dict(self.rows["shortened"], connector_edits="2"), True)[0], "review")
        self.assertEqual(classify(dict(self.rows["before"], first_ids=""))[0], "unknown")

    def test_impossible(self):
        for change in (dict(first_complete="2"), dict(posts="-1"), dict(second_ids="1|1"),
                       dict(first_ids="=cmd"), dict(note_kept="yes")):
            with self.assertRaises(ValueError):
                classify(dict(self.rows["clean"], **change))
