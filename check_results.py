"""Check the published aggregates from the predictions. Python 3.10+, standard library."""
from collections import Counter
import csv
from decimal import Decimal
from pathlib import Path
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('results')


def read(name):
    with (root / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def ratio(good, total):
    return f'{100 * good / total:.2f}' if total else ''


def verify():
    decisions, results, queues = [read(f + '.csv') for f in ('decisions', 'summary', 'queues')]
    check((len(decisions), len(results), len(queues)) == (6160, 24, 154), 'Unexpected file sizes')
    references = []
    for method in ('closest', 'linear'):
        rows = [r for r in decisions if r['method'] == method]
        check([int(r['test_row']) for r in rows] == list(range(1, 3081)), method)
        references.append([(r['reference'], r['seen_in_training']) for r in rows])
        classes = Counter(r['reference'] for r in rows)
        check(len(classes) == 77 and set(classes.values()) == {40}, 'Test labels')
        check(Counter(r['seen_in_training'] for r in rows) == {'0': 3073, '1': 7}, 'Overlap')
        check(all(r['proposed'] in classes and r['action'] in ('route', 'review') for r in rows), 'Bad proposal')
        for target in ('all', '90', '95', '98'):
            group = [r for r in results if r['method'] == method and r['target_pct'] == target]
            check(len(group) == 3 and len({r['cutoff'] for r in group}) == 1, 'Thresholds')
            splits = {r['split']: r for r in group}
            threshold = splits['calibration']['cutoff']
            for split in ('test', 'test_excluding_overlap'):
                holdout = [r for r in rows if split == 'test' or r['seen_in_training'] == '0']
                kept = [r for r in holdout if threshold and Decimal(r['score']) >= Decimal(threshold)]
                if target == '95':
                    check(kept == [r for r in holdout if r['action'] == 'route'], method)
                good = sum(r['reference'] == r['proposed'] for r in kept)
                n, size = len(kept), len(holdout)
                reported = splits[split]
                check([int(reported[k]) for k in ('total', 'routed', 'matched', 'mismatched', 'review')]
                      == [size, n, good, n-good, size-n], split)
                check([reported['coverage_pct'], reported['match_pct']] == [ratio(n, size), ratio(good, n)], target)
        matrix = [r for r in queues if r['method'] == method]
        check(Counter(r['destination'] for r in matrix) == {k: 1 for k in classes}, 'Destinations')
        for q in matrix:
            k = q['destination']
            assigned = [r for r in rows if r['action'] == 'route' and r['proposed'] == k]
            good = sum(r['reference'] == k for r in assigned)
            review = sum(r['reference'] == k and r['action'] == 'review' for r in rows)
            check([int(q[key]) for key in ('routed_here', 'matched', 'mismatched', 'expected',
                  'routed_elsewhere', 'sent_for_review')] ==
                  [len(assigned), good, len(assigned)-good, classes[k], classes[k]-good-review, review], k)
            check(q['match_pct'] == ratio(good, len(assigned)), k)
        eligible = [r for r in matrix if int(r['routed_here']) >= 20]
        below = sum(100 * int(r['matched']) < 95 * int(r['routed_here']) for r in eligible)
        print(f'{method}: {len(eligible)} destinations with 20 or more automatic assignments, {below} below target.')
    check(references[0] == references[1], 'Inconsistent reference rows')
    print('Checked both methods, 3,080 requests, four settings and all 77 destinations.')


if __name__ == '__main__':
    verify()
