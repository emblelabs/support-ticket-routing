"""Rebuild the offline comparison with Python 3.12, XlsxWriter and rsvg-convert.
Run python build_workbook.py results/summary.csv emblelabs-breaker.svg
Append --site to build a copy without the GitHub referral tag.
The second file is the official wordmark from https://emblelabs.com/assets/emblelabs-breaker.svg.
This tool only reads local inputs. It writes ticket-routing-review.xlsx in the current folder.
"""
import argparse
import csv
from datetime import datetime
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
import subprocess

import xlsxwriter

SOURCE_SHA = 'b4aeb6f73573c921119061af5b244019cb66b94aeeebe48d74710837ae473e5f'
WORDMARK_SHA = '26d2753cf63a331c0df9eca83a6696479cc8e6ece1577545443a8c9771c365ba'
NAVY, BLUE, TEAL = '#20364B', '#305668', '#105E66'
INK, PAPER, WHITE = '#273E52', '#FBFAF6', '#FFFFFF'
MIST, LINE, EDIT = '#ECF2F1', '#C8D4D5', '#D7EEEE'
AMBER, LIGHT = '#884321', '#FAEEE0'
NUM = '#,##0'
PCT = '0.00%'
LABELS = {'closest':'Closest example', 'linear':'Linear classifier'}
RANGES = {'test':3080, 'test_excluding_overlap':3073, 'calibration':2045}


def read_data(file):
    raw = Path(file).read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('Use the published 27 December 2026 summary.csv.')
    data = list(csv.DictReader(StringIO(raw.decode())))
    if len(data)!=24 or len({(d['method'], d['target_pct'], d['split']) for d in data})!=24:
        raise ValueError('Expected 24 distinct settings across three samples.')
    for d in data:
        n,auto,yes,no,queue = (int(d[k]) for k in ['total','routed','matched','mismatched','review'])
        if not (n==RANGES[d['split']] and n==auto+queue and auto==yes+no and 0<=yes<=auto<=n):
            raise ValueError('Inconsistent count totals.')
        if d['match_pct'] != (f'{100*yes/auto:.2f}' if auto else ''):
            raise ValueError('Inconsistent match rate.')
    return data


def valid(*conditions):
    return 'IFERROR(AND('+','.join(conditions)+'),FALSE)'


def whole(cell, minimum, maximum):
    return f'ISNUMBER({cell}),{cell}=INT({cell}),{cell}>={minimum},{cell}<={maximum}'


