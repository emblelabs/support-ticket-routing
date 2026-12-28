"""Odoo shell experiment. Run only via replay.sh against a disposable instance."""
import csv
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path.cwd()))
from tracker import USER, require, server, setup

RULES = ("name", "account", "ticket", "review")
SCENARIOS = ("names", "rollback", "note", "corrected", "lost", "moved")
REPO = f"/repos/{USER}/sales"
QUIET = dict(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True,
             mail_notify_force_send=False, mail_activity_quick_update=True)


class Rollback(Exception):
    """An injected failure inside the transaction."""


def seed(root, scope, scenario):
    customers = []
    with root.registry.cursor() as cr:
        db = root(cr=cr)
        for code, label in (("C017", "North"), ("C071", "South")):
            ref = f"{scope}-{code}"
            name = f"{scope} Beacon" + ("" if scenario == "names" else f" {label}")
            partner = db["res.partner"].with_context(**QUIET).create(
                dict(ref=ref, name=name, is_company=True))
            db["crm.lead"].with_context(**QUIET).create(
                dict(name=f"Renewal {ref}", partner_id=partner.id, type="opportunity"))
            customers.append(dict(account=ref, display=name, note="Renewal"))
    return customers


def issue(client, n):
    row = client.request("GET", f"{REPO}/issues/{n}")
    require(row["number"] == n and row["state"] == "open", "Unexpected issue")
    return json.loads(row["body"])


def apply(root, rule, key, approved, current, abort):
    # One transaction per attempt. No parallel workers or shared mutable retry cache.
    with root.registry.cursor() as cr:
        db = root(cr=cr)
        activities = db["mail.activity"].with_context(**QUIET)
        leads = db["crm.lead"]
        if rule in ("ticket", "review"):
            saved = activities.search([("res_model", "=", "crm.lead"), ("summary", "=", key)])
            if rule == "review":
                if current["account"] != approved:
                    return "reconcile" if saved else "review"
                if saved and (len(saved) != 1 or leads.browse(saved.res_id).partner_id.ref != approved):
                    return "reconcile"
            if saved:
                return "recovered"

        partners = db["res.partner"]
        if rule == "name":
            partner = partners.search([("name", "=", current["display"])], order="id", limit=1)
        else:
            partner = partners.search([("ref", "=", current["account"])])
        lead = leads.search([("partner_id", "=", partner.ensure_one().id)]).ensure_one()
        activities.create(dict(res_model_id=db["ir.model"]._get_id("crm.lead"),
                               res_id=lead.id, activity_type_id=db.ref("mail.mail_activity_data_todo").id,
                               summary=key, user_id=db.uid))
        db.flush_all()
        if abort:
            raise Rollback()
    return "posted"


def observe(root, key):
    # Deliberately outside apply() so even a lost acknowledgment has a durable readback.
    with root.registry.cursor() as cr:
        db = root(cr=cr)
        rows = db["mail.activity"].search([("res_model", "=", "crm.lead"), ("summary", "=", key)], order="id")
        return "|".join(str(row.id) for row in rows), "|".join(
            db["crm.lead"].browse(row.res_id).partner_id.ref for row in rows)


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(root):
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(root.cr.fetchone() == ("emble_crm_lab", "emble_lab", None, "") and
            not root["crm.lead"].search_count([]), "Use a fresh local replay.sh sandbox")
    attempts, issues, comments = [], [], []
    with TemporaryDirectory(prefix="tracker-") as work:
        cfg = setup(Path(os.environ["GITEA"]).resolve(), Path(work).resolve())
        with server(*cfg) as client:
            repo = client.request("POST", "/user/repos", {"name": "sales", "private": True}, 201)
            require(repo["private"] and repo["has_issues"], "Private issue tracker required")
            for rule in RULES:
                for scenario in SCENARIOS:
                    pos = len(issues) + 1
                    a, b = seed(root, f"{pos:02}", scenario)
                    obj = client.request("POST", REPO + "/issues",
                                         {"title": "Review renewal price", "body": json.dumps(b)}, 201)
                    n = obj["number"]
                    require(n == pos, "Unexpected issue number")
                    key = f"Review renewal price / sales#{n}"
                    for step in range(1, 2 if scenario == "names" else 3):
                        if step == 2 and scenario in ("corrected", "moved", "note"):
                            edit = dict(b, note="Annual renewal") if scenario == "note" else a
                            client.request("PATCH", f"{REPO}/issues/{n}", {"body": json.dumps(edit)}, 201)
                        current = issue(client, n)
                        try:
                            status = apply(root, rule, key, b["account"], current,
                                           step == 1 and scenario in ("rollback", "note", "corrected"))
                        except Rollback:
                            status = "rolled-back"
                        if step == 1 and scenario in ("lost", "moved"):
                            require(status == "posted", "No commit to withhold")
                            status = "reply-withheld"
                        ids, refs = observe(root, key)
                        attempts.append(dict(ticket=n, rule=rule, scenario=scenario, attempt=step,
                                             approved=b["account"], **current, result=status,
                                             saved_ids=ids, saved_accounts=refs))
                    if status in ("review", "reconcile"):
                        action = ("No task saved. Get new approval before creating one." if status == "review"
                                  else f"Keep activity {ids} on {refs}. Check both accounts before acting.")
                        msg = f"{status.upper()} - Approved {b['account']}, now {current['account']}. {action}"
                        client.request("POST", f"{REPO}/issues/{n}/comments", {"body": msg}, 201)
                    issues.append(dict(ticket=n, queue="sales", **current))
        with server(*cfg) as client:
            for row in issues:
                require(row == dict(ticket=row["ticket"], queue="sales", **issue(client, row["ticket"])),
                        "Gitea changed across restart")
                n = row["ticket"]
                observed = client.request("GET", f"{REPO}/issues/{n}/comments")
                comments.append(dict(ticket=n, count=len(observed),
                                     message="|".join(c["body"] for c in observed)))
    write_csv("comments.csv", comments)
    write_csv("attempts.csv", attempts)
    write_csv("issues.csv", issues)


if "env" in globals():
    run(env)
