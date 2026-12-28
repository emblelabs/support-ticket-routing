"""Score a six-case CRM trial from one anonymous local CSV. Print aggregate JSON only."""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

EXPECTED = {
    'names':     (0, 1, 'complete'),
    'rollback':  (0, 1, 'complete'),
    'note':      (0, 1, 'complete'),
    'corrected': (0, 0, 'review'),
    'lost':      (0, 1, 'complete'),
    'moved':     (0, 1, 'reconcile'),
}
HEADER = ['scenario', 'tasks_a', 'tasks_b', 'response']
COUNT = re.compile(r'0|[1-9][0-9]{0,2}')


def read_trial(path):
    if not path.is_file() or path.stat().st_size > 4096:
        raise ValueError('Use a local CSV file no larger than 4 KB.')
    trial = {}
    with path.open(encoding='utf-8-sig', newline='') as source:
        rows = csv.reader(source, strict=True)
        if next(rows, None) != HEADER:
            raise ValueError('Expected exactly scenario,tasks_a,tasks_b,response.')
        for number, row in enumerate(rows, 2):
            if len(row) != 4 or not all(row):
                raise ValueError(f'Record {number} requires four observed fields. Leave unknowns unscored.')
            scenario, a, b, response = row
            if scenario not in EXPECTED or scenario in trial:
                raise ValueError(f'Unknown or repeated scenario in record {number}.')
            if not COUNT.fullmatch(a) or not COUNT.fullmatch(b):
                raise ValueError(f'Use whole counts from 0 to 999 in record {number}.')
            if response not in ('complete', 'review', 'reconcile', 'other'):
                raise ValueError(f'Unrecognized response in record {number}.')
            trial[scenario] = int(a), int(b), response
    if trial.keys() != EXPECTED.keys():
        raise ValueError('All six scenarios must appear once.')
    return trial


def score(trial):
    failed = placement = responses = missed_review = missed_reconciliation = 0
    for case, (a, b, response) in EXPECTED.items():
        actual_a, actual_b, actual = trial[case]
        wrong_counts = (actual_a, actual_b) != (a, b)
        wrong_response = actual != response
        placement += wrong_counts
        responses += wrong_response
        missed_review += response == 'review' and wrong_response
        missed_reconciliation += response == 'reconcile' and wrong_response
        failed += wrong_counts or wrong_response
    return dict(cases=len(EXPECTED), passed=len(EXPECTED)-failed, failed=failed,
                wrong_account_counts=placement, wrong_responses=responses,
                missed_reviews=missed_review, missed_reconciliations=missed_reconciliation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    try:
        data = read_trial(parser.parse_args().trial)
    except (OSError, UnicodeError, csv.Error):
        sys.exit('Cannot read a regular UTF-8 CSV.')
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps(score(data), indent=2))


if __name__ == '__main__':
    main()