def build(csvfile, svgfile, dest, site=False):
    channel = '' if site else '?utm_source=github&utm_medium=referral'
    study = f'https://emblelabs.com/enterprise-ai-agents{channel}#ticket-routing'
    rows = read_data(csvfile)
    svg = Path(svgfile).read_bytes()
    if sha256(svg).hexdigest() != WORDMARK_SHA:
        raise ValueError('Use the original Emble Labs Breaker wordmark.')
    png = subprocess.check_output(['rsvg-convert','-w','598'],input=svg)
    book = xlsxwriter.Workbook(dest, {'strings_to_urls':False})
    book.set_properties(dict(title='Support ticket routing with human review', author='Emble Labs',
                             subject='Compare review capacity and automatic routing mismatches',
                             company='Emble Labs', created=datetime(2026,12,27)))
    b,p,s = (book.add_worksheet(n) for n in ['Benchmark','Pilot','Source'])
    def f(**kwargs):
        return book.add_format(dict(font_name='Calibri',font_size=11,font_color=INK,
                                   valign='vcenter',align='left',bg_color=PAPER) | kwargs)
    def body(bg=PAPER,sz=11,**kwargs):
        return f(text_wrap=True,indent=1,font_size=sz,bg_color=bg,**kwargs)
    mast = f(font_color=TEAL,bold=True,align='right',indent=1,font_size=10)
    paper = f()
    title = body(sz=22,bold=True,font_color=NAVY)
    subtitle = body(sz=11,font_color=BLUE)
    label = body(MIST,10,bold=True,font_color=BLUE)
    edit = f(align='center',bg_color=EDIT,font_color=TEAL,bold=True,font_size=14,
             bottom=2,bottom_color=TEAL,locked=False,num_format=NUM)
    header = f(font_size=10,text_wrap=True,align='center',bg_color=NAVY,font_color=WHITE,bold=True)
    headline = body(sz=13,bold=True,font_color=TEAL)
    hint = body(MIST,11,font_color=BLUE)
    note = body(sz=10,font_color=BLUE)
    label2 = body(sz=12,bold=True,font_color=NAVY)
    verdict = f(font_size=15,bold=True,bg_color=NAVY,font_color=WHITE,align='center')
    put = f(align='center',font_size=11,bottom=1,bottom_color=LINE,bold=True,font_color=NAVY,
            bg_color=MIST)
    over = book.add_format({'bg_color':LIGHT,'font_color':AMBER})
    fits = book.add_format({'bg_color':EDIT,'font_color':TEAL})
    bad = book.add_format({'bg_color':'#F9DDCE','font_color':'#802E15'})
    def data(kind,row,align='center',bold=False,sz=11,highlight=False):
        return f(font_size=sz,align=align,indent=1 if align=='left' else 0,
                 bg_color=('#E6F0F0' if highlight else WHITE if row%2==0 else '#F4F7F6'),
                 font_color=TEAL if highlight else INK,bottom=1,bottom_color=LINE,
                 num_format=kind,bold=bold)
    def span(sh,r,a,z,value,style,high=None):
        if high: sh.set_row(r-1,high)
        if a==z: sh.write(r-1,a,value,style)
        else: sh.merge_range(r-1,a,r-1,z,value,style)
    def example(sh, row, end, text):
        link = body(MIST, 10, font_color=TEAL, bold=True, underline=True)
        span(sh, row, 0, end, '', link, 22)
        sh.write_url(row-1, 0, study, link, text)
    def init(sh,idx,widths,bottom,heading,lead,marker,freeze):
        sh.set_tab_color([TEAL, '#5688A0', NAVY][idx-1])
        sh.hide_gridlines(2)
        sh.set_landscape()
        sh.set_paper(9)
        sh.fit_to_pages(1,1)
        sh.center_horizontally()
        sh.set_margins(left=.27,right=.27,top=.29,bottom=.45)
        sh.set_footer('&LEmble Labs    /    27 December 2026&R'+sh.name+'     '+str(idx)+' of 3',{'margin':.19})
        sh.print_area(0,0,bottom-1,len(widths)-1)
        sh.set_zoom(90 if idx!=3 else 85)
        sh.freeze_panes(freeze,0)
        for col,w in enumerate(widths):
            sh.set_column(col,col,w)
        for r in range(bottom):
            sh.set_row(r,15)
            for col in range(len(widths)): sh.write_blank(r,col,None,paper)
        end=len(widths)-1
        span(sh,1,0,2,'',paper,33)
        sh.insert_image('A1','emblelabs-breaker.png',dict(image_data=BytesIO(png),
                        x_offset=10,y_offset=11,x_scale=.25,y_scale=.25,description='Emble Labs'))
        span(sh,1,3,end,marker,mast)
        span(sh,2,0,end,heading,title,31)
        span(sh,3,0,end,lead,subtitle,26)
        sh.set_row(3,5)
    def validation(sh,where,minimum=0,maximum=3080):
        sh.data_validation(where,{'validate':'integer','criteria':'between','minimum':minimum,'maximum':maximum,
            'input_title':'Whole counts only','input_message':'Enter a count for the whole batch.',
            'error_title':'Check this count','error_message':'Use whole counts within the batch size.',
            'error_type':'stop','ignore_blank':True})
    def flags(sh,area):
        for word,style in [('Fits',fits),('Over',over),('Fix limits',bad),('Fix totals',bad),('Fix counts',bad)]:
            sh.conditional_format(area, {'type':'cell','criteria':'==','value':'"'+word+'"','format':style})
    widths=[21,13,12,12,12,13,13,13,13,16]
    init(b,1,widths,24,'Would your review queue fit?',
         'Change the two teal counts for this batch of 3,080 requests. A setting fits only if both counts are within your limits.',
         '01     /     BANKING77     •     SUPPORT TICKET ROUTING',9)
    span(b,5,0,9,'Your limits for the published test',headline,23)
    span(b,6,0,1,'Maximum reviews',label,31)
    b.write_number('C6',400,edit)
    span(b,6,3,4,'Maximum mismatches',label)
    b.write_number('F6',50,edit)
    span(b,6,6,6,'Settings',label)
    span(b,6,7,9,'',verdict)
    validation(b,'C6')
    validation(b,'F6')
    caps=valid(whole('$C$6',0,3080),whole('$F$6',0,3080))
    b.write_formula('H6','=IF('+caps+',COUNTIF(J10:J17,"Fits")&" of 8 fit","Check limits")',verdict,'0 of 8 fit')
    span(b,7,0,9,'The two gap columns show how far each count exceeds your limit. A zero means that count fits.',note,18)
    b.set_row(7,6)
    b.set_row(8,32)
    b.write_row('A9',['Routing method','Calibration\ntarget','Auto\nrouted','Auto\nmatches','Sent for\nreview','Auto\nmismatches',
                     'Auto\nmatch rate','Review\ngap','Mismatch\ngap','Both limits'],header)
    source_map={}
    for r,d in enumerate(rows,7):
        source_map[(d['split'],d['method'],d['target_pct'])]=r
    tests=[d for d in rows if d['split']=='test']
    for n,d in enumerate(tests,10):
        b.set_row(n-1,23)
        b.write(f'A{n}',LABELS[d['method']],data('General',n,'left',True))
        b.write(f'B{n}','Route all' if d['target_pct']=='all' else d['target_pct']+'%',data('General',n))
        q=source_map['test',d['method'],d['target_pct']]
        for dst,src,key in [('C','F','routed'),('D','G','matched'),('E','I','review'),('F','H','mismatched')]:
            b.write_formula(f'{dst}{n}',f'=Source!{src}{q}',data(NUM,n,bold=dst in 'EF'),int(d[key]))
        routed=int(d['routed'])
        b.write_formula(f'G{n}',f'=IF(C{n}=0,"n/a",D{n}/C{n})',data(PCT,n),int(d['matched'])/routed if routed else 'n/a')
        for dst,src,lim,num,key in [('H','E','C',400,'review'),('I','F','F',50,'mismatched')]:
            gap=max(0,int(d[key])-num)
            b.write_formula(f'{dst}{n}',f'=IF({caps},MAX(0,{src}{n}-${lim}$6),"")',data(NUM,n),gap)
        b.write_formula(f'J{n}',f'=IF({caps},IF(H{n}+I{n}=0,"Fits","Over"),"Fix limits")',put,'Over')
    flags(b,'J10:J17')
    b.set_row(17,7)
    span(b,19,0,9,'What changed between the last two rows?',headline,23)
    span(b,20,0,9,'Raising the linear classifier’s target from 95% to 98% sent 313 more requests to review. Of those, 70 automatic assignments had disagreed with the reference label and 243 had matched.',hint,36)
    span(b,21,0,9,'A target is set on the calibration sample. The match rate here uses only automatic assignments on the separate test sample. “n/a” means every request went to review. That row can fit both limits without automating anything.',note,32)
    span(b,22,0,9,'Next    /    Compare your current desk and two candidates on Pilot. See Source for all 24 published rows and attribution.',label2,25)
    span(b,23,0,9,'PolyAI BANKING77  ·  CC BY 4.0  ·  Emble Labs calculations  ·  Illustrative limits. Matches measure agreement with labels, not the quality of service.',note,21)
    example(b, 24, 9, 'See how Emble Labs tested routing on 3,080 sample requests')
    pwidth=[21,13,13,13,12,12,13,13,13,16]
    init(p,2,pwidth,25,'Which teams can meet both limits?',
         'Use one held-back batch for all three teams. Enter only counts in teal cells. Leave an untested row blank.',
         '02     /     YOUR PILOT     •     CURRENT DESK AND TWO CANDIDATES',9)
    span(p,5,0,9,'Set the batch size and limits before the test',headline,23)
    span(p,6,0,1,'Requests in the batch',label,31)
    span(p,6,3,4,'Maximum reviews',label)
    span(p,6,6,7,'Maximum mismatches',label)
    for cell,n in [('C6',3080),('F6',400),('I6',50)]:
        p.write_number(cell,n,edit)
    span(p,6,9,9,'',label)
    validation(p,'C6',1,1000000)
    for cell in ['F6','I6','B10:D12']:validation(p,cell,0,'=$C$6')
    span(p,7,0,9,'Start with the BANKING77 batch or change all three settings for your own sample. These inputs are separate from Benchmark.',note,23)
    p.set_row(7,6)
    p.set_row(8,32)
    p.write_row('A9',['Team','Auto\nmatches','Auto\nmismatches','Sent for\nreview','Total\nentered','Auto\nrouted','Auto\nmatch rate',
                     'Review\ngap','Mismatch\ngap','Both limits'],header)
    limits=valid(whole('$C$6',1,1000000),whole('$F$6',0,'$C$6'),whole('$I$6',0,'$C$6'))
    for n,name in enumerate(['Current desk','Candidate A','Candidate B'],10):
        p.set_row(n-1,28)
        p.write(f'A{n}',name,data('General',n,'left',True))
        for col in 'BCD':
            p.write_blank(f'{col}{n}',None,edit)
        counts=valid(*(whole(f'{col}{n}',0,'$C$6') for col in 'BCD'))
        line=f'B{n}:D{n}'
        total=f'=IF(AND({limits},{counts}),SUM({line}),"")'
        p.write_formula(f'E{n}',total,data(NUM,n),'')
        status=(f'=IF(NOT({limits}),"Fix limits",IF(COUNTBLANK({line})=3,"Untested",IF(COUNTBLANK({line})>0,'
                f'"Incomplete",IF(NOT({counts}),"Fix counts",IF(E{n}<>$C$6,"Fix totals",IF(AND(D{n}<=$F$6,C{n}<=$I$6),"Fits","Over"))))))')
        p.write_formula(f'J{n}',status,put,'Untested')
        for col,expr,fmt in [('F',f'B{n}+C{n}',NUM),('G',f'IF(F{n}=0,"n/a",B{n}/F{n})',PCT),
                          ('H',f'MAX(0,D{n}-$F$6)',NUM),('I',f'MAX(0,C{n}-$I$6)',NUM)]:
            p.write_formula(f'{col}{n}',f'=IF(OR(J{n}="Fits",J{n}="Over"),{expr},"")',data(fmt,n),'')
    flags(p,'J10:J12')
    p.set_row(12,7)
    span(p,14,0,9,'Run a fair comparison',headline,25)
    for n,(stage,copy) in enumerate([
        ('01    Freeze the labels','Agree on one reference queue per request before anyone sees the results. Give every team the same inputs without the answer key.'),
        ('02    Count once','Count each automatic assignment as a match or mismatch. Put requests left for a person in the review column, regardless of what the reviewer later decided.'),
        ('03    Check the gaps','A row must add up to the batch size. Enter zero explicitly. A row showing “n/a” routed nothing automatically. It can still fit if you can review the entire batch.'),
        ('04    Inspect the misses','Ask each team to walk through one disputed route and one case they held for a person. Who takes over, and how long does the sender wait?')],15):
        span(p,n,0,1,stage,body(MIST,11,bold=True,font_color=TEAL),38)
        span(p,n,2,9,copy,body(WHITE,11))
    p.set_row(18,8)
    span(p,20,0,9,'Check the worksheet with a real benchmark row',headline,23)
    span(p,21,0,9,'For the linear classifier at 95%, type 2,600 matches, 109 mismatches and 371 reviews. At the starting limits the desk can handle the reviews, but automatic mismatches exceed the limit by 59.',hint,34)
    span(p,22,0,9,'Only compare rows that used the same requests and labels. A fit says nothing about time saved, reviewer accuracy or safety. Do not put customer names, ticket text or account details in this file.',note,31)
    example(p, 23, 9, 'Try your review limits in the Emble Labs routing demo')
    for n in (24,25):p.set_row(n-1,3)
    init(s,3,[13,10,12,24,10,10,10,12,10,11,11],39,'Where the counts came from',
         'All rows from summary.csv. The eight shaded test rows feed Benchmark. Targets apply on calibration data. A blank rate means there were no automatic assignments.',
         '03     /     SOURCE     •     POLYAI BANKING77',6)
    span(s,5,0,10,'Method, threshold and observed counts',headline,20)
    s.set_row(5,23)
    s.write_row('A6',['Method','Target','Cutoff','Split','Total','Routed','Matches','Mismatch','Review','Coverage','Match %'],header)
    for n,d in enumerate(rows,7):
        s.set_row(n-1,14.5)
        for k,key in enumerate(d):
            x=d[key]
            fmt='General'
            if key in ('total','routed','matched','mismatched','review'):
                x,fmt=int(x),NUM
            elif key=='cutoff' and x:x,fmt=float(x),'0.000000'
            elif key in ('match_pct','coverage_pct','target_pct') and x not in ('','all'):
                x,fmt=float(x)/100,'0%' if key=='target_pct' else '0.00%'
            s.write(n-1,k,x,data(fmt,n,'left' if k in [0,3] else 'center',sz=9,highlight=d['split']=='test'))
    s.set_row(30,4)
    span(s,32,0,10,'Study design and attribution',headline,20)
    for n,(info,height) in enumerate([
        ('Calibration used 2,045 training rows. The official test has 40 English requests for each of 77 intents. The overlap check removes seven normalized matches to training. Thresholds are model scores, not probabilities. A blank cutoff means no threshold qualified.',26),
        ('PolyAI BANKING77 by Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić (2020). Dataset licensed under CC BY 4.0. Emble Labs added predictions, thresholds and summaries on 27 December 2026. No endorsement implied.',26),
        ('Dataset    huggingface.co/datasets/PolyAI/banking77     •     License    creativecommons.org/licenses/by/4.0/     •     Paper    arxiv.org/abs/2003.04807',18),
        ('Source    github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data',17),
        ('Counts    github.com/emblelabs/support-ticket-routing/blob/bddd48cc3d7753f3ef136f0039b2fd72f99fdd7c/results/summary.csv',17),
        ('Label disagreements can reflect ambiguity. Each method used the same public split. No customer rollout, actual review decisions, costs or business outcomes were measured.',20)
    ],33):
        span(s,n,0,10,info,body(PAPER,9.5,font_color=BLUE),height)
        if n == 37:
            url = 'https://' + info.split()[-1]
            link = body(PAPER, 9.5, font_color=TEAL, underline=True)
            s.write_url('A37', url, link, info)
    example(s, 39, 10, 'Read the Emble Labs analysis of the published counts')
    book.close()


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('csvfile')
    parser.add_argument('svgfile')
    parser.add_argument('--site', action='store_true', help='omit GitHub referral tag')
    args = parser.parse_args()
    build(args.csvfile, args.svgfile, 'ticket-routing-review.xlsx', site=args.site)
