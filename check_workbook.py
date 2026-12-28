"""Recalculate variants in a disposable folder using LibreOffice and verify all outputs."""
import csv
import json
import os
from pathlib import Path
import shutil
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from openpyxl import load_workbook
from math import isclose
from build_workbook import read_data

root = Path(__file__).resolve().parent
file = root/'ticket-routing-review.xlsx'
data=read_data(root/'results'/'summary.csv')
bench=[d for d in data if d['split']=='test']
if sys.argv[1:] not in ([], ['--site']):
    raise SystemExit('Usage: python check_workbook.py [--site]')
channel = '' if '--site' in sys.argv else '?utm_source=github&utm_medium=referral'
study = 'https://emblelabs.com/enterprise-ai-agents' + channel
counts = 'https://github.com/emblelabs/support-ticket-routing/blob/bddd48cc3d7753f3ef136f0039b2fd72f99fdd7c/results/summary.csv'
expected_links = {
    ('Benchmark', 'A24'): (study, 'ticket-routing'),
    ('Pilot', 'A23'): (study, 'ticket-routing'),
    ('Source', 'A37'): (counts, None),
    ('Source', 'A39'): (study, 'ticket-routing'),
}
with ZipFile(file) as z:
    assert not any(('macro' in k.lower() or 'vbaproject' in k.lower() or 'externalLinks' in k or 'connections' in k) for k in z.namelist())
    # Count all external relationships, including those not attached to a cell.
    external = []
    for name in z.namelist():
        if name.endswith('.rels'):
            for rel in ET.fromstring(z.read(name)):
                if rel.get('TargetMode') == 'External':
                    assert rel.get('Type') == 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'
                    external.append(rel.get('Target'))
    assert sorted(external) == sorted(target for target, _ in expected_links.values())
    assert all(b'hidden="1"' not in z.read(k) for k in z.namelist() if k.startswith('xl/worksheets/') and k.endswith('.xml'))
    assert len([k for k in z.namelist() if k.startswith('xl/media/')])==1

def same(a,b):
    return a==b or (isinstance(a,(int,float)) and isinstance(b,(int,float)) and isclose(a,b,abs_tol=1e-12))
def check(sh,cell,v):
    actual=sh[cell].value
    assert same(v,actual), (sh.title,cell,v,actual)
def number(value,maxv):
    return type(value) is int and 0<=value<=maxv

def verify(path,budgets,limits,vals):
    wb=load_workbook(path,data_only=True)
    b,p,s=wb.worksheets
    assert [x.title for x in wb]==['Benchmark','Pilot','Source']
    assert all(x.sheet_state=='visible' for x in wb)
    for sh in wb:
        for row in sh:
            assert not any(c.data_type=='e' for c in row), [(c.coordinate,c.value) for c in row]
    for ix,d in enumerate(data,7):
        for j,(key,value) in enumerate(d.items()):
            expected=None
            if value:
                if key in ('split','method') or value=='all': expected=value
                else: expected=float(value)/(100 if key.endswith('_pct') else 1)
            check(s,chr(65+j)+str(ix),expected)
    nfits=0
    valid=all(number(k,3080) for k in budgets)
    for r,d in enumerate(bench,10):
        auto,agree,review,miss=map(int,(d['routed'],d['matched'],d['review'],d['mismatched']))
        for col,v in zip("CDEFG",(auto,agree,review,miss,agree/auto if auto else 'n/a')):
            check(b,col+str(r),v)
        if valid:
            rev,err=budgets
            status='Fits' if review<=rev and miss<=err else 'Over'
            check(b,'H'+str(r),max(0,review-rev))
            check(b,'I'+str(r),max(0,miss-err))
            nfits+=status=='Fits'
        else:
            status='Fix limits'
            for col in 'HI':check(b,col+str(r),None)
        check(b,'J'+str(r),status)
    check(b,'H6',f'{nfits} of 8 fit' if valid else 'Check limits')
    batch,rev,miss=limits
    for r,inputs in enumerate(vals,10):
        a,w,q=inputs
        total=auto=rate=gap1=gap2=None
        if not (number(batch,1000000) and batch and number(rev,batch) and number(miss,batch)):state='Fix limits'
        elif all(x is None for x in inputs):state='Untested'
        elif any(x is None for x in inputs):state='Incomplete'
        elif not all(number(x,batch) for x in inputs):state='Fix counts'
        elif sum(inputs)!=batch:
            state='Fix totals'
            total=sum(inputs)
        else:
            total=batch
            auto=a+w
            rate=a/auto if auto else 'n/a'
            state='Fits' if q<=rev and w<=miss else 'Over'
            gap1=max(0,q-rev)
            gap2=max(0,w-miss)
        for col,v in zip('EFGHIJ',(total,auto,rate,gap1,gap2,state)):
            check(p,col+str(r),v)
    wb.close()

