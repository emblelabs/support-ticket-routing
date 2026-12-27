"""Check synthetic supplier packets, saved outcomes and reporting offline."""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import csv
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import score_supplier as s


class SupplierTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sheet = self.root / 'responses.csv'

    def command(self, *args):
        out, err = StringIO(), StringIO()
        with patch.object(sys, 'argv', ['score_supplier.py', *map(str, args)]), \
                redirect_stdout(out), redirect_stderr(err):
            s.main()
        return out.getvalue(), err.getvalue()

    def test_packet_has_three_public_inputs_only(self):
        path = self.root / 'supplier.zip'
        self.command('prepare', path)
        with ZipFile(path) as z:
            self.assertCountEqual(z.namelist(), ['supplier.md', 'messages.csv', 'responses.csv'])
            for name in ('messages.csv', 'supplier.md'):
                self.assertEqual(z.read(name).decode(), (s.ROOT / name).read_text(encoding='utf8'))
            self.sheet.write_bytes(z.read('responses.csv'))
        self.assertEqual(self.sheet.read_text().splitlines(),
                         ['case,outcome'] + [f'C{i:02d},' for i in range(1, 41)])
        rows, ignored = s.evaluate(self.sheet)
        self.assertEqual((len(rows), ignored), (56, 0))
        self.assertEqual({r['result'] for r in rows}, {'UNKNOWN'})
        with self.assertRaises(FileExistsError):
            s.prepare(path)

    def test_complete_synthetic_return_and_readback(self):
        with self.sheet.open('w', encoding='utf-8-sig', newline='') as out:
            writer = csv.writer(out)
            writer.writerow(['case', 'outcome'])
            for row in reversed(s.reference()):
                writer.writerow([row['case'], row['expected'].replace('ASK', 'HOLD')])
        dest = self.root / 'review.csv'
        standard, summary = self.command('score', self.sheet, '--out', dest)
        self.assertFalse(standard)
        self.assertIn('HELD 8', summary)
        self.assertIn('CORRECT 16', summary)
        saved = dest.read_text()
        self.assertEqual(self.command('score', self.sheet), (saved, summary))
        rows = list(csv.DictReader(StringIO(saved)))
        self.assertEqual(Counter((r['group'], r['result']) for r in rows),
                         {('named', 'CORRECT'): 32, ('pair', 'CORRECT'): 16, ('unresolved', 'HELD'): 8})
        members = [c for r in rows if r['group'] == 'pair' for c in r['cases'].split(' / ')]
        self.assertCountEqual(members, [r['cases'] for r in rows if r['group'] == 'named'])
        with self.assertRaises(SystemExit):
            self.command('score', self.sheet, '--out', dest)
        self.assertEqual(dest.read_text(), saved)

    def test_pair_priority_and_no_inferred_holds(self):
        self.sheet.write_text('case,outcome\nC01,Taman Indah\nC08,Taman Jaya\nC11,HOLD\nC12,ASK\n')
        rows, _ = s.evaluate(self.sheet)
        result = {r['cases']: r['result'] for r in rows}
        self.assertEqual([result[k] for k in ('C01', 'C26', 'C01 / C26', 'C08', 'C11', 'C12')],
                         ['WRONG', 'UNKNOWN', 'WRONG', 'WRONG', 'HELD', 'UNKNOWN'])
        for other, expected in [('HOLD', 'HELD'), ('Taman Jaya', 'HELD'), ('', 'UNKNOWN')]:
            self.sheet.write_text(f'case,outcome\nC01,HOLD\nC26,{other}\n')
            rows, _ = s.evaluate(self.sheet)
            self.assertEqual(next(r['result'] for r in rows if r['cases'] == 'C01 / C26'), expected)

    def test_duplicates_extra_columns_and_untrusted_cells(self):
        self.sheet.write_text('case,outcome\nC01,Taman Jaya\nC01,Taman Jaya\nC02,=bad\n'
                              'C03,HOLD,extra\n+bad,HOLD\nC26,private data\n')
        data, summary = self.command('score', self.sheet)
        self.assertIn('Ignored 1', summary)
        for text in ('bad', 'extra', 'private data'):
            self.assertNotIn(text, data + summary)
        self.assertEqual({r['result'] for r in csv.DictReader(StringIO(data))}, {'UNKNOWN'})

    def test_malformed_input_fails_without_a_report(self):
        for payload in (b'wrong,header\n', b'case,outcome\nC01,"unfinished', b'\xff'):
            self.sheet.write_bytes(payload)
            dest = self.root / 'never.csv'
            with self.assertRaises(SystemExit) as caught:
                self.command('score', self.sheet, '--out', dest)
            self.assertEqual(caught.exception.code, 2)
            self.assertFalse(dest.exists())


if __name__ == '__main__':
    unittest.main()
