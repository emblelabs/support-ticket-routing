"""Seed one isolated Odoo CRM from the earlier Gitea correction and saved activity."""
from pathlib import Path
from hashlib import sha256
import csv

def rows(file, digest):
    data = Path(file).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("Use the original warning-recovery records.")
    with open(file, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def seed(root):
    if root.cr.dbname != 'emble_shift_seed' or root['crm.lead'].search_count([]):
        raise ValueError('Use replay.sh with a new test database.')
    tasks = rows('tasks.csv', '378d170d01573d8f273acf34208b4ea3f668025cad4d0a5eb01c9ab1aa0c7997')
    comments = rows('views.csv', '07d47dcd492e6fad3405b83b2512c6e13f5f186096617bbe471246b2ad370452')
    final = rows('final.csv', '29fa63a2b1c54771a3967b9d3f3b99d1fc6146378554d0f2e310b9708404c843')
    task, = [r for r in tasks if r['ticket'] == '24']
    view, = [r for r in comments if r['ticket'] == '24' and r['phase'] == 'again']
    if view['current'] != task['current'] or not view['body'].endswith('Assigned to Sales.'):
        raise ValueError('Unexpected help desk annotation.')
    with root.registry.cursor() as cr:
        db = root(cr=cr, context=dict(root.context, tracking_disable=True, no_reset_password=True,
                  mail_create_nolog=True, mail_create_nosubscribe=True, mail_notify_force_send=False,
                  mail_activity_quick_update=True))
        roles = [db.ref(k).id for k in ('base.group_user','sales_team.group_sale_salesman_all_leads')]
        for name in ('early','late','cover'):
            user = db['res.users'].create(dict(login=name, name='Sales '+name, group_ids=[(6,0,roles)]))
            if name == 'early':
                initial = user.id
        for code in [task['current'], task['approved']]:
            row, = [r for r in final if r['account'] == code]
            partner = db['res.partner'].create(dict(name=row['display_name'], ref=code, is_company=True))
            lead = db['crm.lead'].create(dict(name='Renewal '+code, type='opportunity',
                                          partner_id=partner.id, user_id=initial))
            if code == task['approved'] and row['activity'] == task['activity']:
                db['mail.activity'].create(dict(res_model_id=db['ir.model']._get_id('crm.lead'),
                    res_id=lead.id, summary=row['summary'], user_id=initial,
                    activity_type_id=db.ref('mail.mail_activity_data_todo').id))

seed(env)