initial=(400,50)
pilot=(3080,400,50)
empty=[(None,None,None)]*3
reported=[(2600,109,371),(2357,39,684),(0,0,3080)]
variants=[
 (initial,pilot,empty),
 (initial,pilot,reported),
 ((371,109),(3080,371,109),reported),
 ((684,39),(3080,684,39),reported),
 ((3080,3080),(3080,3080,3080),reported),
 ((0,0),(3080,0,0),[(3080,0,0),(None,1,2),(1,2,3)]),
 ((0,292),(5,3,1),[(1,1,3),(3,2,0),(4,0,2)]),
 ((None,40),(5,1,0),[(0,0,0),(-1,2,4),(1,1.2,2.8)]),
 ((800,50.5),(6,0,0),[('4',1,1),(10,0,0),(0,6,0)]),
 ((-1,0),(1,1,1),[(1,0,0),(0,0,1),(0,1,0)]),
 ((4000,0),(2,3,1),reported),
 (('400',50),(0,0,0),empty),
 ((2639,26),(None,1,1),empty),
 ((100,3081),(8,None,4),empty),
 ((3080,0),(12,1,'6'),empty),
 ((0,663),(1000000,150000,50000),[(800000,50000,150000),(900000,0,100000),(0,0,1000000)]),
 ((26,273),(12,-1,1),reported),
 ((26,273),(9,1.1,1),reported),
]
book=load_workbook(file)
links = {(sh.title,c.coordinate): (c.hyperlink.target,c.hyperlink.location)
         for sh in book for row in sh for c in row if c.hyperlink}
assert links == expected_links
formulas=[c.value for sh in book for row in sh for c in row if c.data_type=='f']
assert len(formulas)==83
assert [len(sh.data_validations.dataValidation) for sh in book]==[2,4,0]
assert all(v.type=='whole' for sh in book for v in sh.data_validations.dataValidation)
assert all(v.formula2=='$C$6' for v in book['Pilot'].data_validations.dataValidation[1:])
verify(file,*variants[0])
with TemporaryDirectory(dir=root) as tmp:
    folder=Path(tmp)
    out=folder/'recalc'
    out.mkdir()
    paths=[]
    for i,(cap,limits,values) in enumerate(variants):
        wb=load_workbook(file)
        for col,x in zip('CF',cap): wb['Benchmark'][col+'6']=x
        for col,x in zip('CFI',limits): wb['Pilot'][col+'6']=x
        for row,temp in enumerate(values,10):
            for col,x in zip('BCD',temp):wb['Pilot'][col+str(row)]=x
        candidate=folder/f'case-{i}.xlsx'
        wb.save(candidate)
        wb.close()
        paths.append(candidate)
    run(['soffice','--headless','--convert-to','xlsx','--outdir',out,*paths],
        check=True,capture_output=True,timeout=120,env={**os.environ,'TMPDIR':tmp})
    for i,case in enumerate(variants):
        try: verify(out/paths[i].name,*case)
        except AssertionError:
            print('Failing input',i,case)
            raise
print('Verified four source and study links, 24 source rows, 83 formulas, 6 validation rules, 18 recalculated variants, 54 desk outcomes and initial caches.')
