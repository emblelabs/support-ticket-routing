"""Verify saved rows and submitted offers, independent of which worker won."""
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import get_ident
from unittest.mock import patch
import unittest

import handoff as h


class InboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = defaultdict(list)
        for row in h.simulate():
            cls.log[row['scenario'], row['policy'], row['origin']].append(row)

    def test_fresh_ticket_for_every_run(self):
        ids = set()
        for (scenario, policy, origin), rows in self.log.items():
            ids.add(rows[0]['request_id'])
            self.assertEqual(len({r['request_id'] for r in rows}), 1)
            self.assertEqual({r['item'] for r in rows}, {'Waterproof plasters, 20 per pack'})
            opened, moved = rows[:2]
            self.assertEqual((opened['branch'], opened['revision'], opened['owner']), (origin, 1, None))
            self.assertIn(moved['branch'], ('Taman Jaya', 'Taman Indah'))
            self.assertNotEqual(moved['branch'], origin)
            self.assertEqual((moved['revision'], moved['owner']), (2, None))
        self.assertEqual(len(ids), 18)

    def test_stale_offer_matrix(self):
        # In the second column the original desk has become current again.
        for guard, one_move, two_moves in [
            ('ticket', 1, 1), ('ticket+branch', 0, 1), ('ticket+branch+revision', 0, 0)
        ]:
            for start in ('Taman Jaya', 'Taman Indah'):
                for case, success in [('switch', one_move), ('switch-back', two_moves)]:
                    rows = self.log[case, guard, start]
                    last = rows[-1]
                    self.assertEqual(last['action'], 'late-claim')
                    self.assertEqual((last['submitted_branch'], last['submitted_revision']), (start, 1))
                    self.assertEqual((last['branch'], last['revision']),
                                     (start, 3) if case == 'switch-back' else (rows[1]['branch'], 2))
                    self.assertEqual(last['changed'], success)
                    self.assertEqual((last['owner'], last['claimed_at_branch'], last['claimed_revision']),
                                     ('A', start, 1) if success else (None, None, None))

    def test_race_and_retries(self):
        for (case, guard, origin), rows in self.log.items():
            if case != 'race':
                continue
            opened, moved, a, b, claim_retry, delivery_retry = rows
            self.assertEqual([r['action'] for r in rows],
                             ['open', 'correct', 'race', 'race', 'retry-claim', 'retry-open'])
            self.assertEqual([a['worker'], b['worker']], ['A', 'B'])
            self.assertCountEqual([a['changed'], b['changed']], [1, 0])
            winner = a if a['changed'] else b
            for row in (a, b, claim_retry, delivery_retry):
                self.assertEqual((row['branch'], row['revision']), (moved['branch'], 2))
                self.assertEqual((row['owner'], row['claimed_at_branch'], row['claimed_revision']),
                                 (winner['worker'], moved['branch'], 2))
            self.assertEqual((claim_retry['worker'], delivery_retry['submitted_branch']),
                             (winner['worker'], opened['branch']))
            self.assertEqual((claim_retry['changed'], delivery_retry['changed']), (0, 0))

    def test_separate_connections_and_saved_winner(self):
        called = {}
        claim = h.claim

        def record(db, request, policy, branch, revision, worker):
            called[worker] = get_ident(), id(db)
            return claim(db, request, policy, branch, revision, worker)

        with TemporaryDirectory() as folder:
            path = Path(folder) / "inbox.db"
            with closing(h.connect(path)) as db:
                db.execute(h.SCHEMA)
                h.submit(db, 'request', 'Taman Jaya')
            with patch.object(h, 'claim', record):
                claims = h.race(path, 'request', 'ticket+branch+revision')
            self.assertNotEqual(called['A'][0], called['B'][0])
            self.assertNotEqual(called['A'][1], called['B'][1])
            with closing(h.connect(path)) as db:
                self.assertEqual([c[0] for c in claims if c[3]], [h.read(db, 'request')['owner']])

    def test_same_revision_wrong_branch_and_independent_tickets(self):
        with closing(h.connect(':memory:')) as db:
            db.execute(h.SCHEMA)
            for request in ('one', 'two'):
                h.submit(db, request, 'Taman Jaya')
            guard = 'ticket+branch+revision'
            self.assertEqual(h.claim(db, 'one', guard, 'Taman Indah', 1, 'A'), 0)
            self.assertEqual(h.claim(db, 'one', guard, 'Taman Jaya', 1, 'B'), 1)
            self.assertEqual(h.redirect(db, 'one', 1, 'Taman Indah'), 0)
            self.assertEqual(h.read(db, 'one')['owner'], 'B')
            self.assertIsNone(h.read(db, 'two')['owner'])


if __name__ == '__main__':
    unittest.main()
