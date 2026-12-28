"""Change individual pieces of evidence to make sure the audit fails closed."""
from pathlib import Path
from shutil import copy
import tempfile
import unittest

from verify import verify


class Audit(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ("comments.csv", "issues.csv", "attempts.csv", "final.csv"):
            copy(Path(__file__).with_name(name), self.root)

    def test_buyer_policy(self):
        self.assertEqual(verify(self.root), dict(name=2, account=3, ticket=4, review=6))

    def test_tampering(self):
        for file, before, after in [
            ("attempts", ",reconcile,", ",recovered,"),
            ("attempts", "rolled-back,,", "rolled-back,1,01-C071"),
            ("attempts", ",Annual renewal,", ",Renewal,"),
            ("comments", "RECONCILE", "RECOVERED"),
            ("comments", "22,1,", "22,0,"),
            ("issues", "24,sales,24-C017", "24,sales,24-C071"),
            ("final", "sales#12\n", "sales#11\n"),
            ("final", "01-C017", "01-C071"),
            ("final", "01 Beacon,1,", "01 Beacon,999,"),
        ]:
            with self.subTest(change=before):
                path = self.root / (file + ".csv")
                data = path.read_text()
                self.assertIn(before, data)
                path.write_text(data.replace(before, after, 1))
                with self.assertRaises(ValueError):
                    verify(self.root)
                path.write_text(data)
