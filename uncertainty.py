"""Post hoc check conditional on observed queue sizes and total mismatches."""
import csv
from math import comb
from pathlib import Path

with Path(__file__).with_name('results').joinpath('queues.csv').open(encoding='utf-8') as f:
    queues = [q for q in csv.DictReader(f) if q['method'] == 'linear']

n = [int(q['routed_here']) for q in queues]
errors = [int(q['mismatched']) for q in queues]
total, wrong = sum(n), sum(errors)


def below_chance(size):
    # Under uniform allocation, all subsets of this size have equal weight.
    return sum(comb(wrong, k) * comb(total - wrong, size-k)
               for k in range(size//20 + 1, min(size, wrong) + 1)) / comb(total, size)


print('Destinations below 95%:', sum(20*w > size for size, w in zip(n, errors)))
print('One fewer mismatch would reach 95%:', sum(20*(w-1) <= size < 20*w for size, w in zip(n, errors)))
print('Expected count under uniform allocation:', round(sum(map(below_chance, n)), 2))
