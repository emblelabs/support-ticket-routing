"""Rebuild the Emble Labs fictional support queue from four saved lab exports."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "warning-recovery"
DIGESTS = {
    "tasks": "378d170d01573d8f273acf34208b4ea3f668025cad4d0a5eb01c9ab1aa0c7997",
    "final": "29fa63a2b1c54771a3967b9d3f3b99d1fc6146378554d0f2e310b9708404c843",
    "views": "07d47dcd492e6fad3405b83b2512c6e13f5f186096617bbe471246b2ad370452",
    "events": "cef2e166c7e9a50690b4bce8d641c9346ced7be7028258858ab4baed4dca0e64",
}


def load(folder, name):
    text = (folder / (name + ".csv")).read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != DIGESTS[name]:
        raise ValueError(f"Unexpected {name}.csv. Use the original warning-recovery exports.")
    return list(csv.DictReader(StringIO(text)))


def export(rows):
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def ids(rows):
    return "|".join(row["comment_id"] for row in rows if row["comment_id"])


def rebuild(folder=SOURCE):
    tasks = load(folder, "tasks")
    crm = {row["account"]: row for row in load(folder, "final")}
    events = load(folder, "events")
    seen = [row for row in load(folder, "views") if row["phase"] == "again"]
    queue, shortcut = [], []
    for task in tasks:
        ticket = task["ticket"]
        approved, current = crm[task["approved"]], crm[task["current"]]
        comments = [r for r in seen if r["ticket"] == ticket and r["comment_id"]]
        if comments:
            shortcut.append(max(comments, key=lambda r: int(r["comment_id"])))
        notes = [r for r in comments if "Assigned to Sales." in r["body"].splitlines()]
        restored = [r for r in events if r["ticket"] == ticket and r["operation"] == "restore"]
        queue.append(dict(ticket=ticket, action="Hold for Sales review", named_owner="unknown",
                          activity=approved["activity"], approved=approved["account"],
                          approved_opportunity=approved["opportunity"], current=current["account"],
                          current_opportunity=current["opportunity"], comment_ids=ids(comments),
                          note_ids=ids(notes), restored_ids=ids(restored)))
    return queue, seen, shortcut


def compare(queue, shortcut):
    kept = {r["ticket"]: r["comment_id"] for r in shortcut}
    missing = [q["ticket"] for q in queue if q["ticket"] not in kept]
    hidden = [q["ticket"] for q in queue if "|" in q["comment_ids"]]
    lost = [q["ticket"] for q in queue if q["note_ids"] and q["note_ids"] != kept.get(q["ticket"])]
    return missing, hidden, lost


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Create a new folder instead of checking saved CSVs")
    dest = parser.parse_args().out
    queue, seen, shortcut = rebuild()
    outputs = {"hold-queue.csv": export(queue), "final-view.csv": export(seen)}
    if dest:
        dest.mkdir(parents=True, exist_ok=False)
    for name, text in outputs.items():
        if dest:
            (dest / name).write_bytes(text.encode())
        elif (HERE / name).read_text(encoding="utf-8") != text:
            raise ValueError(f"Unexpected contents in {name}")
    print(f"{len(queue)} holds, {len(seen)} final rows, {sum(bool(r['comment_id']) for r in seen)} comments")
    missing, hidden, lost = compare(queue, shortcut)
    print(f"Largest nonempty comment ID per ticket keeps {len(shortcut)} rows")
    print("Missing tickets:", *missing)
    print("Multiple comments hidden on:", *hidden)
    print("Notes lost on:", *lost)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
