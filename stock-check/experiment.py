"""Run via replay.sh inside the disposable Odoo 19 shell. No messaging connector."""
import csv
import hashlib
from pathlib import Path

J, I = "Taman Jaya", "Taman Indah"
BRANCHES = {J: ("JYA", 3, 12), I: ("IND", 1, 15)}
INPUT = "a0dcb9796849a4a2946b87eef7ef67fc460f9fe84c48fb9ea5d0cf628cabf5d9"
QUIET = dict(tracking_disable=True, mail_create_nolog=True, mail_create_nosubscribe=True,
             mail_notify_force_send=False, mail_activity_quick_update=True, no_reset_password=True)


class Abort(Exception):
    pass


def require(value):
    if not value:
        raise ValueError("Unexpected test state. Use a fresh local replay.sh lab.")


def setup(root):
    with root.registry.cursor() as cr:
        db = root(cr=cr, context={**root.context, **QUIET})
        cr.execute("""CREATE TABLE desk_log (
          request text PRIMARY KEY, language text, route text, at_second integer, outcome text,
          on_hand integer, reserved integer, free integer, price_myr integer,
          list_id integer, warehouse_id integer, reply text, task integer UNIQUE)""")
        product = db["product.product"].create(dict(
            name="Waterproof plasters / 20", default_code="PL20", is_storable=True))
        currency = db.ref("base.MYR")
        currency.active = True
        for branch, (code, count, amount) in BRANCHES.items():
            warehouse = db["stock.warehouse"].create(dict(name=branch, code=code))
            db["stock.quant"]._update_available_quantity(product, warehouse.lot_stock_id, count)
            db["product.pricelist"].create(dict(name=code, currency_id=currency.id, item_ids=[
                (0, 0, dict(applied_on="0_product_variant", product_id=product.id,
                            compute_price="fixed", fixed_price=amount))]))
            db["res.users"].create(dict(name=branch + " pharmacist", login="desk-" + code,
                                        group_ids=[(6, 0, [db.ref("base.group_user").id])]))
        return product.id


def reserve(root, pid):
    with root.registry.cursor() as cr:
        db = root(cr=cr, context={**root.context, **QUIET})
        wh = db["stock.warehouse"].search([("code", "=", "JYA")]).ensure_one()
        product = db["product.product"].browse(pid)
        move = db["stock.move"].create(dict(
            product_id=pid, product_uom_qty=3, product_uom=product.uom_id.id,
            location_id=wh.lot_stock_id.id, location_dest_id=db.ref("stock.stock_location_customers").id,
            picking_type_id=wh.out_type_id.id, origin="Hold all three packs"))
        move._action_confirm()
        move._action_assign()
        require(move.state == "assigned" and move.quantity == 3)


def make_reply(lang, branch, status, count, price):
    if lang == "ms":
        if status == "unknown":
            return f"Stok di {branch} belum dapat disahkan."
        if status == "none_free":
            return f"Semua pek di {branch} sudah ditempah."
        return f"{branch} ada {count} pek plaster kalis air. RM{price} untuk satu pek (20 keping)."
    if status == "unknown":
        return f"Stock at {branch} is unconfirmed."
    if status == "none_free":
        return f"All packs at {branch} are reserved."
    return f"{branch} has {count} {'pack' if count == 1 else 'packs'} of waterproof plasters. RM{price} per pack of 20."


