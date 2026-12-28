"""Check reported decisions against the frozen route and two separate Odoo reads."""
import csv
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def check(ok, context):
    if not ok:
        raise ValueError(f"Unexpected record: {context}")


def rows(path):
    with path.open(newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f, strict=True))
    check(all(None not in row and None not in row.values() for row in data), path.name)
    return data


def verify(folder):
    source = HERE.parent / "branch-check/results.csv"
    check(sha256(source.read_bytes()).hexdigest() == "a0dcb9796849a4a2946b87eef7ef67fc460f9fe84c48fb9ea5d0cf628cabf5d9", "route file")
    tests = {"START": ("en", "Taman Jaya", "0")}
    tests.update({r["case"]: (r["language"], r["agreement"], "5") for r in rows(source)})
    tests.update(F01=("ms", "Taman Jaya", "20"), F02=("en", "Taman Indah", "25"),
                 F03=("ms", "Taman Indah", "31"), F04=("en", "Taman Indah", "35"))
    records = rows(folder / "saved.csv")
    check([r["request"] for r in records] == list(tests), "missing, repeated or unordered decisions")
    branches = {"Taman Indah": ("IND", 1, 15), "Taman Jaya": ("JYA", 3, 12)}
    for path in ["before.csv", "after.csv"]:
        snapshot = rows(folder / path)
        check(len(snapshot) == 2, path)
        for r, (code, stock, price) in zip(snapshot, branches.values()):
            hold = path == "after.csv" and code == "JYA"
            check((r["branch"], r["sku"], r["currency"], r["hold_state"]) ==
                  (code, "PL20", "MYR", "assigned" if hold else ""), path)
            check([Decimal(r[k]) for k in ("on_hand", "reserved", "free", "price")] ==
                  [stock, stock if hold else 0, 0 if hold else stock, price], path)
    desks, tasks = {}, {}
    for r in records:
        req = r["request"]
        lang, route, second = tests[req]
        check((r["language"], r["route"], r["at_second"]) == (lang, route, second), req)
        if route not in branches:
            check(r["outcome"] == {"ASK": "clarify", "REVIEW": "review"}[route]
                  and not any(r[k] for k in ("warehouse", "on_hand", "reserved", "free",
                                            "price_myr", "price_list", "reply")), req)
        else:
            code, count, price = branches[route]
            check(r["warehouse"] == code, req)
            quote = tuple(r[k] for k in ("outcome", "on_hand", "reserved", "free", "price_myr", "price_list"))
            if req == "F01":
                check(quote == ("none_free", "3", "3", "0", "", "") and
                      r["reply"] == "Semua pek di Taman Jaya sudah ditempah.", req)
            elif req == "F02":
                check(quote == ("unknown", "", "", "", "", "") and
                      r["reply"] == "Stock at Taman Indah is unconfirmed.", req)
            else:
                check(quote == ("available", str(count), "0", str(count), str(price), code), req)
                expected = {
                    ("ms", "JYA"): "Taman Jaya ada 3 pek plaster kalis air. RM12 untuk satu pek (20 keping).",
                    ("ms", "IND"): "Taman Indah ada 1 pek plaster kalis air. RM15 untuk satu pek (20 keping).",
                    ("en", "JYA"): "Taman Jaya has 3 packs of waterproof plasters. RM12 per pack of 20.",
                    ("en", "IND"): "Taman Indah has 1 pack of waterproof plasters. RM15 per pack of 20.",
                }
                check(r["reply"] == expected[lang, code], req)
        if route not in branches or req == "START":
            check(not any(r[k] for k in ("task", "assignee", "summary", "sku", "question")), req)
            continue
        task = r["task"]
        check(task.isdecimal() and int(task) > 0 and task not in desks, req)
        question = ("<p>Can I check the packaging with a pharmacist?</p>" if lang == "en"
                    else "<p>Boleh saya semak bungkusan ini dengan ahli farmasi?</p>")
        desk = ("desk-" + code, "PL20 follow-up " + req, "PL20", question)
        check(tuple(r[k] for k in ("assignee", "summary", "sku", "question")) == desk, req)
        desks[task], tasks[req] = desk, task
    seen = rows(folder / "desks.csv")
    check(len(seen) == len(desks) == 31, "task count")
    check({r["task"]: tuple(r[k] for k in ("staff", "summary", "sku", "question"))
           for r in seen} == desks, "staff read")
    expected = []
    for req, (_, _, sec) in tests.items():
        if req == "F03":
            expected.append(["30", req, "abort", "rolled_back", "0", "0", ""])
        expected.append([sec, req, {"F02": "timeout", "F04": "lost_ack"}.get(req, ""),
                         "ack_withheld" if req == "F04" else "committed", "1",
                         str(int(req in tasks)), tasks.get(req, "")])
    expected.append(["36", "F04", "", "reused", "1", "1", tasks["F04"]])
    attempts = rows(folder / "attempts.csv")
    check([[r[k] for k in ("second", "request", "fault", "result", "records", "tasks", "task_id")]
           for r in attempts] == expected, "retry log")
    print("40 branch choices: 12 Jaya, 15 Indah, 6 clarify, 7 review. Four controls passed.")
    print("31 activities read as assigned staff. Rollback and retry reconciled.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
