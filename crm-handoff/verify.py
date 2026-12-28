"""Offline audit. No Odoo, tracker, network or third-party packages needed."""
import csv
from pathlib import Path
import sys

RULES = ["name", "account", "ticket", "review"]
CASES = ["names", "rollback", "note", "corrected", "lost", "moved"]
# Single-attempt acknowledgments, local failure and lost replies are different events.
INITIAL = ["posted", "rolled-back", "rolled-back", "rolled-back", "reply-withheld", "reply-withheld"]


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(base, name):
    with (base / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(base):
    issues = read(base, "issues.csv")
    rows = read(base, "attempts.csv")
    final = read(base, "final.csv")
    comments = read(base, "comments.csv")
    require(len(comments) == 24, "Expected all 24 comment checks")
    require(len(issues) == 24 and len(rows) == 44, "Expected 24 issues and 44 attempts")
    pos, ids, opportunities, accounts = 0, set(), set(), set()
    scores = {r: [] for r in RULES}
    for n, issue in enumerate(issues, 1):
        rule, i = RULES[(n-1)//6], (n-1) % 6
        case, prefix = CASES[i], f"{n:02}"
        a, b = prefix + "-C017", prefix + "-C071"
        tag = f"sales#{n} {rule}/{case}"
        sql = [r for r in final if r["account"] in (a, b)]
        for account, label in [(a, " North"), (b, " South")]:
            name = prefix + " Beacon" + ("" if case == "names" else label)
            found = [r for r in sql if r["account"] == account]
            keys = {r["opportunity"] for r in found}
            require(len(keys) == 1 and not keys & opportunities and all(x.isdigit() for x in keys),
                    tag + " missing or reused opportunity")
            opportunities.update(keys)
            accounts.add(account)
            require(all(r["display_name"] == name for r in found), tag + " company mismatch")
            require(len(found) == 1 or all(r["activity"] for r in found), tag + " empty join")
        for r in sql:
            if r["activity"]:
                require(r["activity"].isdigit() and r["activity"] not in ids and
                        r["summary"] == f"Review renewal price / sales#{n}", tag + " activity mismatch")
                ids.add(r["activity"])
            else:
                require(not r["summary"], tag + " task without ID")
        saved = []
        for step in range(1, 2 if i == 0 else 3):
            row = rows[pos]
            pos += 1
            changed = step == 2 and i in (3, 5)
            account = a if changed else b
            note = "Annual renewal" if step == 2 and i == 2 else "Renewal"
            display = next(r["display_name"] for r in sql if r["account"] == account)
            identity = dict(ticket=str(n), account=account, display=display, note=note)
            fields = dict(**identity, rule=rule, scenario=case, approved=b, attempt=str(step))
            require(all(row[k] == v for k, v in fields.items()), tag + " input mismatch")
            if step == 1:
                outcome = INITIAL[i]
            elif changed and rule == "review":
                outcome = "reconcile" if saved else "review"
            elif rule in ("ticket", "review") and saved:
                outcome = "recovered"
            else:
                outcome = "posted"
            require(row["result"] == outcome, tag + " status mismatch")
            if outcome in ("posted", "reply-withheld"):
                saved.append(a if i == 0 and rule == "name" else account)
            require(row["saved_accounts"] == "|".join(saved), tag + " wrong transaction readback")
            actual = sorted((int(r["activity"]), r["account"]) for r in sql if r["activity"])
            require(row["saved_ids"] == "|".join(str(key) for key, ref in actual[:len(saved)]),
                    tag + " task ID changed")
        require(issue == dict(**identity, queue="sales"), tag + " Gitea mismatch")
        require([ref for key, ref in actual] == saved, tag + " SQL mismatch")
        # Apply one buyer policy to all connectors, independently of which rule ran.
        expected = [] if case == "corrected" else [b]
        response = {"corrected": ["review"], "moved": ["reconcile"]}.get(case, ["posted", "recovered"])
        message = ""
        if row["result"] == "review":
            message = f"REVIEW - Approved {b}, now {a}. No task saved. Get new approval before creating one."
        if row["result"] == "reconcile":
            message = (f"RECONCILE - Approved {b}, now {a}. Keep activity {actual[0][0]} on {b}. "
                       "Check both accounts before acting.")
        require(comments[n-1] == dict(ticket=str(n), count=str(int(bool(message))), message=message),
                tag + " Gitea comment mismatch")
        scores[rule].append(saved == expected and row["result"] in response)
    require({r["account"] for r in final} == accounts, "Unexpected CRM account")
    require(len(ids) == 27 and len(opportunities) == 48, "Unexpected durable totals")
    return {rule: sum(checks) for rule, checks in scores.items()}


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent)
    print("24 tickets, 44 attempts, 48 opportunities, 27 saved activities")
    for rule, passed in result.items():
        print(f"{rule}: {passed}/6")
