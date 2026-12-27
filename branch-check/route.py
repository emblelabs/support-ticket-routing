"""Score saved replies, or collect one local run in an unused file."""
import argparse
from collections import Counter
from contextlib import closing
import csv
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import socket
import subprocess
import sys
import time

SOURCE = Path(__file__).parent
MODEL_SHA = '9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031'
HOST = '127.0.0.1'
BRANCHES = ('Taman Jaya', 'Taman Indah')
MAPS = {
    'original': {'A': BRANCHES[0], 'B': BRANCHES[1], 'ASK': 'ASK'},
    'reversed': {'A': BRANCHES[1], 'B': BRANCHES[0], 'ASK': 'ASK'},
}
SCHEMA = {'type':'object', 'properties':{'choice':{'type':'string','enum':['A','B','ASK']}},
          'required':['choice'], 'additionalProperties':False}


def prompt(order, message):
    mapping = MAPS[order]
    return ('A shopper wants a stock check for a 20-pack of waterproof plasters. '
            'We asked which one branch should check it. Read the answer in English or Malay. '
            'Pick the requested branch. If neither branch or no clear choice, return ASK. '
            f'A = {mapping["A"]}. B = {mapping["B"]}. ASK = do not assign yet. '
            'Reply with a JSON object containing only choice.\nShopper: ' + message)


def messages():
    with (SOURCE/'messages.csv').open(encoding='utf8', newline='') as source:
        rows = list(csv.DictReader(source))
    if len(rows) != 40 or [r['case'] for r in rows] != [f'C{i:02d}' for i in range(1,41)]:
        raise ValueError('Expected exactly C01 to C40')
    return rows


def ask(port, order, message):
    body = dict(model='branch', temperature=0, seed=42, max_tokens=40, json_schema=SCHEMA,
                messages=[dict(role='user',content=prompt(order,message))],cache_prompt=False)
    with closing(HTTPConnection(HOST,port,timeout=30)) as c:
        c.request('POST','/v1/chat/completions',json.dumps(body),{'Content-Type':'application/json'})
        response = c.getresponse()
        if response.status != 200:
            return {'status':'http_error'}
        choice = json.load(response)['choices'][0]
        return dict(status=choice['finish_reason'],output=choice['message']['content'])


def generate(model, dest):
    rows = messages()
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:
        raise ValueError('Wrong model')
    with socket.socket() as s:
        s.bind((HOST,0))
        port = s.getsockname()[1]
    args = ['llama-server','-m',str(model),'--host',HOST,'--port',str(port),'--alias','branch',
            '-c','2048','-np','1','--reasoning','off','--no-cache-prompt','--no-webui']
    proc = subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(90):
            if proc.poll() is not None:
                raise RuntimeError('Local server stopped')
            try:
                with closing(HTTPConnection(HOST,port,timeout=2)) as c:
                    c.request('GET','/health')
                    if c.getresponse().status==200:
                        break
            except (OSError,HTTPException):
                pass
            time.sleep(0.5)
        else:
            raise RuntimeError('Local server unavailable')
        with dest.open('x',encoding='utf8') as f:
            for order in MAPS:
                for row in rows:
                    try:
                        result = ask(port,order,row['message']) if proc.poll() is None else {'status':'unavailable'}
                    except (OSError,HTTPException,KeyError,TypeError,IndexError,ValueError):
                        result = {'status':'request_error'}
                    f.write(json.dumps(dict(case=row['case'],order=order,**result))+'\n')
                    f.flush()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def decode(reply):
    if reply.get('status')!='stop':
        return 'UNKNOWN'
    try:
        out=json.loads(reply['output'])
        if isinstance(out,dict) and set(out)=={'choice'}:
            return MAPS[reply['order']][out['choice']]
    except (KeyError,TypeError,ValueError):
        pass
    return 'UNKNOWN'


def evaluate(saved):
    inputs = messages()
    with (SOURCE/'key.csv').open(encoding='utf8',newline='') as f:
        key = list(csv.DictReader(f))
    if [{k:r[k] for k in ('case','message')} for r in key]!=inputs:
        raise ValueError('Key and messages must match')
    replies={}
    ids={r['case'] for r in inputs}
    for raw in saved:
        item=json.loads(raw)
        pair=item['case'],item['order']
        if pair in replies or pair[0] not in ids or pair[1] not in MAPS:
            raise ValueError('Unexpected or repeated observation')
        replies[pair]=decode(item)
    for row in key:
        message = row['message']
        original, reverse = [replies.get((row['case'],k),'UNKNOWN') for k in MAPS]
        both = original if original==reverse else 'REVIEW'
        if 'UNKNOWN' in (original,reverse):
            both = 'UNKNOWN'
        yield dict(**row, last_named=max(BRANCHES,key=message.rindex),
                   original=original, reversed=reverse, agreement=both)


def measures(rows):
    for rule in ['last_named','original','reversed','agreement']:
        counts=Counter()
        pairs=Counter()
        for row in rows:
            dest, answer = row[rule], row['expected']
            if answer=='ASK':
                counts['unresolved_assigned' if dest in BRANCHES else 'unresolved_held']+=1
            elif dest==answer:
                counts['correct']+=1
                pairs[row['language'],row['theme'],answer]+=1
            else:
                counts['wrong' if dest in BRANCHES else 'withheld']+=1
            counts['unknown']+=int(dest=='UNKNOWN')
        names=['correct','wrong','withheld','unresolved_assigned','unresolved_held','unknown']
        yield dict(rule=rule,**{n:counts[n] for n in names},pairs_correct=sum(x==2 for x in pairs.values()))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('responses', type=Path)
    parser.add_argument('--generate',type=Path,metavar='GGUF')
    args=parser.parse_args()
    if args.generate:
        generate(args.generate,args.responses)
    with args.responses.open(encoding='utf8') as data:
        rows=list(evaluate(data))
    writer=csv.DictWriter(sys.stdout, fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    print(json.dumps(list(measures(rows)),indent=2),file=sys.stderr)