def handle(root, pid, req, lang, route, second, fault=None):
    # Each request ID denotes one immutable routing decision. Serial retries only.
    with root.registry.cursor() as cr:
        db = root(cr=cr, context={**root.context, **QUIET})
        cr.execute("SELECT language,route,task FROM desk_log WHERE request=%s", (req,))
        saved = cr.fetchone()
        if saved:
            require(saved[:2] == (lang, route))
            return "reused", saved[2]
        outcome = "clarify" if route == "ASK" else "review"
        on_hand = reserved = free = price = list_id = warehouse_id = task = reply = None
        if route in BRANCHES:
            code = BRANCHES[route][0]
            product = db["product.product"].browse(pid)
            wh = db["stock.warehouse"].search([("code", "=", code)]).ensure_one()
            warehouse_id = wh.id
            if fault == "timeout":
                outcome = "unknown"  # inject a failed read before asking Odoo
            else:
                loc = wh.lot_stock_id
                quant = db["stock.quant"].search([("location_id", "=", loc.id), ("product_id", "=", pid)]).ensure_one()
                on_hand, reserved = int(quant.quantity), int(quant.reserved_quantity)
                free = int(quant._get_available_quantity(product, loc, strict=True))
                require(free == on_hand - reserved)
                outcome = "available" if free else "none_free"
                if free:
                    prices = db["product.pricelist"].search([("name", "=", code)]).ensure_one()
                    amount, rule = prices._get_product_price_rule(product, quantity=1)
                    require(rule and prices.currency_id.name == "MYR" and amount == int(amount))
                    price, list_id = int(amount), prices.id
            reply = make_reply(lang, route, outcome, free, price)
            # The question about the product is separate from the stock answer.
            if req != "START":
                owner = db["res.users"].search([("login", "=", "desk-" + code)]).ensure_one()
                question = ("Boleh saya semak bungkusan ini dengan ahli farmasi?" if lang == "ms"
                            else "Can I check the packaging with a pharmacist?")
                task = db["mail.activity"].create(dict(
                    res_model_id=db["ir.model"]._get_id("product.template"),
                    res_id=product.product_tmpl_id.id, activity_type_id=db.ref("mail.mail_activity_data_todo").id,
                    summary="PL20 follow-up " + req, note=question, user_id=owner.id)).id
        cr.execute("INSERT INTO desk_log VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                   (req, lang, route, second, outcome, on_hand, reserved, free, price, list_id, warehouse_id, reply, task))
        db.flush_all()
        if fault == "abort":
            raise Abort
        return "committed", task


def snapshot(root):
    with root.registry.cursor() as cr:
        cr.execute(Path("stock.sql").read_text())
        with open("before.csv", "w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow([c[0] for c in cr.description])
            writer.writerows(cr.fetchall())


def read_as_staff(root):
    with root.registry.cursor() as cr, open("desks.csv", "w", newline="", encoding="utf-8") as out:
        db = root(cr=cr)
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["staff", "task", "summary", "sku", "question"])
        for code, _, _ in BRANCHES.values():
            owner = db["res.users"].search([("login", "=", "desk-" + code)]).ensure_one()
            desk = db["mail.activity"].with_user(owner)
            require(not desk.env.su)
            for a in desk.search([("user_id", "=", owner.id), ("summary", "=like", "PL20 follow-up %")], order="id"):
                product = desk.env["product.template"].browse(a.res_id)
                writer.writerow([owner.login, a.id, a.summary, product.default_code, str(a.note)])


def run(root):
    root.cr.execute("SELECT current_database(), current_user, inet_server_addr(), current_setting('listen_addresses')")
    require(root.cr.fetchone() == ("emble_stock_lab", "emble_lab", None, ""))
    require(hashlib.sha256(Path("results.csv").read_bytes()).hexdigest() == INPUT)
    with open("results.csv", encoding="utf-8") as fp:
        rows = list(csv.DictReader(fp))
    require(len(rows) == 40)
    pid = setup(root)
    snapshot(root)
    with open("attempts.csv", "w", newline="", encoding="utf-8") as out:
        log = csv.writer(out, lineterminator="\n")
        log.writerow(["second", "request", "fault", "result", "records", "tasks", "task_id"])
        def attempt(key, language, branch, sec, fault=None):
            try:
                result, _ = handle(root, pid, key, language, branch, sec, fault)
                if fault == "lost_ack":
                    result = "ack_withheld"
            except Abort:
                result = "rolled_back"
            with root.registry.cursor() as cr:
                cr.execute("SELECT count(*) FROM desk_log WHERE request=%s", (key,))
                records = cr.fetchone()[0]
                cr.execute("SELECT count(*), min(id) FROM mail_activity WHERE summary=%s", ("PL20 follow-up " + key,))
                tasks, task_id = cr.fetchone()
            log.writerow([sec, key, fault or "", result, records, tasks, task_id])
        attempt("START", "en", J, 0)
        for row in rows:
            attempt(row["case"], row["language"], row["agreement"], 5)
        reserve(root, pid)
        attempt("F01", "ms", J, 20)
        attempt("F02", "en", I, 25, "timeout")
        attempt("F03", "ms", I, 30, "abort")
        attempt("F03", "ms", I, 31)
        attempt("F04", "en", I, 35, "lost_ack")
        attempt("F04", "en", I, 36)
    read_as_staff(root)


run(env)
