"""Recompute the two directions for every queue from the published decisions.csv."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import csv
import sys


def verify(decisions, desks):
    if sha256(decisions.read_bytes()).hexdigest() != "ef0678f86e6e764149e213f32696298109ac7407fcb6eaa8d9c3ca7dc8f0e67a":
        raise ValueError("Use the original Emble Labs BANKING77 decisions.csv")
    with decisions.open(encoding="utf8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["method"] == "linear"]
    counts = {r["reference"]: Counter() for r in rows}
    for r in rows:
        source, destination = counts[r["reference"]], counts[r["proposed"]]
        source["reference"] += 1
        if r["action"] == "review":
            source["held"] += 1
        else:
            destination["arrivals"] += 1
            if source is destination:
                source["matched"] += 1
            else:
                source["outbound"] += 1
                destination["inbound"] += 1
    keys = ["reference", "held", "arrivals", "matched", "inbound", "outbound"]
    expected = [[k] + [str(counts[k][f]) for f in keys] for k in sorted(counts)]
    with desks.open(encoding="utf8", newline="") as handle:
        if list(csv.reader(handle)) != [["queue", *keys]] + expected:
            raise ValueError("The desk file differs from the routing records")
    hidden = [c for c in counts.values() if c["arrivals"] and not c["inbound"] and c["outbound"]]
    return len(hidden), sum(c["arrivals"] for c in hidden), sum(c["outbound"] for c in hidden)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Use python3 -B verify.py path/to/decisions.csv path/to/desks.csv")
    n, incoming, outgoing = verify(*map(Path, sys.argv[1:]))
    print(f"{n} queues with {incoming} matching arrivals and {outgoing} requests routed elsewhere.")
