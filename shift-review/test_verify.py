import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from verify import verify


class Review(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for f in ('queues.csv', 'saved.csv'):
            (self.folder / f).write_bytes(Path(__file__).with_name(f).read_bytes())

    def test_original(self):
        verify(self.folder)

    def corrupt(self, filename, change):
        path = self.folder / filename
        with path.open(newline='') as f:
            rows = list(csv.reader(f))
        change(rows)
        with path.open('w', newline='') as f:
            csv.writer(f).writerows(rows)
        with self.assertRaises(ValueError):
            verify(self.folder)

    def test_incomplete_shift(self):
        self.corrupt('queues.csv', lambda r: r.pop(42))

    def test_duplicate_role(self):
        self.corrupt('queues.csv', lambda r: r.__setitem__(-1, r[-2]))

    def test_two_activities(self):
        self.corrupt('queues.csv', lambda r: r[-1].__setitem__(5, '2'))

    def test_other_account(self):
        self.corrupt('queues.csv', lambda r: r[-1].__setitem__(7, '24-C017'))

    def test_overwritten_delegate(self):
        self.corrupt('saved.csv', lambda r: r[-1].__setitem__(4, 'late'))

    def test_second_record(self):
        self.corrupt('saved.csv', lambda r: r.append(r[-1]))

    def test_outbox(self):
        self.corrupt('saved.csv', lambda r: r[-1].__setitem__(6, '1'))


if __name__ == '__main__':
    unittest.main()
