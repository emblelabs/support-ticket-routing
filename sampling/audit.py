"""Plan a simple random inspection without replacement. Python 3.10+, standard library.

Run python3 -B audit.py [path/to/results/decisions.csv] to verify the published case.
Without a path, read only the pinned public CSV. No writing or uploading.

Emble Labs added predictions and routing decisions to the original BANKING77 labels.
Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić (2020).
https://arxiv.org/abs/2003.04807
https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data
https://creativecommons.org/licenses/by/4.0/
"""
from fractions import Fraction
from math import comb


def check_counts(total, mismatches):
    if type(total) is not int or total < 1:
        raise ValueError("Use a positive whole number of automatic assignments.")
    if type(mismatches) is not int or not 0 <= mismatches <= total:
        raise ValueError("Use a whole number of disagreements between zero and the batch size.")


def detect(total, mismatches, checks):
    """Exact probability the sample includes at least one disagreement."""
    check_counts(total, mismatches)
    if type(checks) is not int or not 0 <= checks <= total:
        raise ValueError("Checks must be a whole number between zero and the batch size.")
    if checks > total - mismatches:
        return Fraction(1)
    # Count samples with no disagreements, using the smaller side of the same ratio.
    a, b = sorted((checks, mismatches))
    return 1 - Fraction(comb(total - b, a), comb(total, a))


def minimum_sample(total, mismatches, target=Fraction(95, 100)):
    """Smallest number meeting a probability target, or None if unattainable."""
    check_counts(total, mismatches)
    goal = Fraction(str(target))
    if not 0 < goal <= 1:
        raise ValueError("Enter a probability above zero and at most one.")
    if mismatches == 0:
        return None
    lo, hi = 0, 1
    while detect(total, mismatches, hi) < goal:
        lo, hi = hi, min(2 * hi, total - mismatches + 1)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if detect(total, mismatches, mid) >= goal:
            hi = mid
        else:
            lo = mid
    return hi


import csv
import hashlib
import io
from urllib.request import urlopen

REVISION = "76de229da4d77c1dc6c1c713faa48d7f800c351a"
URL = f"https://raw.githubusercontent.com/emblelabs/support-ticket-routing/{REVISION}/results/decisions.csv"
DIGEST = "ef0678f86e6e764149e213f32696298109ac7407fcb6eaa8d9c3ca7dc8f0e67a"


def read_release():
    with urlopen(URL, timeout=25) as response:
        return response.read(1_000_000)


def routing_rows(data):
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("The CSV differs from the published release. Check its source.")
    rows = csv.DictReader(io.StringIO(data.decode("utf-8")))
    return [r for r in rows if r["method"] == "linear"]


def counts(rows, *, exclude_overlap):
    batch = [r for r in rows if not exclude_overlap or r["seen_in_training"] == "0"]
    routed = [r for r in batch if r["action"] == "route"]
    mismatches = sum(r["reference"] != r["proposed"] for r in routed)
    return len(routed), mismatches, len(batch) - len(routed)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    data = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else read_release()
    rows = routing_rows(data)
    for exclude in (False, True):
        n, m, review = counts(rows, exclude_overlap=exclude)
        print("Excluding text overlap" if exclude else "Full test split")
        print(f"{n} automatic assignments, {m} mismatches, {review} sent to staff")
        for k in (20, 29, 71, 72):
            print(f"{k} checks, {float(1 - detect(n, m, k)):.4%} chance to miss every mismatch")
        print("Checks for at least 95% chance of finding one")
        for amount in (m, 51):
            print(f"{amount} assumed mismatches, {minimum_sample(n, amount)} checks")
