"""Offline cross-check of the branch lab, committed task links and the staff inbox."""
import csv
from html import escape
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(f"Review evidence mismatch for {label}")


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source, strict=True))


def verify(folder):
    original = HERE.parent if folder == HERE else folder
    subprocess.run([sys.executable, "-B", str(HERE.parent / "verify.py"), str(original)], check=True)
    cases = rows(HERE.parent.parent / "branch-check/results.csv")
    saved = rows(original / "saved.csv")
    baseline = {s["request"]: s for s in saved}
    branch_tasks = {s["task"] for s in saved if s["task"]}
    checks = rows(folder / "assignments.csv")
    inbox = rows(folder / "inbox.csv")
    require(len(checks) == len(cases) == 40 and len(inbox) == 7, "row count")
    seen = set()
    for source, record in zip(cases, checks):
        key = source["case"]
        before = baseline[key]
        review_id = record["review_task"]
        require(record["request"] == key and record["route"] == before["route"], key)
        require(record["branch_task"] == before["task"], key)
        branch = bool(before["task"])
        require(all(record[f] == ("t" if branch else "f")
                    for f in ("branch_selected", "priced", "reply_saved")), key)
        if before["route"] != "REVIEW":
            require(not review_id and record["owner"] == before["assignee"], key)
            continue
        require(record["owner"] == "support-review" and review_id.isdecimal() and int(review_id) > 0
                and review_id not in branch_tasks and review_id not in seen, key)
        seen.add(review_id)
        require(dict(activity=review_id, login="support-review", owner="Rina Tan",
                     category="Branch review", summary=f"Normal priority · PL20 {key}", sku="PL20",
                     note=f'<p>{source["language"]} · {escape(source["message"])}</p>') in inbox, key)
    require(len(seen) == 7, "assigned holds")
    require(rows(folder / "visibility.csv") == [
        dict(login=login, review_readable="7", branch_readable="27")
        for login in ("support-review", "desk-JYA", "desk-IND")
    ], "readable activities on the shared product")
    print("All three test accounts can read all 34 activities on the shared product.")
    print("40 cases reconciled. 27 branch tasks intact, 6 clarification requests unchanged.")
    print("7 distinct holds visible to Rina Tan. No branch, quote or reply saved on any hold.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE)
