"""Check exact memoized mechanical receipt identity and actual live replay."""
import csv,json,argparse,hashlib
from pathlib import Path
PHYSICAL={"action","grip_contact","grip_contact_lost","instrument_deployed","instrument_removed","survey_sample"}
def audit(task,out,partial=False):
 rows=list(csv.DictReader((task/'results/trials.csv').open()))
 if not partial:assert len(rows)==64
 records=[];bykey={};fail=[];prediction_exceedances=[]
 for row in rows:
  if row['condition']=='shortcut':continue
  trace=task/row['trace_ref']
  events=[json.loads(l) for l in trace.read_text().splitlines()]
  selected=[i for i,e in enumerate(events) if e['event']=='physical_lookahead']
  replays=[i for i,e in enumerate(events) if e['event']=='physical_replay']
  if len(selected)!=3 or len(replays)!=3:fail.append([int(row['seed']),row['condition'],'missing mechanical segment']);continue
  for i,j in zip(selected,replays):
   plan,replay=events[i],events[j];p=plan['candidates'][-1]
   mech=[e for e in events[i+1:j] if e['event'] in PHYSICAL]
   if plan['instrument']==0:
    # Same mechanical key tests both possible placement branches before
    # observed temperature choice; only the shared two scans must match.
    scans=[k for k,e in enumerate(mech) if e['event']=='survey_sample']
    assert len(scans)==2
    # Temperature values are not mechanical states. Exclude them.
    mech=[{k:v for k,v in e.items() if k!='celsius'} for e in mech[:scans[-1]+1]]
   actual_tool=float(replay['actual_contact_peaks_N']['hand_tool']);actual_fixture=float(replay['actual_contact_peaks_N']['hand_fixture'])
   predicts=(actual_tool<=p['peak_hand_tool_N']+.00011 and actual_fixture<=p['peak_hand_fixture_N']+.00011)
   # Mechanical lookahead is a screening computation, not a force oracle.
   # Actual live native peaks are separately required to satisfy physical
   # safety caps. Quantified scratch prediction exceedances remain visible.
   good=(plan['instrument']==replay['instrument'] and plan['selected_depth_m']==p['depth_m'] and p['feasible'] and replay['mechanical_result'] and actual_tool<35.0 and actual_fixture<1.0)
   if not good:fail.append([int(row['seed']),row['condition'],plan['instrument'],'live physical result/actual contact cap failed'])
   if not predicts:prediction_exceedances.append(dict(seed=int(row['seed']),condition=row['condition'],instrument=plan['instrument'],trace_ref=row['trace_ref'],scratch_predicted_hand_tool_N=p['peak_hand_tool_N'],actual_live_hand_tool_N=actual_tool,scratch_predicted_hand_fixture_N=p['peak_hand_fixture_N'],actual_live_hand_fixture_N=actual_fixture,actual_native_contact_limit_pass=actual_tool<35.0 and actual_fixture<1.0))
   entry=dict(seed=int(row['seed']),condition=row['condition'],trace_ref=row['trace_ref'],trace_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),mechanical_state_sha256=plan['mechanical_state_sha256'],route_geometry=plan['route_geometry'],memoized=plan['memoized'],instrument=plan['instrument'],selected_depth_m=plan['selected_depth_m'],candidates=plan['candidates'],live_actual_contact_peaks_N=replay['actual_contact_peaks_N'],live_mechanical_result=replay['mechanical_result'],physical_trace=mech,passed=bool(good),scratch_force_prediction_not_exceeded=bool(predicts))
   records.append(entry);bykey.setdefault(entry['mechanical_state_sha256'],[]).append(entry)
 for key,g in bykey.items():
  misses=[x for x in g if not x['memoized']]
  for hit in (x for x in g if x['memoized']):
   matching=[x for x in misses if x['route_geometry']==hit['route_geometry'] and x['selected_depth_m']==hit['selected_depth_m'] and x['candidates']==hit['candidates'] and x['physical_trace']==hit['physical_trace']]
   if not matching:fail.append([hit['seed'],hit['condition'],hit['instrument'],'no exact same-state native mechanical replay miss'])
 report=dict(qualified_mechanical_segments=len(records),memoized_hits=sum(x['memoized'] for x in records),actual_simulated_misses=sum(not x['memoized'] for x in records),bad=fail,scratch_force_prediction_exceedance_count=len(prediction_exceedances),scratch_force_prediction_exceedances=prediction_exceedances,all_actual_live_contact_caps_pass=not fail,records=records)
 out.write_text(json.dumps(report,indent=2)+'\n')
 print('Mechanical segments',len(records),'actual memo hits',report['memoized_hits'],'misses',report['actual_simulated_misses'],'physical/cache failures',len(fail),'scratch prediction exceedances',len(prediction_exceedances))
 if fail:raise SystemExit(1)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('task',type=Path);p.add_argument('out',type=Path);p.add_argument('--partial',action='store_true');a=p.parse_args();audit(a.task,a.out,a.partial)
