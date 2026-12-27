"""Offline routing benchmark. See PROTOCOL.md. Only --fetch downloads public data."""
from collections import Counter
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import normalize
from sklearn.svm import LinearSVC

COMMIT = "57ec275d8078af65b7731c2a98be812d844a6d6b"
BASE = f"https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/{COMMIT}/banking_data/"
FILES = {"categories.json": "53261da888122daf2d120d925458631d9619e15d82e56052e7a42e535ce32b63",
         "train.csv": "b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b",
         "test.csv": "d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d"}
ROOT = Path(__file__).resolve().parent
TARGETS = (90, 95, 98)


def read(name, fetch):
    path = ROOT / 'raw' / name
    if not path.exists() and fetch:
        with urlopen(BASE + name, timeout=30) as source:
            blob = source.read(2_000_000)
        if sha256(blob).hexdigest() != FILES[name]:
            raise ValueError('Check upstream data before using ' + name)
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(blob)
    blob = path.read_bytes()
    if sha256(blob).hexdigest() != FILES[name]:
        raise ValueError('Unexpected local digest for ' + name)
    if name.endswith('.json'):
        return json.loads(blob)
    return list(csv.DictReader(io.StringIO(blob.decode('utf-8'), newline='')))


def key(row):
    return ' '.join(row['text'].lower().split())


def reserve(row):
    return int(sha256(key(row).encode()).hexdigest(), 16) % 5 == 0


def select(scores, correct, target, minimum=100):
    """Largest qualifying prefix. Never split a group of tied scores."""
    order = np.argsort(-scores, kind='stable')
    values = scores[order]
    ends = np.r_[values[:-1] != values[1:], True]
    size = np.arange(1, len(order) + 1)
    ok = (size >= minimum) & (np.cumsum(correct[order]) * 100 >= target * size)
    valid = np.flatnonzero(ends & ok)
    return float(values[valid[-1]]) if len(valid) else None


def accept(scores, limit):
    return np.zeros(len(scores), dtype=bool) if limit is None else scores >= limit


def predict(train, calibration, test):
    features = FeatureUnion([
        ('word', TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
        ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), sublinear_tf=True, min_df=2))])
    x = normalize(features.fit_transform([r['text'] for r in train]))
    y = np.array([r['category'] for r in train])
    clf = LinearSVC(C=1, dual=True, random_state=42, tol=1e-6, max_iter=10000).fit(x, y)
    for batch in (calibration, test):
        q = normalize(features.transform([r['text'] for r in batch]))
        sim = []
        for i in range(0, q.shape[0], 96):
            mat = (q[i:i + 96] @ x.T).toarray()
            sim.extend(zip(mat.argmax(axis=1), mat.max(axis=1)))
        decision = clf.decision_function(q)
        top = np.sort(decision, axis=1)[:, -2:]
        yield {
            'closest': (y[[i for i, _ in sim]], np.round([s for _, s in sim], 6)),
            'linear': (clf.classes_[decision.argmax(axis=1)], np.round(top[:, 1] - top[:, 0], 6)),
        }


def rate(good, routed):
    return f'{100 * good / routed:.2f}' if routed else ''


def counts(keep, correct):
    routed = int(keep.sum())
    matched = int((keep & correct).sum())
    return dict(total=len(keep), routed=routed, matched=matched, mismatched=routed - matched,
                review=len(keep) - routed, coverage_pct=rate(routed, len(keep)),
                match_pct=rate(matched, routed))


def export(out, name, rows):
    with (out / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def experiment(fetch, out):
    labels = sorted(read('categories.json', fetch))
    original = read('train.csv', fetch)
    test = read('test.csv', fetch)
    if (len(labels) != 77 or len(original) != 10003
            or Counter(r['category'] for r in test) != {cat: 40 for cat in labels}):
        raise ValueError('Unexpected split')
    train = [r for r in original if not reserve(r)]
    calibration = [r for r in original if reserve(r)]
    seen = {key(r) for r in original}
    fresh = np.array([key(r) not in seen for r in test])
    truth = np.array([r['category'] for r in test])
    cal_truth = np.array([r['category'] for r in calibration])
    print(f'Fit {len(train)}, calibration {len(calibration)}, test {len(test)}, overlaps {(~fresh).sum()}')
    cal, held = predict(train, calibration, test)
    runs, queues, decisions = [], [], []
    for name, (pred, scores) in held.items():
        cpred, cscores = cal[name]
        agree, cgood = pred == truth, cpred == cal_truth
        for target in (0, *TARGETS):
            cutoff = select(cscores, cgood, target) if target else 0.0
            routed = accept(scores, cutoff)
            prefix = dict(method=name, target_pct=target or 'all', cutoff=cutoff)
            for split, chosen, correct in [('calibration', accept(cscores, cutoff), cgood),
                                            ('test', routed, agree),
                                            ('test_excluding_overlap', routed[fresh], agree[fresh])]:
                runs.append({**prefix, 'split': split, **counts(chosen, correct)})
            if target != 95:
                continue
            for label in labels:
                assigned, actual = routed & (pred == label), truth == label
                right = int((assigned & actual).sum())
                volume = int(assigned.sum())
                queues.append(dict(method=name, destination=label, routed_here=volume, matched=right,
                                   mismatched=volume - right, match_pct=rate(right, volume),
                                   expected=int(actual.sum()), routed_elsewhere=int((actual & routed & ~assigned).sum()),
                                   sent_for_review=int((actual & ~routed).sum())))
            for i, (p, t, score, is_routed) in enumerate(zip(pred, truth, scores, routed)):
                decisions.append(dict(method=name, test_row=i + 1, reference=t, proposed=p,
                                      score=f'{score:.6f}', seen_in_training=int(not fresh[i]),
                                      action='route' if is_routed else 'review'))
    out.mkdir(exist_ok=True, parents=True)
    export(out, 'summary.csv', runs)
    export(out, 'queues.csv', queues)
    export(out, 'decisions.csv', decisions)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--fetch', action='store_true', help='Fetch missing public CSVs and category list')
    cli.add_argument('--out', default=ROOT / 'replay', type=Path)
    args = cli.parse_args()
    experiment(args.fetch, args.out)
