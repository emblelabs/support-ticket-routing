import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copyfile
import unittest
from verify import check


class Trial(unittest.TestCase):
    def test_snapshot(self):
        check(Path('.'))

    def test_reject_changes(self):
        # Row numbers include the CSV header.
        for name, n, col, value in [
            ('accounts', 3, 'original_id_rows', '1'), ('accounts', 7, 'task_owner', 'early'),
            ('accounts', 9, 'open', '1'), ('accounts', 10, 'task_id', '1'),
            ('accounts', 14, 'outbound', '1'), ('accounts', 5, 'task_id', '1'),
            ('incoming', 5, 'assigned_to_viewer', '1'), ('incoming', 21, 'feedback_matches', '0'),
            ('incoming', 25, 'open', '1'), ('incoming', 31, 'open_id', ''),
            ('forms', 3, 'lead_id', '1'), ('forms', 2, 'view_mode', 'list')]:
            with self.subTest(file=name, row=n), TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for file in ('accounts.csv', 'incoming.csv', 'forms.csv'):
                    copyfile(file, folder/file)
                p = folder/(name+'.csv')
                with p.open(newline='') as src:
                    data = list(csv.reader(src))
                data[n-1][data[0].index(col)] = value
                with p.open('w', newline='') as out:
                    csv.writer(out).writerows(data)
                with self.assertRaisesRegex(ValueError, name):
                    check(folder)
