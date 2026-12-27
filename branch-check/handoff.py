"""Run synthetic counter handoffs. Python 3.10+, standard library only.

Each run starts with a new file-backed SQLite inbox. Branch corrections apply
only to pending tickets. The same request ID means an exact delivery retry.
An offer carries the worker's branch and the revision they saw. A claim never
confirms stock, reserves an item, or sends a message.

Run python3 -B handoff.py > trace.csv. A and B use separate connections.
Their rows are shown alphabetically with the same post-race snapshot. Either
can win. Only the winner's identity and associated row counts should vary.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import csv
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Barrier

BRANCHES = ('Taman Jaya', 'Taman Indah')
ITEM = 'Waterproof plasters, 20 per pack'
GUARDS = {
    'ticket': '',
    'ticket+branch': ' AND branch = :branch',
    'ticket+branch+revision': ' AND branch = :branch AND revision = :revision',
}
SCHEMA = """CREATE TABLE inbox (
    request_id TEXT PRIMARY KEY, item TEXT NOT NULL, branch TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1, owner TEXT, claimed_at_branch TEXT,
    claimed_revision INTEGER)"""


def connect(path):
    # Each write is a single atomic statement in autocommit mode.
    return sqlite3.connect(path, isolation_level=None, timeout=10)


def submit(db, request, branch):
    return db.execute("""INSERT INTO inbox(request_id, item, branch) VALUES (?, ?, ?)
                         ON CONFLICT(request_id) DO NOTHING""", (request, ITEM, branch)).rowcount


def redirect(db, request, revision, destination):
    return db.execute("""UPDATE inbox SET branch=?, revision=revision+1
                         WHERE request_id=? AND revision=? AND owner IS NULL""",
                      (destination, request, revision)).rowcount


def claim(db, request, policy, branch, revision, worker):
    return db.execute("""UPDATE inbox SET owner=:worker, claimed_at_branch=:branch,
                         claimed_revision=:revision WHERE request_id=:request
                         AND owner IS NULL""" + GUARDS[policy],
                      dict(worker=worker, branch=branch, revision=revision, request=request)).rowcount


def read(db, request):
    cursor = db.execute("SELECT * FROM inbox WHERE request_id=?", (request,))
    return dict(zip([c[0] for c in cursor.description], cursor.fetchone()))


def race(path, request, policy):
    ready = Barrier(2, timeout=10)

    def attempt(worker):
        with closing(connect(path)) as db:
            ticket = read(db, request)
            if ticket['owner'] is not None:
                raise RuntimeError('Race requires a pending ticket')
            ready.wait()  # Both workers have read it. SQLite serializes the writes.
            changed = claim(db, request, policy, ticket['branch'], ticket['revision'], worker)
            return worker, ticket['branch'], ticket['revision'], changed

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(attempt, ('A', 'B')))


def run(path, request, policy, scenario, origin, other):
    events = []
    with closing(connect(path)) as db:
        db.execute(SCHEMA)

        def save(action, branch, revision, worker, changed):
            events.append(dict(policy=policy, scenario=scenario, origin=origin,
                               action=action, submitted_branch=branch, submitted_revision=revision,
                               worker=worker, changed=changed, **read(db, request)))

        save('open', origin, None, None, submit(db, request, origin))
        first = read(db, request)
        save('correct', other, 1, None, redirect(db, request, 1, other))
        if scenario == 'switch-back':
            save('correct', origin, 2, None, redirect(db, request, 2, origin))
        if scenario in ('switch', 'switch-back'):
            # The offer was issued at the original desk before either correction.
            branch, revision = first['branch'], first['revision']
            save('late-claim', branch, revision, 'A', claim(db, request, policy, branch, revision, 'A'))
        elif scenario == 'race':
            for worker, branch, revision, changed in race(path, request, policy):
                save('race', branch, revision, worker, changed)
            owner = read(db, request)['owner']
            save('retry-claim', other, 2, owner, claim(db, request, policy, other, 2, owner))
            save('retry-open', origin, None, None, submit(db, request, origin))
        else:
            raise ValueError(scenario)
    return events


def simulate():
    rows = []
    with TemporaryDirectory() as folder:
        for scenario in ('switch', 'switch-back', 'race'):
            for policy in GUARDS:
                for start in (0, 1):
                    request = f'{scenario}-{policy}-{start}'
                    rows.extend(run(Path(folder) / (request + '.db'), request, policy, scenario,
                                    BRANCHES[start], BRANCHES[1 - start]))
    return rows


def summary(rows):
    for scenario in ('switch', 'switch-back'):
        for guard in GUARDS:
            late = [r for r in rows if r['action'] == 'late-claim' and
                    r['scenario'] == scenario and r['policy'] == guard]
            accepted = sum(r['changed'] for r in late)
            yield f'{scenario} / {guard} accepted {accepted}/{len(late)} stale offers'
    wins = Counter()
    for row in rows:
        if row['action'] == 'race':
            wins[row['request_id']] += row['changed']
    yield f'{sum(v == 1 for v in wins.values())}/{len(wins)} races had exactly one successful claim'
    for action in ('retry-claim', 'retry-open'):
        retries = [r['changed'] for r in rows if r['action'] == action]
        yield f'{action} changed {sum(retries)}/{len(retries)} tickets'


if __name__ == '__main__':
    records = simulate()
    writer = csv.DictWriter(sys.stdout, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    print(*summary(records), sep='\n', file=sys.stderr)
