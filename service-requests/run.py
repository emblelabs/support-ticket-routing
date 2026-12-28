"""Loaded by Odoo shell in disposable databases. No real service records."""
import csv
from hashlib import sha256
import os
from pathlib import Path


POLICY = os.environ['POLICY']
PHASE = os.environ['PHASE']
QUIET = dict(tracking_disable=True, no_reset_password=True, mail_create_nolog=True,
             mail_create_nosubscribe=True, mail_notify_force_send=False)
PROJECT = 'Service reports'


def read(path, expected):
    if sha256(Path(path).read_bytes()).hexdigest() != expected:
        raise ValueError('Use the published fixture for this replay.')
    with open(path, encoding='utf-8', newline='') as f:
        return {row['report']: row for row in csv.DictReader(f)}


def append(path, header, rows):
    new = not Path(path).exists()
    with open(path, 'a', encoding='utf-8', newline='') as out:
        writer = csv.writer(out, lineterminator='\n')
        if new:
            writer.writerow(['policy', 'stage', *header])
        for row in rows:
            writer.writerow([POLICY, PHASE, *row])


def dispatch(project):
    # The lab's crew queue, not a claim about the default Odoo screen.
    return project.env['project.task'].search([
        ('project_id', '=', project.id), ('parent_id', '=', False),
        ('is_closed', '=', False)], order='id')


def intake(project, key, reports, reviews):
    arriving = reports[key]
    parent_id = False
    # Creation order is chronological in this fixed sequential fixture.
    for task in dispatch(project):
        earlier = reports[task.name]
        if (arriving['category'] == earlier['category']
                and 0 <= int(arriving['minute']) - int(earlier['minute']) <= 60
                and abs(int(arriving['feet']) - int(earlier['feet'])) <= 100):
            decision = 'same' if POLICY == 'distance' else reviews[key]['decision']
            print('Candidate', key, task.name, 'Decision', decision)
            if decision == 'same':
                parent_id = task.id
            break
    project.env['project.task'].create(dict(name=key, project_id=project.id, parent_id=parent_id))


def simulate(root):
    if POLICY not in ('distance', 'review') or root.cr.dbname != 'emble_service_' + POLICY:
        raise ValueError('Use replay.sh with fresh databases.')
    reports = read('inputs.csv', 'd1398e5f746b6f9d66aaef2e914278a3244711137e449de78a4116d5efbacb5d')
    reviews = read('reviews.csv', '3b2cee71c6488912d2873716785189f4861194fcf0ec34eaa748ba7eb2862731')
    with root.registry.cursor() as cr:
        db = root(cr=cr, context=dict(root.context, **QUIET))
        if PHASE == 'before':
            roles = [db.ref(k).id for k in ('base.group_user', 'project.group_project_user')]
            db['res.users'].create(dict(login='crew', name='Test crew', group_ids=[(6, 0, roles)]))
            project = db['project.project'].create(dict(name=PROJECT, privacy_visibility='employees'))
            for key in reports:
                if int(reports[key]['minute']) < 30:
                    intake(project, key, reports, reviews)
        else:
            project = db['project.project'].search([('name', '=', PROJECT)]).ensure_one()
            if PHASE == 'closed':
                # Our integration explicitly closes linked reports with the parent.
                first = dispatch(project).filtered(lambda task: task.name == 'A').ensure_one()
                (first | first.child_ids).write({'state': '1_done'})
            elif PHASE == 'later':
                for key in reports:
                    if int(reports[key]['minute']) > 30:
                        intake(project, key, reports, reviews)
            else:
                raise ValueError('Unknown stage')
        if db['mail.mail'].search_count([]):
            raise ValueError('Mail records unexpected')
        project_id = project.id

    # Separate transaction as the internal crew member after the integration commits.
    with root.registry.cursor() as cr:
        db = root(cr=cr)
        crew = db['res.users'].search([('login', '=', 'crew')]).ensure_one()
        project = db['project.project'].with_user(crew).browse(project_id)
        if project.env.su or project.env.uid != crew.id or crew.share:
            raise ValueError('Expected internal project member permissions')
        all_tasks = project.env['project.task'].search([('project_id', '=', project_id)], order='name')
        append('../orm.csv', ['report', 'task_id', 'parent_id', 'state'],
               [(t.name, t.id, t.parent_id.id or '', t.state) for t in all_tasks])
        append('queue.csv', ['report', 'task_id'], [(t.name, t.id) for t in dispatch(project)])


simulate(env)
