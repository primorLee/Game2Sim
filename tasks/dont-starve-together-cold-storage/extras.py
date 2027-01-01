"""Out-of-schedule checks, isolated from the Game2Sim trial table."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import sys
import hashlib
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from audit import load


def holdout():
    return [('unseen',i,'win',[],False) for i in range(200,264)]


def collect(folder,out):
    rows=[]
    for name,seed,plan,off,alternate in schedule():
        path=folder/filename(plan,seed,off,alternate)
        d,r=load(path)
        ev=r['events']
        if ev[0]['seed']!=seed or ev[0][FLAG]!=alternate or json.loads(str(d[OFF]))!=off:
            raise ValueError('wrong settings '+str(path))
        rows.append(dict(group=name,seed=seed,plan=plan,end=r['notes'],ok=int(r['completed']),
                         timeout=int(r['timed_out']),seconds=r['seconds'],score=r['benchmark_score'],
                         **inspect(d,r),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for group in sorted(set(v['group'] for v in rows)):
        block=[v for v in rows if v['group']==group]
        print(group,sum(v['ok'] for v in block),'/',len(block))


def simulate(folder):
    from env.trial import run
    from env.kit import stop
    try:
        for name,seed,plan,off,alternate in schedule():
            dest=folder/filename(plan,seed,off,alternate)
            if dest.exists():
                raise FileExistsError('Choose an empty output folder for a fresh run')
            r=run(plan,seed,off,record=dest,**{FLAG:alternate})
            print(name,seed,r['notes'],flush=True)
    finally:
        stop()


FLAG='twin'
OFF='disabled'


def schedule():
    return (holdout()+[('twin',i,'win',[],True) for i in range(16)]+
            [('omit_allowed',i,'shortcut',['full_load'],False) for i in range(16)])


def filename(plan,seed,off,twin):
    suffix=''.join('-'+s for s in off)+('-twin' if twin else '')
    return f'{plan}{suffix}-{seed}.npz'


def inspect(d,r):
    stored=[e for e in r['events'] if e['event']=='stored']
    return dict(packed=len(stored),salt='+'.join(sorted(e['item'] for e in stored if e['slot']<2)),
                weakest_days=round(min((v for e in r['events'] if 'margin_days' in e
                                        for v in e['margin_days'].values()),default=0.),6),
                peak_N=round(float(d['button'][:,1].max()),4))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['run','summarize'])
    parser.add_argument('--folder',type=Path,default=ROOT/'recordings/extra')
    parser.add_argument('--csv',type=Path,default=ROOT/'recordings/robustness.csv')
    arg=parser.parse_args()
    if arg.mode=='run':
        simulate(arg.folder)
    else:
        collect(arg.folder,arg.csv)
