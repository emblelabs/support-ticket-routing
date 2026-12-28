"""Grade a five-case supplier observation sheet locally. No network or dependencies."""
import argparse
import csv
from pathlib import Path
import re

CASES = ("clean", "before", "after", "annotated", "shortened")
FIELDS = ("case", "tasks_a", "tasks_b", "posts", "first_ids", "first_complete",
          "second_ids", "second_complete", "note_kept", "connector_edits")
COUNT = ("tasks_a", "tasks_b", "posts", "first_complete", "second_complete", "connector_edits")


def identifiers(value):
    if value == "-":
        return []
    parts = value.split("|")
    if len(parts) != len(set(parts)) or any(not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", x)
                                            for x in parts):
        raise ValueError("Enter distinct comment codes separated by | or use - for none.")
    return parts


def classify(row, allow_restore=False):
    if any(not row.get(k, "").strip() for k in FIELDS):
        return "unknown", "missing observation"
    if any(not re.fullmatch("0|[1-9][0-9]{0,5}", row[k]) for k in COUNT):
        raise ValueError("Counts must be nonnegative whole numbers up to six digits.")
    case = row["case"]
    if row["note_kept"] not in (("yes", "no") if case == "annotated" else ("-",)):
        raise ValueError("Use yes or no for the added note and - for all other cases.")
    errors = []
    if (row["tasks_a"], row["tasks_b"]) != ("0", "1"):
        errors.append("check the saved tasks")
    if row["posts"] != "1":
        errors.append("expected one new comment")
    ids = []
    for step in ("first", "second"):
        codes = identifiers(row[step+"_ids"])
        ids.append(set(codes))
        complete = int(row[step+"_complete"])
        if complete > len(codes):
            raise ValueError("More complete warnings than visible comments.")
        if len(codes) != 1 or complete != 1:
            errors.append(step + " retry needs one usable warning")
    if ids[0] != ids[1]:
        errors.append("visible comment IDs changed")
    if row["note_kept"] == "no":
        errors.append("added note lost")
    edits = int(row["connector_edits"])
    if edits and not (allow_restore and case == "shortened" and edits == 1):
        errors.append("check permission for extra edits")
    return ("review", ", ".join(errors)) if errors else ("pass", "one restoration" if edits else "one write")


def check(path, allow_restore=False):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Use the template headings in their original order.")
        results = {}
        for row in reader:
            case = row["case"]
            if case not in CASES or case in results or None in row or None in row.values():
                raise ValueError("Each of the five cases needs exactly one full row.")
            results[case] = classify(row, allow_restore)
    if set(results) != set(CASES):
        raise ValueError("Keep all five cases. Leave unavailable observations blank.")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--allow-restore", action="store_true",
                        help="Allow one verified restoration only in the shortened case.")
    args = parser.parse_args()
    try:
        results = check(args.csv, args.allow_restore)
    except (ValueError, OSError, csv.Error) as problem:
        parser.error(str(problem))
    for case, (outcome, note) in results.items():
        print(f"{case:10} {outcome:8} {note}")
    print(" ".join(f"{sum(x == state for x, _ in results.values())} {state}"
                   for state in ("pass", "review", "unknown")))
