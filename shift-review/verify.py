"""Check the per-user CRM observations and independent PostgreSQL exports."""
import csv
import sys
from pathlib import Path

REPS = ('early', 'late', 'cover')
# operation, owner of opportunity, owner of open activity
BOTH = ('deal_and_task', 'late', 'late')
COVER = ('late_delegated', 'late', 'cover')
TRIALS = {
    'note': [('comment_only', 'early', 'early')] * 2,
    'deal': [('deal_only', 'late', 'early')] * 2,
    'activity': [('task_only', 'early', 'late')] * 2,
    'overwrite': [BOTH, COVER, BOTH],
    'check': [BOTH, COVER, ('hold_changed_owner', 'late', 'cover')],
}


def compare(path, expected):
    with path.open(encoding='utf-8', newline='') as source:
        actual = list(csv.reader(source))
    if len(actual) != len(expected):
        raise ValueError(f'{path.name} expected {len(expected)-1} records, got {len(actual)-1}')
    for i, (row, wanted) in enumerate(zip(actual, expected), 1):
        if row != wanted:
            raise ValueError(f'{path.name} row {i} expected {wanted}, got {row}')


def verify(folder):
    queues = [['policy', 'stage', 'operation', 'rep', 'my_opportunities', 'my_tasks',
               'activity_id', 'task_account', 'lead_owner', 'activity_owner']]
    saved = [['policy', 'account', 'lead_owner', 'activity_id', 'activity_owner', 'summary', 'outbound']]
    for policy, steps in TRIALS.items():
        stages = ['start', 'handoff'] + (['cover'] if len(steps) == 3 else []) + ['retry']
        for stage, (action, lead, task) in zip(stages, [('existing_comment', 'early', 'early'), *steps]):
            for rep in REPS:
                queues.append([policy, stage, action, rep, str(int(lead == rep)), str(int(task == rep)),
                               '1', '24-C071', lead, task])
        saved.extend([[policy, '24-C017', 'early', '', '', '', '0'],
                      [policy, '24-C071', lead, '1', task, 'Review renewal price / sales#24', '0']])
    compare(folder / 'queues.csv', queues)
    compare(folder / 'saved.csv', saved)


if __name__ == '__main__':
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent)
    print('Verified 51 rep observations and 10 account records across five Odoo databases.')
