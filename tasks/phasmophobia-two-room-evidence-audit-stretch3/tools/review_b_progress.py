"""Per-winning-seed review B: actual scored events, independent native drive/scan/press evidence."""
import argparse,csv,gzip,hashlib,json,math
from collections import Counter
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 p.add_argument('task',type=Path);p.add_argument('raw_dir',type=Path);p.add_argument('out',type=Path)
 p.add_argument('--left-prefix',action='append',required=True);p.add_argument('--right-prefix',action='append',required=True)
 p.add_argument('--journal-key',default='journal_state')
 p.add_argument('--model-id',default=None,help='Exact model_id in the aggregate delivery')
 p.add_argument('--base-qpos',default='0,1',help='Native x,y qpos indices verified from loaded robot model')
 p.add_argument('--sample-window',type=float,default=.18)
 a=p.parse_args()
 task=json.loads((a.task/'task.json').read_text());rows=list(csv.DictReader((a.task/'results/trials.csv').open()))
 wins=[r for r in rows if r['condition']=='win'];assert len(wins)==16 and {int(r['seed']) for r in wins}==set(task['seeds'])
 xi,yi=map(int,a.base_qpos.split(','))
 sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 left=tuple(a.left_prefix);right=tuple(a.right_prefix)
 def isleft(name):return (name or '').startswith(left)
 def isright(name):return (name or '').startswith(right)
 results={}
 for r in sorted(wins,key=lambda r:int(r['seed'])):
  seed=int(r['seed']);assert r['completed']=='1' and r['timed_out']=='0' and not r['prohibited_action']
  trace=a.task/r['trace_ref'];events=[json.loads(l) for l in trace.read_text().splitlines()]
  score=[e for e in events if e.get('scored_subgoal')]
  unique={(e['event'],e.get('room'),e.get('instrument')) for e in score}
  counts=Counter(e.get('action') for e in events if e['event']=='action')
  kinds={k:counts[k] for k in ('drive','scan','press')}
  assert len(unique)>=5 and all(kinds.values())
  scan_events=[e for e in score if e['event']=='survey_sample']
  assert {e['room'] for e in scan_events}=={'A','B'}
  assert {e['instrument'] for e in score if e['event']=='instrument_deployed'}=={'thermometer','emf','book'}
  assert {e['instrument'] for e in score if e['event']=='evidence_observed'}=={'thermometer','emf','book'}
  sel=[e for e in events if e['event']=='journal_selected'];assert sel
  chosen=sel[-1];j=('Shade','Myling','Revenant').index(chosen['choice'])
  raw=a.raw_dir/f'win-{seed:02}.jsonl.gz';assert raw.is_file()
  proof_drive=None;scan=[];press=[];prev=None;all_events=[]
  with gzip.open(raw,'rt') as fs:
   for i,l in enumerate(fs):
    x=json.loads(l);t=x['t'];q=x['qpos'];base=(q[xi],q[yi]);all_events.extend(x['events'])
    if prev and x['act']=='drive':
     displacement=math.dist(base,prev['base'])
     if displacement>.002 and (not proof_drive or displacement>proof_drive['displacement_m']):
      proof_drive=dict(frame=i,previous_frame=i-1,t=t,previous_t=prev['t'],native_base_xy=base,previous_base_xy=prev['base'],displacement_m=displacement)
    if x['act']=='scan' and 0 in x['grip_skus']:
     pairs=[c[:2] for c in x['contacts'] if 'instrument_0' in c[:2]]
     lp=sorted({g for c in pairs for g in c if isleft(g)})
     rp=sorted({g for c in pairs for g in c if isright(g)})
     if lp and rp:scan.append(dict(frame=i,t=t,opposed_native_hand_geoms=lp+rp))
    if x['act']=='press':
     st=x[a.journal_key];v=st['button_travel_m'][j]
     hand=[c for c in x['contacts'] if f'journal_button_{j}' in c[:2] and any(isleft(g) or isright(g) for g in c[:2])]
     if v>=.007 and hand:press.append(dict(frame=i,t=t,button=j,travel_m=v,native_contact_geoms=sorted({g for c in hand for g in c[:2] if isleft(g) or isright(g)}),peak_normal_N=max(c[4][0] for c in hand)))
    prev=dict(t=t,base=base)
  assert all_events==events and proof_drive,(seed,'drive or trace mismatch')
  proved_scans=[]
  for e in scan_events:
   choices=[x for x in scan if abs(x['t']-e['t'])<=a.sample_window]
   assert choices,(seed,'held scan',e)
   proved_scans.append(dict(event=e,raw=min(choices,key=lambda x:abs(x['t']-e['t']))))
  choices=[x for x in press if abs(x['t']-chosen['t'])<=a.sample_window]
  assert choices,(seed,'physical journal press',chosen)
  results[seed]=dict(scored_subgoal_count=len(score),unique_scored_subgoal_count=len(unique),scored_events=score,non_grasp_action_kind_count=len(kinds),non_grasp_action_counts=kinds,trace_ref=r['trace_ref'],trace_sha256=sha(trace),raw_record=raw.name,raw_record_sha256=sha(raw),actual_native_drive=proof_drive,actual_held_scan=proved_scans,actual_physical_journal_press=dict(event=chosen,raw=min(choices,key=lambda x:abs(x['t']-chosen['t']))))
 model_id=a.model_id or task['robot']['model']
 normalized=[dict(model_id=model_id,seed=k,subgoals=x['unique_scored_subgoal_count'],action_kinds=['drive','scan','press'],trace_ref=x['trace_ref'],trace_sha256=x['trace_sha256'],raw_record=x['raw_record'],raw_record_sha256=x['raw_record_sha256'],actual_native_drive=x['actual_native_drive'],actual_held_scan=x['actual_held_scan'],actual_physical_journal_press=x['actual_physical_journal_press']) for k,x in results.items()]
 report=dict(model=task['robot']['model'],model_id=model_id,wins=normalized,runtime_content_hash=rows[0]['code'],winning_seeds=len(results),minimum_unique_scored_subgoals=min(x['unique_scored_subgoal_count'] for x in results.values()),minimum_non_grasp_action_kinds=min(x['non_grasp_action_kind_count'] for x in results.values()),qualifying_action_kinds=['drive','scan','press'],per_seed=results)
 assert report['minimum_unique_scored_subgoals']>=5 and report['minimum_non_grasp_action_kinds']>=3
 a.out.write_text(json.dumps(report,indent=2)+'\n');print(report['model'],report['winning_seeds'],report['minimum_unique_scored_subgoals'],report['minimum_non_grasp_action_kinds'])
if __name__=='__main__':main()
