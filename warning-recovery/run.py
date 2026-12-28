"""Run through replay.sh in a temporary Odoo shell with a private Gitea server."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path.cwd()))
from experiment import apply, issue, observe, seed, write_csv
from observer import check_reader, create_reader, open_desk, READER, REPO
from dispatch import record
from tracker import require, server, setup

RULES = ("mark-first", "post-first", "match-text", "match-key", "repair")
CASES = ("clean", "before", "after", "annotated", "shortened")


def create(root, client, n, rule, case):
    new, original = seed(root, f"{n:02}", "moved")
    obj = client.request("POST", REPO + "/issues",
                         {"title": "Review renewal price", "body": json.dumps(original)}, 201)
    require(obj["number"] == n, "Unexpected issue")
    key = f"Review renewal price / sales#{n}"
    approved = original["account"]
    require(apply(root, "review", key, approved, issue(client, n), False) == "posted", "Task failed")
    client.request("PATCH", f"{REPO}/issues/{n}", {"body": json.dumps(new)}, 201)
    current = issue(client, n)
    require(apply(root, "review", key, approved, current, False) == "reconcile", "No correction")
    activity, account = observe(root, key)
    require(account == approved and activity.isdigit(), "Task moved")
    return dict(ticket=n, rule=rule, scenario=case, activity=activity, approved=approved,
                current=current["account"])


def attempt(cfg, client, task, phase):
    # Start a fresh process on every invocation. Pass the temporary credential only via stdin.
    case, n = task["scenario"], task["ticket"]
    args = [cfg[2], cfg[3], task, phase]
    proc = subprocess.run([sys.executable, "-B", "dispatch.py"], input=json.dumps(args),
                          text=True, timeout=30, env=cfg[1]["env"])
    expected = 0 if phase != "first" or case == "clean" else (71 if case == "before" else 72)
    require(proc.returncode == expected, f"Exit {proc.returncode} at {phase} for ticket {n}")
    if phase == "first" and case in ("annotated", "shortened"):
        item, = client.request("GET", f"{REPO}/issues/{n}/comments")
        op = "annotate" if case == "annotated" else "strip"
        body = (item["body"] + "\nAssigned to Sales." if op == "annotate"
                else item["body"].partition("\n")[0])
        edited = client.request("PATCH", f"{REPO}/issues/comments/{item['id']}", {"body": body})
        require(edited["body"] == body, "Owner edit failed")
        record(n, phase, op, item["id"])
    return dict(ticket=n, phase=phase, worker_exit=proc.returncode,
                checkpoint=int(Path(f"handled-{n}").exists()))


def view(reader, task, phase):
    n = task["ticket"]
    current = issue(reader, n)["account"]
    comments = reader.request("GET", f"{REPO}/issues/{n}/comments")
    for row in comments or [dict(id="", body="")]:
        yield dict(ticket=n, phase=phase, viewer=READER, current=current,
                   comment_id=row["id"], body=row["body"])


def run(root):
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(root.cr.fetchone() == ("emble_crm_lab", "emble_lab", None, "") and
            not root["crm.lead"].search_count([]), "Run in a fresh local replay.sh sandbox")
    with open("events.csv", "x", newline="", encoding="utf-8") as out:
        csv.writer(out, lineterminator="\n").writerow(["ticket", "phase", "operation", "comment_id"])
    jobs, steps, views = [], [], []
    with TemporaryDirectory(prefix="warning-desk-") as work:
        cfg = setup(Path(os.environ["GITEA"]).resolve(), Path(work).resolve())
        reader = create_reader(*cfg)
        with server(*cfg) as client:
            open_desk(client, reader)
            for rule in RULES:
                for case in CASES:
                    jobs.append(create(root, client, len(jobs) + 1, rule, case))
        for phase in ("first", "retry", "again"):
            with server(*cfg) as client:
                for job in jobs:
                    steps.append(attempt(cfg, client, job, phase))
            with server(*cfg):
                check_reader(reader)
                for job in jobs:
                    views.extend(view(reader, job, phase))
    write_csv("tasks.csv", jobs)
    write_csv("steps.csv", steps)
    write_csv("views.csv", views)


if "env" in globals():
    run(env)
