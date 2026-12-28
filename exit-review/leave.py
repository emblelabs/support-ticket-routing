"""What does the new rep see after a user archive? Run only via replay.sh."""
import csv
import os
from pathlib import Path

CASE = os.environ['EXIT_CASE']
CASES = ('restore', 'replace', 'transfer', 'done', 'prompt', 'next')
FEEDBACK = 'Checked the approved price for sales#24'
REVIEW = 'Review renewal price / sales#24'
FOLLOW = 'Confirm account correction / sales#24'
REPLACEMENT = 'Manual review after handover / sales#24'
QUIET = dict(no_reset_password=True, tracking_disable=True,
             mail_create_nosubscribe=True, mail_create_nolog=True,
             mail_activity_quick_update=True, mail_notify_force_send=False)


def rep(db, name):
    # Include inactive people for the lookup only. Use the ordinary activity
    # filter when running the next business action (including user archive).
    user = db['res.users'].with_context(active_test=False).search([('login', '=', name)]).ensure_one()
    return db['res.users'].browse(user.id)


def opportunity(db):
    return db['crm.lead'].search([('partner_id.ref', '=', '24-C071')]).ensure_one()


def actions(db, lead, history=False):
    return db['mail.activity'].with_context(active_test=not history).search(
        [('res_model', '=', 'crm.lead'), ('res_id', '=', lead.id)], order='id')


def add(lead, text, owner):
    db = lead.env
    db['mail.activity'].create(dict(
        res_model_id=db['ir.model']._get_id('crm.lead'), res_id=lead.id, summary=text,
        activity_type_id=db.ref('mail.mail_activity_data_todo').id, user_id=owner.id))


def prepare(db):
    early, late = rep(db, 'early'), rep(db, 'late')
    lead = opportunity(db)
    task = actions(db, lead).ensure_one()
    if task.user_id != early or task.summary != REVIEW:
        raise ValueError('Expected the seeded renewal with the original owner')
    if CASE == 'transfer':
        task.write({'user_id': late.id})
    if CASE in ('done', 'prompt', 'next'):
        prior = task.with_user(early)
        if prior.env.su:
            raise ValueError('A sales rep must mark the review done')
        if CASE == 'done':
            prior.action_feedback(feedback=FEEDBACK)
        else:
            window = prior.action_feedback_schedule_next(feedback=FEEDBACK)
            if not window or window['res_model'] != 'mail.activity' or window['view_mode'] != 'form':
                raise ValueError('Expected a follow-up form without an automatic activity')
            ctx = window['context']
            if ctx['default_res_model'] != 'crm.lead' or ctx['default_res_id'] != lead.id:
                raise ValueError('Unexpected form destination')
            path = Path('forms.csv')
            first = not path.exists()
            with path.open('a', newline='', encoding='utf-8') as handle:
                output = csv.writer(handle, lineterminator='\n')
                if first:
                    output.writerow(['case', 'returned_model', 'view_mode', 'target_model', 'lead_id'])
                output.writerow([CASE, window['res_model'], window['view_mode'],
                                 ctx['default_res_model'], ctx['default_res_id']])
    lead.write({'user_id': late.id})


def schedule(db):
    # Simulate saving the requested task in a second transaction. In the
    # prompt case the caller leaves the form unanswered. No browser is used.
    if CASE == 'next':
        staff = opportunity(db).with_user(rep(db, 'early'))
        if staff.env.su or actions(staff.env, staff):
            raise ValueError('Expected no automatic follow-up')
        add(staff, FOLLOW, rep(db, 'late'))


def after(db):
    if CASE == 'restore':
        rep(db, 'early').action_unarchive()
    elif CASE == 'replace':
        # A scripted manager decision in this lab only. Never infer approval
        # from a missing task, or automatically reproduce a missing activity.
        lead = opportunity(db)
        if actions(db, lead, history=True) or lead.user_id != rep(db, 'late'):
            raise ValueError('Unexpected history in the manual replacement case')
        add(lead, REPLACEMENT, rep(db, 'late'))


def observe(root, stage):
    with root.registry.cursor() as cr:
        db = root(cr=cr)
        reader = rep(db, 'late')
        staff = db['crm.lead'].with_user(reader).env
        if staff.su or staff.uid != reader.id:
            raise ValueError('Use the incoming salesperson permissions')
        lead = opportunity(staff)
        tasks = actions(staff, lead)
        history = actions(staff, lead, history=True)
        notes = staff['mail.message'].search([
            ('model', '=', 'crm.lead'), ('res_id', '=', lead.id),
            ('mail_activity_type_id', '=', staff.ref('mail.mail_activity_data_todo').id)])
        row = [CASE, stage, int(rep(db, 'early').active), reader.login,
               lead.partner_id.ref, lead.user_id.login, len(tasks),
               len(tasks.filtered(lambda task: task.user_id.id == reader.id)),
               tasks.id if tasks else '', tasks.user_id.login if tasks else '',
               tasks.summary if tasks else '', len(history.filtered(lambda task: not task.active)),
               len(notes), sum(FEEDBACK in str(note.body) for note in notes)]
    path = Path('incoming.csv')
    new = not path.exists()
    with path.open('a', newline='', encoding='utf-8') as output:
        out = csv.writer(output, lineterminator='\n')
        if new:
            out.writerow(['case', 'step', 'departing_user_active', 'viewer', 'account',
                          'opportunity_owner', 'open', 'assigned_to_viewer', 'open_id',
                          'assignee', 'open_summary', 'inactive', 'activity_notes', 'feedback_matches'])
        out.writerow(row)


def run(root):
    if CASE not in CASES or root.cr.dbname != 'emble_exit_' + CASE:
        raise ValueError('Use a fresh copy in replay.sh')
    observe(root, 'initial')
    for stage, fn in [('prepared', prepare), ('schedule', schedule),
                      ('archived', lambda db: rep(db, 'early').action_archive()),
                      ('final', after)]:
        with root.registry.cursor() as cr:
            fn(root(cr=cr, context=dict(root.context, **QUIET)))
        observe(root, stage)


run(env)
