"""Check the published routing run offline. No model, calendar or stock system."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import unittest

import route

ROOT = Path(__file__).resolve().parent
J, I, HOLD = 'Taman Jaya', 'Taman Indah', 'ASK'
# Independent AI reading of the shopper messages in case order, before seeing the key.
READING = 'JIIIJJJ?II' '???JJI?III' 'JIJIIJIIJJ' '?JJJ?JI?IJ'
MAP = {'original': {'A': J, 'B': I, HOLD: HOLD},
       'reversed': {'A': I, 'B': J, HOLD: HOLD}}


def table(name):
    with (ROOT / name).open(encoding='utf8', newline='') as stream:
        return list(csv.DictReader(stream))


class RoutingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = table('key.csv')
        cls.raw = (ROOT / 'observations.jsonl').read_text(encoding='utf8').splitlines()
        cls.rows = table('results.csv')

    def test_inputs_and_labels(self):
        for line in (ROOT / 'freeze.sha256').read_text().splitlines():
            digest, name = line.split()
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(table('messages.csv'), [
            dict(case=k['case'], message=k['message']) for k in self.key])
        self.assertEqual([k['expected'] for k in self.key],
                         [dict(J=J, I=I).get(c, HOLD) for c in READING])
        self.assertEqual([k['case'] for k in self.key], [f'C{i:02}' for i in range(1, 41)])
        for lang in ('en', 'ms'):
            block = [k for k in self.key if k['language'] == lang]
            self.assertEqual(Counter(k['expected'] for k in block), {J: 8, I: 8, HOLD: 4})
            self.assertEqual(Counter(k['theme'] for k in block if k['expected'] == HOLD),
                             {'neither': 2, 'undecided': 2})
            for k in block:
                self.assertEqual([k['message'].count(x) for x in (J, I)], [1, 1])
                names = sorted([J, I], key=k['message'].index)
                self.assertEqual(k['intended_position'],
                                 {names[0]: 'first', names[1]: 'last', HOLD: 'neither'}[k['expected']])

    def test_decode_and_compare_exports(self):
        saved = {}
        for line in self.raw:
            r = json.loads(line)
            key = r['case'], r['order']
            self.assertNotIn(key, saved)
            self.assertEqual(r['status'], 'stop')
            fields = json.loads(r['output'], object_pairs_hook=list)
            self.assertEqual([k for k, v in fields], ['choice'])
            saved[key] = MAP[r['order']][fields[0][1]]
        self.assertEqual(len(saved), 80)
        expected = []
        for k in self.key:
            a, b = (saved[k['case'], order] for order in ('original', 'reversed'))
            last = I if k['message'].index(J) < k['message'].index(I) else J
            expected.append(dict(k, original=a, reversed=b, last_named=last,
                                 agreement=a if a == b else 'REVIEW'))
        self.assertEqual(self.rows, expected)
        self.assertEqual(list(route.evaluate(reversed(self.raw))), expected)

    def test_counts_and_both_mention_orders(self):
        summary = json.loads((ROOT / 'summary.json').read_text(encoding='utf8'))
        self.assertEqual(list(route.measures(self.rows)), summary)
        self.assertEqual([r['rule'] for r in summary], ['last_named', 'original', 'reversed', 'agreement'])
        for counts in summary:
            rule = counts['rule']
            decisions, pairs = Counter(), Counter()
            for r in self.rows:
                dest, goal = r[rule], r['expected']
                if goal == HOLD:
                    decisions['unresolved_assigned' if dest in (I, J) else 'unresolved_held'] += 1
                elif dest == goal:
                    decisions['correct'] += 1
                    pairs[r['language'], r['theme'], goal, r['intended_position']] += 1
                else:
                    decisions['wrong' if dest in (I, J) else 'withheld'] += 1
            for field in ('correct', 'wrong', 'withheld', 'unresolved_assigned', 'unresolved_held'):
                self.assertEqual(counts[field], decisions[field])
            self.assertEqual(counts['unknown'], 0)
            self.assertEqual(counts['pairs_correct'], sum(
                position == 'first' and pairs[lang, theme, goal, 'last'] == 1
                for lang, theme, goal, position in pairs))
        conflicts = [r for r in self.rows if r['agreement'] == 'REVIEW']
        self.assertEqual([r['case'] for r in conflicts], 'C13 C15 C30 C32 C33 C35 C39'.split())
        self.assertEqual(Counter(r['intended_position'] for r in conflicts), {'last': 5, 'neither': 2})
        self.assertTrue(all((r['original'], r['reversed']) == (I, J) for r in conflicts))

    def test_reject_unexpected_and_repeated_cases(self):
        first = json.loads(self.raw[0])
        for extra in (first, dict(first, case='C41'), dict(first, order='other')):
            with self.assertRaises(ValueError):
                list(route.evaluate(self.raw + [json.dumps(extra)]))

    def test_malformed_or_missing_is_unknown(self):
        first = json.loads(self.raw[0])
        self.assertEqual(first['case'], 'C01')
        for output in ('', 'null', '{"choice":["A"]}', '{"choice":"A","extra":1}', '{"choice":"C"}'):
            self.assertEqual(route.decode(dict(first, output=output)), 'UNKNOWN')
        self.assertEqual(route.decode(dict(first, status='length')), 'UNKNOWN')
        incomplete = list(route.evaluate(self.raw[1:]))
        self.assertEqual(incomplete[0]['agreement'], 'UNKNOWN')
        result = list(route.measures(incomplete))[-1]
        self.assertEqual((result['unknown'], result['withheld'], result['correct']), (1, 6, 26))

    def test_consistent_wrong_branch_is_still_wrong(self):
        replies = [json.dumps(dict(case='C01', order=order, status='stop',
                                   output=json.dumps({'choice': choice})))
                   for order, choice in [('original', 'B'), ('reversed', 'A')]]
        rows = list(route.evaluate(replies))
        self.assertEqual(rows[0]['agreement'], I)
        counts = list(route.measures(rows))[-1]
        self.assertEqual((counts['wrong'], counts['unknown'], counts['pairs_correct']), (1, 39, 0))


if __name__ == '__main__':
    unittest.main()
