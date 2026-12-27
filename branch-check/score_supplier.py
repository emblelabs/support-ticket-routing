"""Prepare or check a 40-message supplier exercise offline. Python 3.10+.

python3 -B score_supplier.py prepare supplier.zip
python3 -B score_supplier.py score responses.csv --out report.csv

Keep the buyer's source files separate from supplier returns. Review evidence
with the supplier before drawing conclusions. The CSV reports stated outcomes
only. Paired rows cover both mention orders for the same named destination.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
KEY_HASH = '756b0ce53031569043295ffc6eb3c5a32c46a8aee0db5bea5f70ef751872815c'
LABELS = ('Taman Jaya', 'Taman Indah', 'HOLD')
VERDICTS = ('CORRECT', 'WRONG', 'HELD', 'UNKNOWN')
HEADER = ['case', 'outcome']


def reference():
    raw = (ROOT / 'key.csv').read_text(encoding='utf8')
    if sha256(raw.encode()).hexdigest() != KEY_HASH:
        raise ValueError('Restore the published key.csv for this exercise.')
    return list(csv.DictReader(StringIO(raw)))


def prepare(destination):
    key = reference()
    messages = (ROOT / 'messages.csv').read_text(encoding='utf8')
    if list(csv.reader(StringIO(messages))) != [['case', 'message']] + [
            [row['case'], row['message']] for row in key]:
        raise ValueError('Restore the matching messages.csv.')
    responses = 'case,outcome\n' + ''.join(row['case'] + ',\n' for row in key)
    files = {'supplier.md': (ROOT / 'supplier.md').read_text(encoding='utf8'),
             'messages.csv': messages, 'responses.csv': responses}
    with ZipFile(destination, 'x') as archive:
        for name, text in files.items():
            info = ZipInfo(name, (2026, 12, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, text.encode('utf8'))


def submitted(path, ids):
    # Never echo arbitrary file contents into the terminal or report.
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError('Use a regular responses.csv up to 64 KiB.')
    answers = {}
    ignored = 0
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f, strict=True)
        if next(reader, []) != HEADER:
            raise ValueError('Use the original case,outcome headings.')
        for row in reader:
            if not row:
                continue
            case = row[0].strip()
            if case not in ids:
                ignored += 1
                continue
            value = row[1].strip() if len(row) == 2 else ''
            answers[case] = value if case not in answers and value in LABELS else 'UNKNOWN'
    return answers, ignored


def evaluate(path):
    key = reference()
    values, ignored = submitted(path, {row['case'] for row in key})
    rows, pairs = [], defaultdict(list)
    for row in key:
        case, lang = row['case'], row['language']
        wanted = 'HOLD' if row['expected'] == 'ASK' else row['expected']
        actual = values.get(case, 'UNKNOWN')
        if actual == 'UNKNOWN':
            result = 'UNKNOWN'
        elif actual == 'HOLD':
            result = 'HELD'
        else:
            result = 'CORRECT' if actual == wanted else 'WRONG'
        kind = 'unresolved' if wanted == 'HOLD' else 'named'
        entry = dict(group=kind, cases=case, language=lang, expected=wanted,
                     observed=actual, result=result)
        rows.append(entry)
        if kind == 'named':
            pairs[lang, row['theme'], wanted].append(entry)

    for (lang, _, wanted), (a, b) in pairs.items():
        # A known wrong branch remains visible even if the other response is absent.
        verdict = next(x for x in ('WRONG', 'UNKNOWN', 'HELD', 'CORRECT')
                       if x in (a['result'], b['result']))
        rows.append(dict(group='pair', cases=a['cases'] + ' / ' + b['cases'],
                         language=lang, expected=wanted,
                         observed=a['observed'] + ' / ' + b['observed'], result=verdict))
    return rows, ignored


def summary(rows, ignored):
    for kind in ('named', 'unresolved', 'pair'):
        counts = Counter(r['result'] for r in rows if r['group'] == kind)
        yield f'{kind} ({sum(counts.values())})  ' + '  '.join(f'{v} {counts[v]}' for v in VERDICTS)
    yield 'HELD means an explicit pause. It is intended on unresolved cases.'
    yield 'UNKNOWN includes missing, invalid and repeated entries.'
    yield 'Pair priority is WRONG, UNKNOWN, HELD, then both CORRECT.'
    if ignored:
        yield f'Ignored {ignored} rows with unrecognized IDs. Check the original file.'


def report(rows, stream):
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    tasks = parser.add_subparsers(dest='command', required=True)
    tasks.add_parser('prepare').add_argument('packet', type=Path)
    score = tasks.add_parser('score')
    score.add_argument('responses', type=Path)
    score.add_argument('--out', type=Path, help='Unused report filename. Default is standard output.')
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            prepare(args.packet)
            print('Prepared a supplier ZIP with instructions, 40 messages and a blank response sheet.')
            return
        rows, ignored = evaluate(args.responses)
        if args.out:
            with args.out.open('x', encoding='utf8', newline='') as f:
                report(rows, f)
        else:
            report(rows, sys.stdout)
        print(*summary(rows, ignored), sep='\n', file=sys.stderr)
    except FileExistsError:
        parser.error('Choose a new output filename.')
    except (OSError, UnicodeError, csv.Error):
        parser.error('Check local files and UTF-8 CSV formatting.')
    except ValueError as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
