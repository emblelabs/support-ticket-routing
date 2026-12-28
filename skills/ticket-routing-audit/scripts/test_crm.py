"""Offline tests for the standalone CRM exercise."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DIR = Path(__file__).resolve().parent
TICKET = (DIR.parent/'assets/crm-ticket.csv').read_text(encoding='utf8')
PASS = TICKET.replace('corrected,1,0,complete','corrected,0,0,review').replace('moved,0,1,complete','moved,0,1,reconcile')


class CRMTests(unittest.TestCase):
    def run_file(self, text, *, reject=False):
        with tempfile.TemporaryDirectory(dir=DIR) as tmp:
            path = Path(tmp)/'private-label.csv'
            path.write_bytes(text if isinstance(text, bytes) else text.encode('utf8'))
            p = subprocess.run([sys.executable, '-B', str(DIR/'crm.py'), str(path)],
                               capture_output=True, text=True, timeout=10)
        for token in ('private-label', 'sensitive', 'corrected', 'Traceback'):
            self.assertNotIn(token, p.stderr+p.stdout)
        if reject:
            self.assertNotEqual(0, p.returncode)
            self.assertEqual('', p.stdout)
            return
        self.assertEqual(0, p.returncode, p.stderr)
        return json.loads(p.stdout)

    def test_ticket_rule(self):
        self.assertEqual(self.run_file(TICKET), dict(cases=6, passed=4, failed=2,
                         wrong_account_counts=1, wrong_responses=2, missed_reviews=1,
                         missed_reconciliations=1))

    def test_perfect_shuffled_and_zero_tasks(self):
        head, *body = PASS.splitlines()
        self.assertEqual(self.run_file('\n'.join([head]+body[::-1]))['passed'],6)

    def test_flags_are_distinct_even_when_counts_match(self):
        trial = PASS.replace(',review',',reconcile').replace('moved,0,1,reconcile','moved,0,1,review')
        self.assertEqual(self.run_file(trial), dict(cases=6, passed=4, failed=2, wrong_account_counts=0,
                         wrong_responses=2, missed_reviews=1, missed_reconciliations=1))

    def test_duplicate_writes_and_other_response(self):
        trial = PASS.replace('lost,0,1,complete','lost,0,2,other')
        data = self.run_file(trial)
        self.assertEqual((data['wrong_account_counts'],data['wrong_responses'],data['failed']), (1,1,1))

    def test_bad_trial_returns_no_score(self):
        blank = (DIR.parent/'assets/crm-blank.csv').read_text(encoding='utf8')
        for body in (blank, PASS.replace('tasks_a','extra'), PASS.replace('names','sensitive'),
                     PASS.replace('note','names'), PASS.split('moved,')[0], PASS+'\n',
                     PASS.replace(',review',',review,sensitive'), PASS.replace(',review',','),
                     PASS.replace(',review',',sensitive'), PASS+'"'+'sensitive',
                     PASS.encode('utf8')+b'\xff', 'x'*4097):
            self.run_file(body,reject=True)

    def test_unknown_or_malformed_counts(self):
        for bad in ('', '01', '-1', '1.0', ' 1', '1000', '０', '=sensitive', 'unknown'):
            self.run_file(PASS.replace('corrected,0,0',f'corrected,{bad},0'),reject=True)


if __name__ == '__main__':
    unittest.main()
