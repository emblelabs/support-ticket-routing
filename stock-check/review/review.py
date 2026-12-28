"""Second step in a disposable Odoo lab. Read held decisions and assign a reviewer."""
import csv
from hashlib import sha256
from html import escape
from pathlib import Path

QUIET = dict(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True,
             mail_notify_force_send=False, mail_activity_quick_update=True, no_reset_password=True)


def require(ok):
    if not ok:
        raise ValueError("Expected a fresh, local, verified branch lab and a non-admin reviewer")


def assign(root):
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(root.cr.fetchone() == ("emble_stock_lab", "emble_lab", None, ""))
    require(sha256(Path("results.csv").read_bytes()).hexdigest() ==
            "a0dcb9796849a4a2946b87eef7ef67fc460f9fe84c48fb9ea5d0cf628cabf5d9")
    with open("results.csv", encoding="utf-8") as source:
        messages = {r["case"]: r["message"] for r in csv.DictReader(source)}
    with root.registry.cursor() as cr:
        db = root(cr=cr, context={**root.context, **QUIET})
        cr.execute("""SELECT request, language FROM desk_log
                      WHERE route = 'REVIEW' ORDER BY request""")
        held = cr.fetchall()
        require(len(held) == 7)
        cr.execute("""CREATE TABLE review_link (
            request text PRIMARY KEY REFERENCES desk_log(request),
            activity integer UNIQUE NOT NULL REFERENCES mail_activity(id))""")
        user = db["res.users"].create(dict(name="Rina Tan", login="support-review",
                                          group_ids=[(6, 0, [db.ref("base.group_user").id])]))
        category = db["mail.activity.type"].create(dict(name="Branch review", res_model="product.template"))
        product = db["product.product"].search([("default_code", "=", "PL20")]).ensure_one()
        for request, language in held:
            activity = db["mail.activity"].create(dict(
                res_model_id=db["ir.model"]._get_id("product.template"), res_id=product.product_tmpl_id.id,
                activity_type_id=category.id, user_id=user.id, summary=f"Normal priority · PL20 {request}",
                note=f"<p>{language} · {escape(messages[request])}</p>"))
            cr.execute("INSERT INTO review_link VALUES (%s, %s)", (request, activity.id))
        return user.id


def read_inbox(root, uid):
    # Fresh transaction and user context, including the related product and activity type.
    with root.registry.cursor() as cr, open("inbox.csv", "w", newline="", encoding="utf-8") as out:
        desk = root(cr=cr)["mail.activity"].with_user(uid)
        staff = desk.env
        require(staff.uid == uid and not staff.su and not staff.is_admin())
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["activity", "login", "owner", "category", "summary", "sku", "note"])
        for a in desk.search([("user_id", "=", uid)], order="id"):
            require(a.res_model == "product.template")
            product = staff["product.template"].browse(a.res_id)
            writer.writerow([a.id, a.user_id.login, a.user_id.name, a.activity_type_id.name,
                             a.summary, product.default_code, str(a.note)])


read_inbox(env, assign(env))


def visibility(root):
    """In the same shared-product lab, count readable records without filtering by owner."""
    with root.registry.cursor() as cr, open("visibility.csv", "w", newline="", encoding="utf-8") as out:
        db = root(cr=cr)
        cr.execute("SELECT activity FROM review_link")
        held = {row[0] for row in cr.fetchall()}
        cr.execute("SELECT task FROM desk_log WHERE request LIKE %s AND task IS NOT NULL", ("C%",))
        branch = {row[0] for row in cr.fetchall()}
        require(len(held) == 7 and len(branch) == 27 and held.isdisjoint(branch))
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["login", "review_readable", "branch_readable"])
        for login in ("support-review", "desk-JYA", "desk-IND"):
            user = db["res.users"].search([("login", "=", login)]).ensure_one()
            staff = db["mail.activity"].with_user(user)
            require(not staff.env.su and not staff.env.is_admin())
            found = staff.search([("id", "in", sorted(held | branch))])
            visible = {a.id for a in found if a.note and a.summary and a.user_id.login}
            writer.writerow([login, len(visible & held), len(visible & branch)])


visibility(env)
