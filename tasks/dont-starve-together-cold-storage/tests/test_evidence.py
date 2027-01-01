"""Read each table row and inspect its own trace without a simulator."""
import csv
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT/'results/trials.csv').open(encoding='utf-8-sig') as stream:
            cls.rows=list(csv.DictReader(stream))
        cls.card=json.loads((ROOT/'task.json').read_text())

    def test_paired_schedule(self):
        starts=set()
        self.assertEqual(len(self.rows),64)
        for seed in self.card['seeds']:
            rows=[r for r in self.rows if int(r['seed'])==seed]
            self.assertEqual({r['condition'] for r in rows},{'win','lose','lose_rule_off','shortcut'})
            self.assertEqual(len({r['start'] for r in rows}),1)
            starts.add(rows[0]['start'])
        self.assertEqual(len(starts),16)

    def test_no_skipped_events(self):
        for row in self.rows:
            trace=ROOT/'results/traces'/f"{row['condition']}-{row['seed']}-0.jsonl"
            self.assertEqual(trace.relative_to(ROOT).as_posix(),row['trace_ref'])
            e=[json.loads(line) for line in trace.read_text().splitlines()]
            case=row['condition']
            self.assertEqual(e[0]['event'],'reset')
            self.assertEqual(e[0]['seed'],int(row['seed']))
            self.assertEqual(e[-1]['event'],row['notes'])
            self.assertEqual(e[-1]['t'],float(row['seconds']))
            self.assertEqual([v['t'] for v in e],sorted(v['t'] for v in e))
            self.assertEqual(bool(row['prohibited_action']),case=='shortcut')
            self.assertEqual(row['completed']=='1',case in ('win','lose_rule_off'))
            self.assertEqual(row['timed_out']=='1',case=='lose' and self.card['tested_rule']=='dark_decay')
            self.specific(row,e)

    def test_record_checksums_present(self):
        state_files=sorted((ROOT/'results/states').glob('win-*.npz'))
        self.assertEqual({p.stem for p in state_files},{f'win-{n}' for n in range(16)})
        audit=json.loads((ROOT/'results/audit.json').read_text())
        self.assertEqual(audit['inspected'],64)
        self.assertEqual(audit['paired_dynamics'],16)
        self.assertEqual(len(audit['sha256']),64)
        import hashlib
        for p in (ROOT/'results/states').glob('*.npz'):
            if p.stem.startswith('slip-'):
                continue
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),audit['sha256'][p.name])

    def specific(self,row,events):
        n=4 if row['condition']=='shortcut' else 5
        lifts={e['item']:e for e in events if e['event']=='lift'}
        placed={e['item']:e for e in events if e['event']=='stored'}
        self.assertEqual(len(lifts),n)
        self.assertEqual(set(placed),set(lifts))
        self.assertEqual(len({e['slot'] for e in placed.values()}),n)
        for key,e in lifts.items():
            self.assertLess(e['t'],placed[key]['t'])
            self.assertGreater(e['height_mm'],115.)
            self.assertGreater(min(e['normals_N']),.01)
            self.assertLessEqual(placed[key]['error_mm'],22)
        button=[e for e in events if e['event'] in ('press','release')]
        self.assertEqual(len(button),2)
        self.assertGreater(button[0]['mm'],7.)
        self.assertLess(button[1]['peak_mm'],11.)
        self.assertLess(button[1]['rest_mm'],1.)
        if n==5:
            day=next(e for e in events if e['event']=='day_four')
            self.assertEqual(sum(v>0 for v in day['margin_days'].values()),int(row['source_score']))
        else:
            self.assertEqual(row['notes'],'incomplete_storage')
        self.assertEqual(int(row['benchmark_score']),int(row['source_score'])*20)
