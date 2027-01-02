"""Audit actual paired traces, native mechanics, and physical journal results."""
import argparse,csv,gzip,hashlib,json
from collections import defaultdict
from pathlib import Path
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with p.open() as f:return [json.loads(s) for s in f]
def physical(events):
 return [e for e in events if e['event'] in ('action','grip_contact','grip_contact_lost','instrument_deployed','instrument_removed','survey_sample')]
def until(events,event):
 i=max(i for i,e in enumerate(events) if e['event']==event)+1
 return physical(events[:i])
def raw_summary(path):
 previous=None;count=0;events=[]
 with gzip.open(path,'rt') as f:
  for l in f:
   r=json.loads(l);count+=1
   events+=r['events'];previous=r
 if previous is None:raise ValueError("empty native record")
 return {'file':path.name,'sha256':digest(path),'frames':count,'terminal_t_s':previous['t'],'score':previous['score'],
  'survey':previous['survey'],'evidence':previous['evidence'],'supported':previous['deployed'],'journal':previous.get('journal_selection'),
  'journal_travel_m':previous.get('native_tick_max_journal_travel_m'),
  'native_tick_contact_peaks_N':previous.get('native_tick_contact_peaks_N'),
  'native_tick_max_actuator_force':previous.get('native_tick_max_actuator_force'),
  'native_tick_max_joint_speed':previous.get('native_tick_max_joint_speed'),
  'native_tick_finger_travel_m':previous.get('native_tick_finger_travel_m'),
  'journal_selection_events':[e for e in events if e['event']=='journal_selected']}
def run(task,recordings,out):
 csvpath=task/'results/trials.csv';rows=list(csv.DictReader(csvpath.open()));byseed=defaultdict(dict)
 for r in rows:byseed[int(r['seed'])][r['condition']]=r
 expected={'win':('1','100.0'),'lose':('0','0.0'),'lose_rule_off':('1','100.0'),'shortcut':('0','0.0')}
 reports=[]
 for seed,rr in sorted(byseed.items()):
  if set(rr)!=set(expected):continue
  ev={c:read(task/r['trace_ref']) for c,r in rr.items()}
  ok={c:(r['completed'],r['source_score'])==expected[c] and r['timed_out']=='0' and not r['prohibited_action'] for c,r in rr.items()}
  starts=len({r['start'] for r in rr.values()})==1
  pre_survey=until(ev['win'],'survey_sample')==until(ev['lose'],'survey_sample')==until(ev['lose_rule_off'],'survey_sample')
  pre_placement=until(ev['lose'],'instrument_deployed')==until(ev['lose_rule_off'],'instrument_deployed')
  wins={c:len({(e['event'],e.get('instrument'),e.get('room')) for e in ee if e.get('scored_subgoal')}) for c,ee in ev.items()}
  actions={e.get('action') for e in ev['win'] if e.get('event')=='action'}
  gate=not any(e['event']=='evidence_observed' for e in ev['lose']) and sum(e['event']=='evidence_observed' for e in ev['lose_rule_off'])==3
  win_journal=ev['win'][-1].get('journal_confirmed') and ev['win'][-1]['event']=='identified'
  off_journal=ev['lose_rule_off'][-1].get('journal_confirmed') and ev['lose_rule_off'][-1]['event']=='identified'
  shortcut_journal=not any(e['event']=='journal_selected' for e in ev['shortcut'])
  raw={}
  for label in ('win','loss','rule-off'):
   path=recordings/f'{label}-{seed:02}.jsonl.gz'
   if path.exists():raw[label]=raw_summary(path)
  audit=dict(seed=seed,conditions=ok,same_four_starts=starts,same_pre_choice_physical_survey=pre_survey,
    same_wrong_vs_ruleoff_until_last_supported_placement=pre_placement,gate_only_recovers_observed_evidence=gate,
    win_unique_scored_subgoals=wins['win'],win_physical_action_kinds=sorted(actions & {'drive','scan','press'}),
    physical_journal_win=bool(win_journal),physical_journal_ruleoff=bool(off_journal),no_shortcut_button=shortcut_journal,raw=raw)
  reports.append(audit)
 out.write_text(json.dumps(dict(trial_sha256=digest(csvpath),n_complete_seeds=len(reports),seeds=reports),indent=2)+'\n')
 print('audited',len(reports),'four-condition seeds')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('task',type=Path);p.add_argument('recordings',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.task,a.recordings,a.out)
