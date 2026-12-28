"""Check the six fixed Odoo cases. Standard library only, no running CRM required."""
from pathlib import Path
import csv
import sys

CASES = ('restore', 'replace', 'transfer', 'done', 'prompt', 'next')
PHASES = ('initial', 'prepared', 'schedule', 'archived', 'final')
REVIEW = 'Review renewal price / sales#24'
REPLACEMENT = 'Manual review after handover / sales#24'
FOLLOW = 'Confirm account correction / sales#24'


def compare(path, header, expected):
    with path.open(encoding='utf-8', newline='') as stream:
        actual = list(csv.reader(stream, strict=True))
    if not actual or actual[0] != header.split() or len(actual) != len(expected)+1:
        raise ValueError(f'{path.name} unexpected columns or number of records')
    for n, (got, row) in enumerate(zip(actual[1:], expected), start=2):
        if got != list(map(str, row)):
            raise ValueError(f'{path.name} line {n} differs from the published trial')


def check(folder):
    reps, accounts = [], []
    for case in CASES:
        finished = case in ('done','prompt','next')
        for i, phase in enumerate(PHASES):
            prior_active = int(i < 3 or (i == 4 and case == 'restore'))
            complete = int(finished and i > 0)
            if i == 0 or (case in ('restore','replace') and i < 3):
                task = [1, 'early', REVIEW]
            elif case == 'transfer':
                task = [1, 'late', REVIEW]
            elif case == 'next' and i >= 2:
                task = [2, 'late', FOLLOW]
            elif case == 'replace' and i == 4:
                task = [2, 'late', REPLACEMENT]
            else:
                task = ['', '', '']
            reps.append([case, phase, prior_active, 'late', '24-C071', 'late' if i else 'early',
                         int(bool(task[0])), int(task[1] == 'late'), *task, complete, complete, complete])

        original = int(case not in ('restore', 'replace'))
        active = int(case == 'restore')
        accounts.append([case, '24-C017', 'early', active, original, '', '', '', '', 0, 0, 0])
        lead = [case, '24-C071', 'late', active, original]
        notes = [int(finished), int(finished), 0]
        if case == 'restore':
            accounts.append(lead + ['', '', '', ''] + notes)
        if case == 'replace':
            accounts.append(lead + [2, 1, 'late', REPLACEMENT] + notes)
        if case == 'transfer':
            accounts.append(lead + [1, 1, 'late', REVIEW] + notes)
        if finished:
            accounts.append(lead + [1, 0, 'early', REVIEW] + notes)
        if case == 'next':
            accounts.append(lead + [2, 1, 'late', FOLLOW] + notes)
    compare(folder/'incoming.csv', 'case step departing_user_active viewer account opportunity_owner '
            'open assigned_to_viewer open_id assignee open_summary inactive activity_notes feedback_matches', reps)
    compare(folder/'accounts.csv', 'trial account lead_owner departing_user_active original_id_rows task_id '
            'open task_owner summary activity_notes feedback_matches outbound', accounts)
    compare(folder/'forms.csv', 'case returned_model view_mode target_model lead_id',
            [[case, 'mail.activity', 'form', 'crm.lead', 2] for case in ('prompt', 'next')])


if __name__ == '__main__':
    check(Path(sys.argv[1] if len(sys.argv)>1 else '.'))
    print('6 Odoo cases, 30 incoming rep observations, 13 account rows and 2 form responses match.')
