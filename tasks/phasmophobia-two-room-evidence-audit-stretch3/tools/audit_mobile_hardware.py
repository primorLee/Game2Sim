"""Independent audit of actual native maximal forces/rates, physical journal travel and all controls."""
import argparse,csv,gzip,hashlib,json,math
from collections import Counter
from pathlib import Path
CAPS={
 'stretch':dict(act=['x','y','yaw','lift','extension','wrist_yaw','wrist_pitch','wrist_roll','gripper','head_pan','head_tilt'],
  force=[58,58,6.5,55.8,56.3,4.5,5,5,35,4,4],
  joints=['x','y','yaw','lift','arm_l0','arm_l1','arm_l2','arm_l3','wrist_yaw','wrist_pitch','wrist_roll','gripper_slide','finger_left_open','finger_right_open','head_pan','head_tilt'],
  rates=[.30,.30,.8,.15,None,None,None,None,None,None,None,None,None,None,None,None]),
 'tiago':dict(act=['x','y','yaw','arm_1','arm_2','arm_3','arm_4','arm_5','arm_6','arm_7','finger_left','finger_right','head_1','head_2','torso'],
  force=[175,175,18,43,43,26,26,3,6.6,6.6,5.197,5.197,5.197,5.197,500],
  joints=['x','y','yaw','torso','arm_1','arm_2','arm_3','arm_4','arm_5','arm_6','arm_7','finger_left','finger_right','head_1','head_2'],
  rates=[.5,.5,.8,.05,1.95,1.95,2.35,2.35,1.95,1.76,1.76,.05,.05,None,None])
}
def run(robot,task,raw,out,partial=False):
 p=CAPS[robot]; rows=list(csv.DictReader((task/'results/trials.csv').open()))
 if not partial:assert len(rows)==64
 labels={'win':'win','lose':'loss','lose_rule_off':'rule-off'}
 conditions={'win':True,'lose':False,'lose_rule_off':True,'shortcut':False}
 trials=[]
 for row in rows:
  seed=int(row['seed']);c=row['condition'];assert row['completed']==('1' if conditions[c] else '0') and not row['prohibited_action'] and row['timed_out']=='0'
  if c=='shortcut':continue
  path=raw/(f'{labels[c]}-{seed:02}.jsonl.gz')
  n=0;last=None;peak_sample_base=0.;max_skin=0.;peak_all_sample_contact=0.;fixture_contact_frames=0;non_tool_fixture_peak=0.;non_tool_fixture_pairs=set()
  with gzip.open(path,'rt') as f:
   for l in f:
    x=json.loads(l);last=x;n+=1
    # Native base x,y DOFs occur after three journal slide and three free rigid tool bodies.
    vx,vy=x['qvel'][21:23];peak_sample_base=max(peak_sample_base,math.hypot(vx,vy))
    for contact in x['contacts']:
     q=contact[4][0];peak_all_sample_contact=max(peak_all_sample_contact,q)
     a,b=contact[:2]
     if any((k or '').startswith(('table_top_','kit_top_','journal_cabinet','journal_backplate','table_leg_','kit_legs_','furniture_top_')) for k in (a,b)):
      fixture_contact_frames+=1
      if not any((k or '').startswith('instrument_') for k in (a,b)):
       non_tool_fixture_peak=max(non_tool_fixture_peak,q);non_tool_fixture_pairs.add((str(a),str(b)))
  assert last is not None and float(last['score'])==float(row['source_score'])
  assert abs(float(last['t'])-float(row['seconds']))<=.0080001
  force=last['native_tick_max_actuator_force'];v=last['native_tick_max_joint_speed']
  assert len(force)==len(p['force']) and len(v)==len(p['rates'])
  forcechecks={name:dict(peak=val,cap=cap,pass_=val<=cap+1e-5) for name,val,cap in zip(p['act'],force,p['force'])}
  ratechecks={name:dict(peak=val,cap=cap,pass_=None if cap is None else val<=cap+1e-5) for name,val,cap in zip(p['joints'],v,p['rates'])}
  travel=last['native_tick_max_journal_travel_m'];contact=last['native_tick_contact_peaks_N']
  rawgrip=last.get('native_tick_finger_travel_m');oem_bounds=None if rawgrip is None else min(rawgrip['min'])>=-1e-6 and max(rawgrip['max'])<=.04+1e-6
  passed=all(z['pass_'] for z in forcechecks.values()) and all(z['pass_'] is not False for z in ratechecks.values()) and 0.007<=travel<=.018+1e-6 and contact['hand_fixture']<10. and oem_bounds is not False
  trials.append(dict(seed=seed,condition=c,trace_ref=row['trace_ref'],seconds=float(last['t']),raw=path.name,sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),frames=n,actual_physical_press_m=travel,actual_contact_peak_N=contact,native_actuator_force=forcechecks,native_joint_rate=ratechecks,OEM_finger_travel_m=rawgrip,OEM_finger_travel_ok=oem_bounds,sampled_base_speed_m_s=peak_sample_base,sampled_all_contacts_peak_normal_N=peak_all_sample_contact,sampled_fixture_contact_points_total=fixture_contact_frames,sampled_non_tool_fixture_peak_normal_N=non_tool_fixture_peak,sampled_non_tool_fixture_pairs=sorted(non_tool_fixture_pairs),passed=passed))
 bad=[(x['seed'],x['condition']) for x in trials if not x['passed']]
 report=dict(robot=robot,n_trials=len(trials),native_solver_dt_s=.008,contact_monitor_dt_s=.008,recording_dt_s=.048,peak_contact_N={k:max(x['actual_contact_peak_N'][k] for x in trials) for k in trials[0]['actual_contact_peak_N']},max_press_m=max(x['actual_physical_press_m'] for x in trials),peak_sampled_base_speed_m_s=max(x['sampled_base_speed_m_s'] for x in trials),peak_sampled_non_tool_fixture_normal_N=max(x['sampled_non_tool_fixture_peak_normal_N'] for x in trials),native_actuator_peaks={n:max(x['native_actuator_force'][n]['peak'] for x in trials) for n in p['act']},native_joint_rate_peaks={n:max(x['native_joint_rate'][n]['peak'] for x in trials) for n in p['joints']},failed=bad,trials=trials)
 out.write_text(json.dumps(report,indent=2)+'\n');print(robot,len(trials),'native physical trials',len(bad),'flagged',report['peak_contact_N'],report['native_joint_rate_peaks'])
 if bad:raise SystemExit(1)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('robot',choices=CAPS);ap.add_argument('task',type=Path);ap.add_argument('raw',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--partial',action='store_true');a=ap.parse_args();run(a.robot,a.task,a.raw,a.out,a.partial)
