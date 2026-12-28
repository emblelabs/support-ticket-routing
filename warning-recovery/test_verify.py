"""Offline regression checks. Mutations apply to temporary copies only."""
from collections import Counter
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify import HEADERS, read, verify


ROOT = Path(__file__).resolve().parent


class RecoveryTests(unittest.TestCase):
    def test_five_policies(self):
        scores = verify(ROOT)
        expected = {"mark-first": 3, "post-first": 2, "match-text": 3, "match-key": 4, "repair": 5}
        self.assertEqual({k: s["passed"] for k, s in scores.items()}, expected)
        self.assertEqual(scores["repair"]["single_write"], 4)
        self.assertEqual(sum(scores.values(), Counter()), Counter(
            tickets=25, posts=29, complete=25, restored=1, one_post=19, one_complete=19,
            missing=1, duplicate=5, incomplete=2, passed=17, single_write=16))

    def reject(self, name, change):
        with TemporaryDirectory() as d:
            for table, header in HEADERS.items():
                rows = read(ROOT, table)
                if table == name:
                    change(rows)
                with (Path(d) / (table + ".csv")).open("w", encoding="utf-8", newline="") as f:
                    out = csv.DictWriter(f, fieldnames=header.split())
                    out.writeheader()
                    out.writerows(rows)
            with self.assertRaises(ValueError):
                verify(d)

    def test_crm_and_ticket_identity(self):
        self.reject("tasks", lambda rs: rs[0].update(rule="repair"))
        self.reject("tasks", lambda rs: rs[1].update(activity=rs[0]["activity"]))
        self.reject("tasks", lambda rs: rs[0].update(current=rs[0]["approved"]))
        self.reject("final", lambda rs: rs[0].update(activity="777"))
        self.reject("final", lambda rs: rs[1].update(summary="Another task"))
        self.reject("final", lambda rs: rs[1].update(opportunity=rs[0]["opportunity"]))

    def test_worker_and_checkpoint(self):
        self.reject("steps", lambda rs: rs.pop())
        self.reject("steps", lambda rs: rs.append(rs[0]))
        self.reject("steps", lambda rs: rs[1].update(worker_exit="0"))
        self.reject("steps", lambda rs: rs[1].update(checkpoint="0"))

    def test_comment_writes(self):
        self.reject("events", lambda rs: rs[1].update(comment_id=rs[0]["comment_id"]))
        self.reject("events", lambda rs: rs[0].update(phase="again"))
        self.reject("events", lambda rs: rs[0].update(ticket="26"))
        self.reject("events", lambda rs: next(r for r in rs if r["operation"] == "restore")
                    .update(operation="post"))
        self.reject("events", lambda rs: next(r for r in rs if r["operation"] == "strip")
                    .update(comment_id=rs[0]["comment_id"]))

    def test_reader_and_content(self):
        self.reject("views", lambda rs: rs[0].update(viewer="owner"))
        self.reject("views", lambda rs: rs[0].update(current="01-C071"))
        self.reject("views", lambda rs: rs.remove(next(r for r in rs if not r["comment_id"])))
        self.reject("views", lambda rs: rs.append(rs[0]))
        self.reject("views", lambda rs: next(r for r in rs if "Assigned" in r["body"])
                    .update(body="Missing assignment"))
        self.reject("views", lambda rs: next(r for r in rs if r["phase"] == "again")
                    .update(comment_id="888"))
        self.reject("views", lambda rs: rs[-1].update(body=rs[-1]["body"].splitlines()[0]))


if __name__ == "__main__":
    unittest.main()
