"""Mutate disposable copies of the published trial, leaving the original intact."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify import verify


class SnapshotChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for name in ("inputs", "reviews", "saved", "queue"):
            path = Path(__file__).with_name(name + ".csv")
            (self.folder / path.name).write_bytes(path.read_bytes())

    def edit(self, name, change):
        path = self.folder / (name + ".csv")
        with path.open(newline="", encoding="utf-8") as f:
            data = list(csv.reader(f))
        change(data)
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(data)

    def reject(self, name, change):
        self.edit(name, change)
        with self.assertRaises(ValueError):
            verify(self.folder)

    def test_saved_result(self):
        self.assertEqual(verify(self.folder), [
            "Verified 26 saved task observations and 13 queue entries.",
            "Distance incorrectly closed C. The final queue held D, E.",
            "Review had no incorrect closures. The final queue held C, D, E.",
        ])

    def test_other_database_ids(self):
        def renumber(data):
            for row in data[1:]:
                row[3] = str(int(row[3]) + 100)
                if len(row) > 4 and row[4]:
                    row[4] = str(int(row[4]) + 100)
        for name in ("saved", "queue"):
            self.edit(name, renumber)
        self.test_saved_result()

    def test_changed_site(self):
        self.reject("inputs", lambda rows: rows[3].__setitem__(2, "10"))

    def test_no_late_decision(self):
        self.reject("reviews", lambda rows: rows.pop())

    def test_duplicate_snapshot_with_same_row_count(self):
        self.reject("saved", lambda rows: rows.__setitem__(2, rows[1]))

    def test_wrong_columns(self):
        self.reject("saved", lambda rows: rows[0].reverse())

    def test_incomplete_row(self):
        self.reject("queue", lambda rows: rows[-1].pop())

    def test_missing_task(self):
        self.reject("saved", lambda rows: rows.pop())

    def test_duplicate_dispatch(self):
        self.reject("queue", lambda rows: rows.append(rows[1]))

    def test_missing_dispatch(self):
        self.reject("queue", lambda rows: rows.pop())

    def test_unexpected_stage(self):
        self.reject("saved", lambda rows: rows.append(["review", "new", "A", "1", "", "1_done"]))

    def test_swapped_queue_ids(self):
        def swap(rows):
            one, two = rows[1:3]
            one[3], two[3] = two[3], one[3]
        self.reject("queue", swap)

    def test_changed_task_id_in_both_exports(self):
        def move(rows):
            find(rows, "review", "later", "C")[3] = "87654321"
        self.edit("saved", move)
        self.reject("queue", move)

    def test_sign_linked_in_error(self):
        def link_sign(rows):
            find(rows, "distance", "before", "D")[4] = find(rows, "distance", "before", "A")[3]
        self.reject("saved", link_sign)

    def test_already_closed_task_reused(self):
        def reuse(rows):
            find(rows, "review", "later", "E")[3] = find(rows, "review", "before", "A")[3]
        self.reject("saved", reuse)

    def test_repair_missing_from_both_exports(self):
        def close(rows):
            find(rows, "review", "closed", "C")[5] = "1_done"
        self.edit("saved", close)
        self.reject("queue", lambda rows: rows.remove(find(rows, "review", "closed", "C")))

    def test_linked_report_still_open(self):
        def reopen(rows):
            find(rows, "review", "closed", "B")[5] = "01_in_progress"
        self.reject("saved", reopen)


def find(rows, policy, stage, report):
    return next(row for row in rows if row[:3] == [policy, stage, report])


if __name__ == "__main__":
    unittest.main()
