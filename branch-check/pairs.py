"""Print matched English/Malay intents and the corresponding Odoo activity IDs."""
from pathlib import Path
import csv
import sys

HERE = Path(__file__).resolve().parent
DESKS = ("Taman Indah", "Taman Jaya")


def read(folder, name):
    with (folder / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source, strict=True))


def match():
    records = read(HERE.parent / "stock-check/review", "assignments.csv")
    by_id = {r["request"]: r for r in records}
    if len(records) != 40 or len(by_id) != 40:
        raise ValueError("Expected one record per request")
    pairs = {}
    for r in read(HERE, "results.csv"):
        case = r["case"]
        link = by_id.pop(case)
        if r["agreement"] != link["route"]:
            raise ValueError("Decision differs from Odoo record " + case)
        first = min(DESKS, key=r["message"].index)
        key = (r["theme"], r["expected"], r["intended_position"], first)
        pair = pairs.setdefault(key, {})
        lang = r["language"]
        if lang in pair or lang not in ("en", "ms"):
            raise ValueError("Check languages for " + case)
        pair[lang] = (case, r["agreement"], link["branch_task"], link["review_task"])
    if by_id or len(pairs) != 20 or any(len(pair) != 2 for pair in pairs.values()):
        raise ValueError("Expected 20 complete pairs")
    return pairs


if __name__ == "__main__":
    table = csv.writer(sys.stdout, lineterminator="\n")
    fields = ["case", "decision", "branch_task", "review_task"]
    table.writerow(["theme", "expected", "position", "first_mentioned"] +
                   [lang + "_" + field for lang in ("en", "ms") for field in fields])
    for key, values in sorted(match().items()):
        table.writerow([*key, *values["en"], *values["ms"]])
