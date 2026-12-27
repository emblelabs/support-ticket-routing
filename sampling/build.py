"""Build the standalone reviewer from pinned public results and Emble's wordmark."""
import base64
from hashlib import sha256
import json
from pathlib import Path
import sys
from audit import routing_rows

root = Path(__file__).resolve().parent


def build(mark):
    if sha256(mark).hexdigest() != '26d2753cf63a331c0df9eca83a6696479cc8e6ece1577545443a8c9771c365ba':
        raise ValueError('Expected the original Emble Labs Breaker wordmark.')
    data = routing_rows((root.parent/'results/decisions.csv').read_bytes())
    rows = [r for r in data if r['seen_in_training']=='0' and r['action']=='route']
    labels = sorted({r[k] for r in rows for k in ('proposed','reference')})
    records = [[int(r['test_row']), labels.index(r['proposed']), labels.index(r['reference'])] for r in rows]
    if len({r[0] for r in records}) != 2702 or sum(p != a for _,p,a in records) != 109:
        raise ValueError('Unexpected BANKING77 result.')
    text = (root/'template.html').read_text(encoding='utf8')
    for key, val in {
        'MARK': base64.b64encode(mark).decode(),
        'MATH': (root/'plan.js').read_text(encoding='utf8'),
        'ROWS': json.dumps(records, separators=(',',':')),
        'NAMES': json.dumps(labels).replace('<',r'\u003c')
    }.items():
        token = '{{'+key+'}}'
        assert text.count(token) == 1
        text = text.replace(token, val)
    return text.encode('utf8')


if __name__ == '__main__':
    Path('ticket-review.html').write_bytes(build(Path(sys.argv[1]).read_bytes()))
