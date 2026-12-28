"""Check the saved five-report Odoo exercise offline. No live system is contacted."""
import argparse
import csv
from pathlib import Path
import re

REPORTS = [
    ("A", "0", "0", "pothole"),
    ("B", "5", "10", "pothole"),
    ("C", "10", "75", "pothole"),
    ("D", "15", "8", "sign"),
    ("E", "40", "0", "pothole"),
]
REVIEWS = [("B", "same"), ("C", "separate"), ("E", "separate")]
# Independent answer key for this fixture. The distance run reproduces a mistake.
LINKED_TO_A = {"distance": "BC", "review": "B"}
STAGES = {"before": "ABCD", "closed": "ABCD", "later": "ABCDE"}
OPEN, DONE = "01_in_progress", "1_done"


def rows(folder, name, columns):
    path = folder / name
    if not path.is_file() or path.stat().st_size > 65536:
        raise ValueError(f"{name} missing or too large for this exercise")
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != columns.split(","):
            raise ValueError(f"{name} has unexpected columns")
        return [tuple(row) for row in reader]


def records(folder, name, columns):
    result = {}
    for i, row in enumerate(rows(folder, name, columns), 2):
        if len(row) != len(columns.split(",")) or not re.fullmatch(r"[1-9][0-9]*", row[3]):
            raise ValueError(f"{name} row {i} needs all fields and a positive task ID")
        key = row[:3]
        if key in result:
            raise ValueError(f"{name} repeats a report at row {i}")
        result[key] = row[3:]
    return result


def verify(folder):
    if rows(folder, "inputs.csv", "report,minute,feet,category") != REPORTS:
        raise ValueError("inputs.csv does not match the five reports")
    if rows(folder, "reviews.csv", "report,decision") != REVIEWS:
        raise ValueError("reviews.csv does not match the three decisions")
    saved = records(folder, "saved.csv", "policy,stage,report,task_id,parent_id,state")
    queue = records(folder, "queue.csv", "policy,stage,report,task_id")
    expected = {(p, s, r) for p in LINKED_TO_A for s, reports in STAGES.items() for r in reports}
    if saved.keys() != expected:
        raise ValueError("saved.csv is missing a snapshot or includes an unexpected report")

    dispatch = {}
    messages = []
    for policy, children in LINKED_TO_A.items():
        # Database IDs may vary across runs. The original four must stay intact.
        ids = {r: saved[policy, "before", r][0] for r in "ABCD"}
        ids["E"] = saved[policy, "later", "E"][0]
        if len(set(ids.values())) != len(ids):
            raise ValueError(f"{policy} reused a task ID")
        for stage, reports in STAGES.items():
            for report in reports:
                key = (policy, stage, report)
                parent = ids["A"] if report in children else ""
                done = stage != "before" and report in "A" + children
                if saved[key] != (ids[report], parent, DONE if done else OPEN):
                    raise ValueError(f"Check {policy} {stage} report {report} ID, parent and state")
                if not parent and not done:
                    dispatch[key] = (ids[report],)
        # Only A and B refer to the completed repair. Check the actual saved states.
        wrong = [r for r in "CD" if saved[policy, "closed", r][2] == DONE]
        pending = [r for r in "ABCDE" if (policy, "later", r) in queue]
        result = f"incorrectly closed {', '.join(wrong)}" if wrong else "had no incorrect closures"
        messages.append(f"{policy.capitalize()} {result}. The final queue held {', '.join(pending)}.")
    if queue != dispatch:
        raise ValueError("queue.csv must contain exactly the open root tasks with their original IDs")
    return [f"Verified {len(saved)} saved task observations and {len(queue)} queue entries.", *messages]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        print(*verify(args.folder), sep="\n")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Check failed. {exc}\n")
