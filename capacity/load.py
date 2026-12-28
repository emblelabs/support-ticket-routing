"""A fixed review budget and a queue that cannot see future arrivals. Standard Python 3.10+."""

from fractions import Fraction
from math import comb
from random import Random


def whole(name, value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be a whole number from 0 to {maximum}.")
    return value


def releasing(flagged, wrong_inside, wrong_outside, slots, limit):
    """Exact mean and chance of <= limit automatic disagreements. Fixed batch, random order."""
    whole("Flagged", flagged, 10000)
    whole("Disagreements inside review", wrong_inside, flagged)
    whole("Disagreements outside review", wrong_outside, 1000000)
    whole("Slots", slots, 1000000)
    whole("Limit", limit, 1000000)
    # With a uniform order the overflow is a simple random subset of the flagged cases.
    overflow = max(0, flagged - slots)
    mean = wrong_outside + Fraction(overflow * wrong_inside, flagged or 1)
    low = max(0, overflow - (flagged - wrong_inside))
    high = min(overflow, wrong_inside)
    spare = limit - wrong_outside
    if spare < low:
        return mean, Fraction(0)
    if spare >= high:
        return mean, Fraction(1)
    # Count subsets with exactly k disagreements, starting at the smallest feasible k.
    count = comb(wrong_inside, low) * comb(flagged - wrong_inside, overflow - low)
    good = count
    for k in range(low, spare):
        count = (count * (wrong_inside - k) * (overflow - k)
                 // ((k + 1) * (flagged - wrong_inside - overflow + k + 1)))
        good += count
    return mean, Fraction(good, comb(flagged, overflow))


def minimum_reviews(flagged, wrong_inside, wrong_outside, limit, goal=95):
    """First slot count meeting the probability floor. None means no feasible capacity."""
    whole("Goal", goal, 100)
    if goal == 0:
        raise ValueError("Choose a goal from 1 to 100 percent.")
    def passes(n):
        return releasing(flagged, wrong_inside, wrong_outside, n, limit)[1] >= Fraction(goal, 100)
    if not passes(flagged):
        return None
    low, high = 0, flagged
    while low < high:
        middle = (low + high) // 2
        if passes(middle):
            high = middle
        else:
            low = middle + 1
    return low


def decisions(arrivals, slots, cutoff):
    """Choose without seeing future tickets or reference labels."""
    whole("Slots", slots, 1000000)
    for position, (ticket, margin) in enumerate(arrivals, 1):
        if margin >= cutoff:
            action = "automatic"
        elif slots:
            action = "review"
            slots -= 1
        else:
            action = "overflow"
        yield position, ticket, action


def queue(rows, slots=600, seed=42):
    # The action field in the original CSV uses the 95% setting. Recompute at 98%.
    cutoff = 0.582596
    order = sorted(rows)
    Random(seed).shuffle(order)
    stream = ((i, float(rows[i]["score"])) for i in order)
    counts = {key: 0 for key in ("automatic", "review", "overflow")}
    wrong = dict(counts)
    trace = []
    for position, ticket, action in decisions(stream, slots, cutoff):
        row = rows[ticket]
        mismatch = row["proposed"] != row["reference"]
        counts[action] += 1
        wrong[action] += mismatch
        if action == "overflow":
            trace.append((position, ticket, row["proposed"], row["reference"]))
    return counts, wrong, trace


def percent(chance):
    if chance == 0 or chance == 1:
        return f"{100 * int(chance)}%"
    if chance < Fraction(1, 100000000):
        return "<0.000001%"
    if chance > Fraction(999999, 1000000):
        return ">99.9999%"
    return f"{float(chance) * 100:.6f}".rstrip("0").rstrip(".") + "%"


def report(rows, slots=600, seed=42, limit=50):
    counts, wrong, trace = queue(rows, slots, seed)
    flagged = counts["review"] + counts["overflow"]
    inside = wrong["review"] + wrong["overflow"]
    outside = wrong["automatic"]
    auto = counts["automatic"]
    n = len(trace)
    mean, chance = releasing(flagged, inside, outside, slots, limit)
    need = minimum_reviews(flagged, inside, outside, limit)
    print(f"Flagged {flagged} | Assigned to staff {counts['review']} | Overflow {n}")
    print(f"Wait     {auto} automatic, {outside} disagreements, {n} waiting")
    print(f"Release  {auto+n} automatic, {outside+wrong['overflow']} disagreements, 0 waiting")
    if trace:
        print("First overflow (arrival, row, proposal, reference)", trace[0])
        first = next((x for x in trace if x[2] != x[3]), None)
        print("First overflow disagreement", first)
    print(f"Mean automatic disagreements with immediate release across random arrival orders: {float(mean):.2f}")
    print(f"Chance of at most {limit} in random order: {percent(chance)}")
    print("Slots for at least a 95% chance:", need if need is not None else "unattainable")
    return trace


if __name__ == "__main__":
    import argparse
    import csv
    from hashlib import sha256
    from pathlib import Path
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slots", type=int, default=600)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--csv", action="store_true", help="Write only overflow rows to standard output")
    args = parser.parse_args()
    data = (Path(__file__).resolve().parents[1] / "results/decisions.csv").read_bytes()
    if sha256(data).hexdigest() != "ef0678f86e6e764149e213f32696298109ac7407fcb6eaa8d9c3ca7dc8f0e67a":
        raise SystemExit("Restore the published results/decisions.csv before running.")
    rows = {int(r["test_row"]): r for r in csv.DictReader(data.decode().splitlines())
            if r["method"] == "linear"}
    try:
        whole("Limit", args.limit, 1000000)
        if args.csv:
            trace = queue(rows, args.slots, args.seed)[2]
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["arrival", "test_row", "proposed", "reference"])
            writer.writerows(trace)
        else:
            report(rows, args.slots, args.seed, args.limit)
    except ValueError as error:
        parser.error(str(error))
