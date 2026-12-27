"""Verify the public paired comparison locally. See the main README for data credits."""
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'skills/ticket-routing-audit/scripts'))
from compare import score

source = ROOT / 'results/decisions.csv'
if hashlib.sha256(source.read_bytes()).hexdigest() != 'ef0678f86e6e764149e213f32696298109ac7407fcb6eaa8d9c3ca7dc8f0e67a':
    raise ValueError('Expected the original public routing decisions.')
key = {}
runs = {'closest':{},'linear':{}}
with source.open(encoding='utf8', newline='') as f:
    for row in csv.DictReader(f):
        run = runs[row['method']]
        ticket = row['test_row']
        if ticket in run or key.setdefault(ticket,row['reference']) != row['reference']:
            raise ValueError('Unexpected key or duplicate.')
        run[ticket] = row['proposed'] if row['action'] == 'route' else 'REVIEW'
print(json.dumps(score(key,runs['closest'],runs['linear'],400,50),indent=2))
