"""Local preflight. Run from the upstream root. Execute trusted task code only."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from collections import Counter

scripts = Path('skills/game2sim/scripts')
sys.path.insert(0, str(scripts.resolve()))
import trials


def contract(card):
    seeds = card['seeds']
    if len(set(seeds)) != len(seeds) or len(seeds)<16 or any(type(s)!=int for s in seeds):
        raise ValueError('need >=16 distinct integer seeds')
    return {**{k:v for k,v in card.items() if k not in ('id','robot','on_github')},
            'seeds':sorted(seeds), 'prohibited_events':sorted(card['prohibited_events'])}


def coverage(card, rows):
    plans = trials.conditions_of(card)
    keys = Counter()
    for row in rows:
        seed = int(row['seed'])
        if seed not in card['seeds']:
            continue
        c = row['condition']
        if (row['task_id'] != card['id'] or c not in plans or row['plan'] != plans[c][0]
                or trials.crashed(row)):
            raise ValueError(f"invalid row {c} seed {seed}")
        keys[c,seed,int(row['trial'])] += 1
    repeats = 1 + max((k[2] for k in keys), default=0)
    if repeats < 1 or len(keys)!=len(plans)*len(card['seeds'])*repeats or any(
            k[2]<0 or n!=1 for k,n in keys.items()):
        raise ValueError('missing, duplicate or invalid trial indices')
    return keys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('entries',nargs='+',help='MODEL=folder')
    p.add_argument('--single',action='store_true',help='single-folder diagnostic only')
    p.add_argument('--execute',action='store_true',help='run trusted tasks and exact replay')
    args = p.parse_args()
    entries = [e.split('=',1) for e in args.entries]
    models = [''.join(m.casefold().split()) for m,d in entries]
    if (len(entries)!=1 if args.single else len(entries)<3) or not all(models) or len(set(models))!=len(entries):
        p.error('use distinct model names and at least three folders, or --single for one')
    cards = [json.loads((Path(d)/'task.json').read_text()) for m,d in entries]
    if len({t['id'] for t in cards})!=len(cards):
        p.error('duplicate task ID')
    base = contract(cards[0])
    for card in cards[1:]:
        other = contract(card)
        if other!=base:
            p.error(card['id']+' differs in '+str(sorted(k for k in base.keys()|other.keys() if base.get(k)!=other.get(k))))
    print('# Local evidence draft', subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),sys.version.split()[0])
    print('Single diagnostic' if args.single else 'Declared models only. Verify bodies, scenes and actions manually.')
    reference = None
    for (model,d),card in zip(entries,cards):
        print('##',model,d,flush=True)
        def run(script,*flags):
            command = [sys.executable,str(scripts/script),d,*flags]
            print('    python',*command[1:],flush=True)
            subprocess.run(command,check=True)
        if args.execute:
            run('run_trials.py','--again')
        path = Path(d)/'results/trials.csv'
        rows = trials.read_rows(path)
        keys = coverage(card, rows)
        if reference is not None and reference!=keys:
            p.error('unpaired repeat indices')
        reference = keys
        print(len(keys),'declared rows;',len(rows)-len(keys),'extra rows; CSV SHA256',hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
        if args.execute:
            run('check_task.py','--strict')
            run('run_trials.py','--replay')
    print('PASS', 'strict check and replay' if args.execute else 'table coverage only')


if __name__=='__main__':
    main()
