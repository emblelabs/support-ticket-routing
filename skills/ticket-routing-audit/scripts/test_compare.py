"""Black-box tests. Run python3 -B test_compare.py alongside compare.py."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().with_name("compare.py")
KEY = "ticket_id,expected\n"
RESULT = "ticket_id,decision\n"
LABEL = "Desk_39-internal"
OTHER = "Unseen_77"
GOOD = "case-A," + LABEL + "\n"
FILES = (KEY + GOOD, RESULT + GOOD, RESULT + GOOD)
STATES = ("correct", "wrong", "review")


class CompareTests(unittest.TestCase):
    def invoke(self, files, review=100, errors=4, *, reject=False):
        with tempfile.TemporaryDirectory() as d:
            for name, body in zip(("key.csv", "baseline.csv", "candidate.csv"), files):
                (Path(d) / name).write_text(body, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "key.csv", "baseline.csv",
                 "candidate.csv", "--max-review", str(review), "--max-errors", str(errors)],
                cwd=d, capture_output=True, text=True, timeout=10, check=False,
            )
        for secret in ("case-A", "case-B", "sample-00", LABEL, OTHER):
            self.assertNotIn(secret, result.stdout + result.stderr)
        if reject:
            self.assertNotEqual(result.returncode, 0)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_paired_transitions(self):
        # Asymmetry detects swapping baseline and candidate or transposing the table.
        counts = ((2, 1, 1), (3, 1, 2), (1, 1, 1))
        labels = (LABEL, OTHER, "REVIEW")
        rows = [(f"sample-{i}{j}_{n}", labels[i], labels[j])
                for i in range(3) for j in range(3) for n in range(counts[i][j])]
        key = KEY + "".join(f"{k},{LABEL}\n" for k, _, _ in rows)
        before = RESULT + "".join(f"{k},{b}\n" for k, b, _ in reversed(rows))
        after = RESULT + "".join(f"{k},{c}\n" for k, _, c in rows[4:] + rows[:4])
        expected = {s: dict(zip(STATES, row)) for s, row in zip(STATES, counts)}
        for review, errors, baseline_ok, candidate_ok in (
            (4, 6, True, True), (3, 6, True, False),
            (4, 3, False, True), (0, 0, False, False),
        ):
            with self.subTest(review=review, errors=errors):
                data = self.invoke((key, before, after), review, errors)
                self.assertEqual(data["tickets"], 13)
                self.assertEqual(data["transitions"], expected)
                for name, totals, within in (
                    ("baseline", [4, 6, 3], baseline_ok),
                    ("candidate", [6, 3, 4], candidate_ok),
                ):
                    self.assertEqual([data[name][s] for s in STATES], totals)
                    self.assertIs(data[name]["within_limits"], within)

    def test_label_boundaries_and_zero_limits(self):
        row = "0," + "D" * 64 + "\n" + "9" * 64 + ",Z\n"
        data = self.invoke((KEY + row, RESULT + row, RESULT + row), 0, 0)
        self.assertEqual(data["tickets"], 2)
        for name in ("baseline", "candidate"):
            self.assertIs(data[name]["within_limits"], True)
            self.assertEqual(data[name]["correct"], 2)

    def test_invalid_tables(self):
        extra = "case-B," + LABEL + "\n"
        for col, header in enumerate((KEY, RESULT, RESULT)):
            for bad in (
                "", header, "ticket_id,wrong_header\n" + GOOD,
                header + GOOD * 2, header + GOOD + extra,
                header + "case-A\n", header + "case-A,desk,extra\n",
                header + 'case-A,"unterminated\n', header + "case-B," + LABEL + "\n",
            ):
                with self.subTest(file=col, contents=bad):
                    files = list(FILES)
                    files[col] = bad
                    self.invoke(files, reject=True)
        self.invoke((KEY + GOOD + extra, RESULT + GOOD, RESULT + GOOD + extra), reject=True)
        self.invoke((KEY + GOOD + extra, RESULT + GOOD + extra, RESULT + GOOD), reject=True)
        self.invoke((KEY + "case-A,REVIEW\n", *FILES[1:]), reject=True)

    def test_invalid_values(self):
        for col, header in enumerate((KEY, RESULT, RESULT)):
            for bad in ("", " ", "=1+1", "+1", "-label", "_id", "x y", "é", "Q" * 65):
                with self.subTest(file=col, value=bad):
                    files = list(FILES)
                    files[col] = header + f"case-A,{bad}\n"
                    self.invoke(files, reject=True)
        for bad in ("", " ", "=2", "-id", "A" * 65, "ß"):
            with self.subTest(bad_id=bad):
                # Match bad IDs in every file so set equality cannot mask bad syntax.
                self.invoke(tuple(body.replace("case-A", bad) for body in FILES), reject=True)

    def test_negative_limits(self):
        self.invoke(FILES, review=-1, reject=True)
        self.invoke(FILES, errors=-1, reject=True)


class LocalChangesTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.folder = Path(scratch.name)
        self.files = ["key.csv", "baseline.csv", "candidate.csv"]
        for name in self.files:
            orig = SCRIPT.parents[1] / "assets" / name
            (self.folder / name).write_bytes(orig.read_bytes())
        self.out = self.folder / "changes.csv"

    def run_tool(self, *options, review=2, errors=1, reject=False):
        run = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *self.files, "--max-review",
             str(review), "--max-errors", str(errors), *options],
            cwd=self.folder, capture_output=True, text=True, timeout=10)
        for secret in ("T02", "T04", "T05", "returns", "setup", "repair", LABEL, OTHER):
            self.assertNotIn(secret, run.stdout + run.stderr)
        if reject:
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, "")
        else:
            self.assertEqual(run.returncode, 0, run.stderr)
        return run

    def read_changes(self):
        with self.out.open(encoding="utf-8", newline="") as f:
            rows = csv.reader(f)
            self.assertEqual(next(rows), ["ticket_id", "expected", "baseline",
                                          "candidate", "baseline_state", "candidate_state"])
            return list(rows)

    def test_shuffled_example_and_private_output(self):
        regular = self.run_tool()
        self.assertEqual(regular.stderr, "")
        self.assertEqual(set(f.name for f in self.folder.iterdir()), set(self.files))
        self.assertEqual(self.run_tool("--changes", self.out.name).stdout, regular.stdout)
        self.assertEqual(self.read_changes(), [
            ["T02", "returns", "returns", "repair", "correct", "wrong"],
            ["T04", "repair", "setup", "repair", "wrong", "correct"],
            ["T05", "returns", "REVIEW", "returns", "review", "correct"],
        ])
        if os.name == "posix":
            self.assertEqual(self.out.stat().st_mode & 0o077, 0)

    def test_different_wrong_queues_and_new_reviews(self):
        cases = ["T04", "T02", "T05", "T06"]
        rows = [("repair", "setup", "returns"), ("returns", "REVIEW", "setup"),
                ("setup", "setup", "REVIEW"), ("setup", "repair", "repair")]
        for index, name in enumerate(self.files):
            data = list(zip(cases, rows))
            if index == 1:
                data.reverse()
            (self.folder / name).write_text((KEY if index == 0 else RESULT)
                + "".join(f"{ticket},{row[index]}\n" for ticket, row in data), encoding="utf-8")
        result = self.run_tool("--changes", self.out.name)
        self.assertEqual(json.loads(result.stdout)["transitions"]["wrong"]["wrong"], 2)
        self.assertEqual(self.read_changes(), [
            ["T04", "repair", "setup", "returns", "wrong", "wrong"],
            ["T02", "returns", "REVIEW", "setup", "review", "wrong"],
            ["T05", "setup", "setup", "REVIEW", "correct", "review"],
        ])

    def test_no_changes_header_only(self):
        (self.folder / "candidate.csv").write_bytes((self.folder / "baseline.csv").read_bytes())
        self.run_tool("--changes", self.out.name)
        self.assertEqual(self.read_changes(), [])

    def test_nonbinding_limits_warn_without_changing_scoring(self):
        result = self.run_tool(review=8, errors=400)
        self.assertIn("max_review", result.stderr)
        self.assertIn("max_errors", result.stderr)
        self.assertTrue(json.loads(result.stdout)["candidate"]["within_limits"])
        single = self.run_tool(review=8, errors=0)
        self.assertIn("max_review", single.stderr)
        self.assertNotIn("max_errors", single.stderr)
        self.assertFalse(json.loads(single.stdout)["candidate"]["within_limits"])

    def test_validation_first(self):
        path = self.folder / "candidate.csv"
        body = path.read_text(encoding="utf-8")
        for bad in (body + "T02,repair\n", body.replace("T02,", "other,"),
                    body.replace("T02,repair", "T02,=SUM(1)")):
            path.write_text(bad, encoding="utf-8")
            self.run_tool("--changes", self.out.name, reject=True)
            self.assertFalse(self.out.exists())

    def test_no_overwrite_or_unsafe_path(self):
        saved = {p: p.read_bytes() for p in self.folder.iterdir()}
        self.out.write_bytes(b"previous")
        for name in ("changes.csv", "key.csv", "./new.csv", "../" + OTHER + ".csv",
                     str(self.folder / (OTHER + ".csv")), ".hidden.csv", "a" * 65 + ".csv",
                     "nul.csv", "other.txt"):
            self.run_tool("--changes", name, reject=True)
        self.assertEqual(self.out.read_bytes(), b"previous")
        for path, value in saved.items():
            self.assertEqual(path.read_bytes(), value)
        self.assertEqual(set(self.folder.iterdir()), set(saved) | {self.out})

    @unittest.skipUnless(os.name == "posix", "POSIX symlink check")
    def test_no_symlink_follow(self):
        target = self.folder / (OTHER + ".csv")
        self.out.symlink_to(target)
        self.run_tool("--changes", self.out.name, reject=True)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
