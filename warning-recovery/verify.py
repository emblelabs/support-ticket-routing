"""Audit the five saved exports offline. No application code or services required."""
import argparse
from collections import Counter
import csv
from itertools import product
from pathlib import Path
import re


RULES = ("mark-first", "post-first", "match-text", "match-key", "repair")
CASES = ("clean", "before", "after", "annotated", "shortened")
PHASES = ("first", "retry", "again")
HEADERS = {
    "tasks": "ticket rule scenario activity approved current",
    "final": "opportunity account display_name activity summary",
    "steps": "ticket phase worker_exit checkpoint",
    "events": "ticket phase operation comment_id",
    "views": "ticket phase viewer current comment_id body",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(base, name):
    with (Path(base) / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        rows = csv.DictReader(f, strict=True)
        require(rows.fieldnames == HEADERS[name].split(), f"Check the columns in {name}.csv")
        values = list(rows)
    require(all(None not in r and None not in r.values() for r in values),
            f"Check the row lengths in {name}.csv")
    return values


def unique_id(key, seen, label):
    require(re.fullmatch("[1-9][0-9]*", key) and key not in seen, label + " has a missing or reused ID")
    seen.add(key)


def operations(rule, case):
    """Expected accepted changes by phase. No worker should write on the final retry."""
    first = [] if case == "before" else ["post"]
    if case in ("annotated", "shortened"):
        first.append("annotate" if case == "annotated" else "strip")
    retry = []
    if rule != "mark-first" and case != "clean":
        if case == "before" or rule == "post-first" or (rule == "match-text" and len(first) == 2):
            retry = ["post"]
        elif rule == "repair" and case == "shortened":
            retry = ["restore"]
    return first, retry, []


def verify(base):
    tasks, final, steps, events, views = (read(base, k) for k in HEADERS)
    require(len(tasks) == 25 and len(final) == 50, "Expected 25 tickets and 50 opportunities")
    for rows in (steps, events, views):
        require(all(r["phase"] in PHASES and r["ticket"] in {str(i) for i in range(1, 26)}
                    for r in rows), "Unknown ticket or recovery phase")
    opportunities, activities, comments = set(), set(), set()
    by_account = {r["account"]: r for r in final}
    for r in final:
        unique_id(r["opportunity"], opportunities, "Opportunity")
    scores = {rule: Counter() for rule in RULES}
    for n, (rule, case) in enumerate(product(RULES, CASES), 1):
        tag = f"Ticket {n} ({rule}, {case})"
        task = tasks[n - 1]
        approved, current = f"{n:02}-C071", f"{n:02}-C017"
        activity = task["activity"]
        unique_id(activity, activities, tag + " activity")
        require(task == dict(ticket=str(n), rule=rule, scenario=case, activity=activity,
                             approved=approved, current=current), tag + " has the wrong correction or policy")
        for account, label, ident, summary in (
            (current, "North", "", ""),
            (approved, "South", activity, f"Review renewal price / sales#{n}"),
        ):
            row = by_account.get(account)
            require(row and row["display_name"] == f"{n:02} Beacon {label}" and
                    row["activity"] == ident and row["summary"] == summary,
                    tag + " does not match the saved CRM records")

        key = f"Correction sales#{n}/v2"
        message = f"{key}\nReview activity {activity} on {approved} before contacting {current}."
        annotated = message + "\nAssigned to Sales."
        saved = {}
        writes = Counter()
        log = [r for r in events if r["ticket"] == str(n)]
        plan = operations(rule, case)
        require([(r["phase"], r["operation"]) for r in log] ==
                [(p, op) for p, ops in zip(PHASES, plan) for op in ops], tag + " has unexpected writes")
        for phase in PHASES:
            context = f"{tag}, {phase}"
            status = 0 if phase != "first" or case == "clean" else (71 if case == "before" else 72)
            done = status == 0 or rule == "mark-first"
            step = [r for r in steps if r["ticket"] == str(n) and r["phase"] == phase]
            require([(r["worker_exit"], r["checkpoint"]) for r in step] == [(str(status), str(int(done)))],
                    context + " has a missing or incorrect worker result")
            for r in log:
                if r["phase"] != phase:
                    continue
                cid, op = r["comment_id"], r["operation"]
                writes[op] += 1
                if op == "post":
                    unique_id(cid, comments, context + " comment")
                    saved[cid] = message
                else:
                    require(saved.get(cid) == (key if op == "restore" else message),
                            context + " edited the wrong comment")
                    saved[cid] = {"annotate": annotated, "strip": key, "restore": message}[op]
            seen = [r for r in views if r["ticket"] == str(n) and r["phase"] == phase]
            require(all(r["viewer"] == "sales-viewer" and r["current"] == current for r in seen),
                    context + " has the wrong reader or account")
            visible = {r["comment_id"]: r["body"] for r in seen}
            require(len(seen) == len(visible) and visible == (saved or {"": ""}),
                    context + " does not show the expected comment IDs and text")

        complete = sum(body in (message, annotated) for body in visible.values())
        posts = writes["post"]
        score = scores[rule]
        score.update(tickets=1, posts=posts, complete=complete, restored=writes["restore"],
                     one_post=int(posts == 1), one_complete=int(complete == 1))
        if posts != 1:
            score["missing" if not posts else "duplicate"] += 1
        elif complete != 1:
            score["incomplete"] += 1
        else:
            score["passed"] += 1
            score["single_write"] += int(not writes["restore"])
    return scores


def report(scores):
    for name, s in [*scores.items(), ("total", sum(scores.values(), Counter()))]:
        print(f"{name}: {s['passed']}/{s['tickets']} passed, {s['single_write']} with one connector write, "
              f"{s['posts']} posts, {s['restored']} restored, {s['complete']} complete, "
              f"{s['missing']} missing, {s['duplicate']} duplicate, {s['incomplete']} incomplete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    try:
        report(verify(parser.parse_args().directory))
    except (OSError, csv.Error, ValueError) as error:
        parser.exit(1, f"Verification failed. {error}\n")
