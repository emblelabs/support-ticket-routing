import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import handover as h


def read(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class TestHandover(unittest.TestCase):
    def test_both_accounts_and_all_tasks(self):
        queue, _, _ = h.rebuild()
        tasks = read(h.SOURCE / "tasks.csv")
        crm = {r["account"]: r for r in read(h.SOURCE / "final.csv")}
        self.assertEqual(len(queue), 25)
        self.assertEqual([r["ticket"] for r in queue], [r["ticket"] for r in tasks])
        for row, task in zip(queue, tasks):
            self.assertEqual(row["action"], "Hold for Sales review")
            self.assertEqual(row["named_owner"], "unknown")
            self.assertEqual(row["activity"], task["activity"])
            for key in ("approved", "current"):
                account = crm[task[key]]
                self.assertEqual(row[key], task[key])
                self.assertEqual(row[key + "_opportunity"], account["opportunity"])
                self.assertEqual(account["activity"], task["activity"] if key == "approved" else "")

    def test_original_multiline_comments_and_empty_observation(self):
        queue, seen, _ = h.rebuild()
        original = [r for r in read(h.SOURCE / "views.csv") if r["phase"] == "again"]
        self.assertEqual(seen, original)
        self.assertEqual(len(seen), 30)
        self.assertEqual([r["ticket"] for r in seen if not r["comment_id"]], ["2"])
        pairs = [(q["ticket"], cid) for q in queue for cid in q["comment_ids"].split("|") if cid]
        self.assertEqual(len(pairs), 29)
        self.assertCountEqual(pairs, [(r["ticket"], r["comment_id"]) for r in original if r["comment_id"]])

    def test_annotation_and_restore_match_history(self):
        queue, _, _ = h.rebuild()
        for key, operation in (("note_ids", "annotate"), ("restored_ids", "restore")):
            self.assertCountEqual([(r["ticket"], r[key]) for r in queue if r[key]],
                                  [(r["ticket"], r["comment_id"]) for r in read(h.SOURCE / "events.csv")
                                   if r["operation"] == operation])

    def test_loss_from_keeping_one_comment(self):
        queue, _, shortcut = h.rebuild()
        self.assertEqual(h.compare(queue, shortcut), (["2"], ["8", "9", "10", "14", "15"], ["9", "14"]))
        self.assertEqual(len(shortcut), 24)
        self.assertEqual([r["ticket"] for r in shortcut if "Assigned to Sales." in r["body"]], ["4", "19", "24"])

    def test_reject_changed_or_mixed_sources(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in h.DIGESTS:
                p = folder / (name + ".csv")
                p.write_bytes((h.SOURCE / p.name).read_bytes())
            for p in folder.glob("*.csv"):
                source = (h.SOURCE / p.name).read_bytes()
                p.write_bytes(source[:-8])
                with self.assertRaisesRegex(ValueError, p.stem):
                    h.rebuild(folder)
                p.write_bytes(source)

    def test_export_rebuild_and_refuse_to_overwrite(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "output"
            cmd = [sys.executable, "-I", "-B", str(h.HERE / "handover.py"), "--out", str(dest)]
            subprocess.run(cmd, check=True, capture_output=True)
            for name in ("hold-queue.csv", "final-view.csv"):
                self.assertEqual(read(dest / name), read(h.HERE / name))
            marker = dest / "hold-queue.csv"
            marker.write_bytes(b"existing work")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(marker.read_bytes(), b"existing work")
