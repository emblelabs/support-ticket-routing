"""Each policy starts with a separate copy of the same fixture. No live inbox."""
import csv
import os
from pathlib import Path

POLICY = os.environ['POLICY']
NAMES = ('early', 'late', 'cover')
QUIET = dict(tracking_disable=True, no_reset_password=True, mail_create_nolog=True,
             mail_create_nosubscribe=True, mail_notify_force_send=False,
             mail_activity_quick_update=True)

def owner(db,name):
    return db['res.users'].search([('login','=',name)]).ensure_one()

def records(db):
    task = db['mail.activity'].search([('res_model','=','crm.lead')]).ensure_one()
    lead = db['crm.lead'].browse(task.res_id)
    if lead.partner_id.ref != '24-C071' or task.summary != 'Review renewal price / sales#24':
        raise ValueError('Expected the original review task on the approved account.')
    return lead, task

def observe(root,stage,result):
    # Each query uses a new transaction with that user's access rights.
    path = Path('queues.csv')
    new = not path.exists()
    with path.open('a',encoding='utf-8',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        if new:
            writer.writerow(['policy','stage','operation','rep','my_opportunities','my_tasks',
                             'activity_id','task_account','lead_owner','activity_owner'])
        for name in NAMES:
            with root.registry.cursor() as cr:
                db = root(cr=cr)
                rep = owner(db,name)
                reader = db['crm.lead'].with_user(rep).env
                if reader.su or reader.uid != rep.id:
                    raise ValueError('Expected normal sales permissions.')
                lead, activity = records(reader)
                mine = reader['crm.lead'].search([('user_id','=',rep.id),('id','=',lead.id)])
                activities = reader['mail.activity'].search([('user_id','=',rep.id),('res_model','=','crm.lead')])
                writer.writerow([POLICY,stage,result,name,len(mine),len(activities),activity.id,
                                 lead.partner_id.ref,lead.user_id.login,activity.user_id.login])

def move(root,stage):
    with root.registry.cursor() as cr:
        db = root(cr=cr,context=dict(root.context,**QUIET))
        lead, task = records(db)
        if stage == 'cover':
            # A subsequent edit by the current rep rather than the integration.
            rep = owner(db,'late')
            desk = task.with_user(rep)
            if desk.env.su or desk.user_id.id != rep.id:
                raise ValueError('Late shift must own this task before the edit.')
            desk.write({'user_id': owner(db,'cover').id})
            return 'late_delegated'
        if POLICY == 'note':
            return 'comment_only'
        late = owner(db,'late')
        if POLICY == 'check' and task.user_id.login != 'early':
            return 'already_late' if task.user_id.id == late.id else 'hold_changed_owner'
        if POLICY in ('deal','overwrite','check'):
            lead.write({'user_id':late.id})
        if POLICY == 'deal':
            return 'deal_only'
        task.write({'user_id':late.id})
        return 'task_only' if POLICY == 'activity' else 'deal_and_task'

def run(root):
    if POLICY not in ('note','deal','activity','overwrite','check') or root.cr.dbname != 'emble_shift_'+POLICY:
        raise ValueError('Run through replay.sh.')
    observe(root,'start','existing_comment')
    for stage in (['handoff','cover','retry'] if POLICY in ('overwrite','check') else ['handoff','retry']):
        result = move(root,stage)
        observe(root,stage,result)

run(env)
