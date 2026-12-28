"""One serial warning attempt in a disposable lab. Intentionally exits at two checkpoints."""
import csv
import json
import os
from pathlib import Path
import sys

from observer import REPO
from tracker import Client, require, USER


def record(ticket, phase, operation, comment_id):
    # The experimenter keeps this independent log. The retry code never reads it.
    with open("events.csv", "a", encoding="utf-8", newline="") as out:
        csv.writer(out, lineterminator="\n").writerow([ticket, phase, operation, comment_id])


def dispatch(client, task, phase):
    n, rule, case = task["ticket"], task["rule"], task["scenario"]
    done = Path(f"handled-{int(n)}")
    if done.exists():
        return
    marker = f"Correction sales#{n}/v2"
    text = (f"{marker}\nReview activity {task['activity']} on {task['approved']} "
            f"before contacting {task['current']}.")
    path = f"{REPO}/issues/{n}/comments"
    if rule == "mark-first":
        done.touch()
    if phase == "first" and case == "before":
        os._exit(71)
    if rule in ("match-text", "match-key", "repair"):
        for item in client.request("GET", path):
            if item["user"]["login"] != USER:
                continue
            body = item["body"]
            if rule == "match-text" and body != text:
                continue
            if rule != "match-text" and body.partition("\n")[0] != marker:
                continue
            if rule == "repair" and body == marker:
                # Only this exact test stub may be restored in the fictional sales desk.
                changed = client.request("PATCH", f"{REPO}/issues/comments/{item['id']}",
                                         {"body": text})
                require(changed["id"] == item["id"] and changed["body"] == text, "Restore failed")
                record(n, phase, "restore", item["id"])
            elif rule == "repair":
                require(body == text or body.startswith(text + "\n"), "Unfamiliar edit needs review")
            done.touch()
            return
    result = client.request("POST", path, {"body": text}, 201)
    record(n, phase, "post", result["id"])
    if phase == "first" and case in ("after", "annotated", "shortened"):
        # The server already returned success, but this worker cannot checkpoint it.
        os._exit(72)
    done.touch()


if __name__ == "__main__":
    port, token, job, step = json.load(sys.stdin)
    dispatch(Client(port, token), job, step)
