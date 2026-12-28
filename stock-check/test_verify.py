import csv
import io
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from shutil import copy
from verify import HERE, rows, verify


class StockCheck(unittest.TestCase):
    def test_files(self):
        with redirect_stdout(io.StringIO()):
            verify(HERE)

    def test_corruptions(self):
        changes = [
            ("saved", 3, "price_myr", "12"),
            ("saved", 3, "assignee", "desk-JYA"),
            ("saved", 3, "reply", "Wrong branch"),
            ("saved", 32, "free", "0"),
            ("saved", 41, "price_myr", "12"),
            ("saved", 42, "free", "0"),
            ("after", 1, "reserved", "0"),
            ("before", 0, "currency", "USD"),
            ("desks", 1, "question", ""),
            ("desks", 2, "sku", "PL21"),
            ("attempts", -1, "task_id", "999"),
            ("attempts", -4, "tasks", "1"),
        ]
        for source, index, key, value in changes:
            with self.subTest(source=source, index=index, key=key), tempfile.TemporaryDirectory() as tmp:
                for original in HERE.glob("*.csv"):
                    copy(original, tmp)
                file = Path(tmp) / (source + ".csv")
                data = rows(file)
                self.assertNotEqual(data[index][key], value)
                data[index][key] = value
                with file.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=data[0].keys())
                    writer.writeheader()
                    writer.writerows(data)
                with self.assertRaises(ValueError):
                    verify(Path(tmp))
