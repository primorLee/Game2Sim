"""Privileged geometric reference planner, never an identity/score oracle.

Candidate simulations contain the exact native solver integration state,
controller, geometry and actuators in separate MjData. Independent public
mechanical survey/placement markers replace the hidden fictional rules, so
candidate selection cannot inspect the case identity, room truth, score or
true-rule outcomes. No scratch state is written into the live episode; after
choosing purely mechanical feasibility, replay the same physical commands.
"""
import copy,gc,hashlib,json
from env.pal_tiago_adapter import TiagoIK
from env.rules import TIME_LIMIT

class MechanicalMarkers:
 def __init__(self,robot):
  # These are public physical observations and elapsed time, not the hidden case.
  src=robot.rule
  self.time_scale=src.time_scale;self.seconds=src.seconds
  self.survey={room:0. for room in src.survey};self.deployed=dict(src.deployed)
  self.evidence={};self.events=[];self.journal_selected="";self.over=False;self.complete=False;self.timed_out=False
 def record(self,*a,**kw):pass
 def sample(self,room):self.survey.setdefault(room,0.)
 def place(self,i,room):self.deployed[i]=room
 def clear(self,i):self.deployed.pop(i,None)
 def collect(self,*a):pass
 def mark_journal(self,*a):pass
 def tick(self,t):
  self.seconds=t
  if t>=TIME_LIMIT*self.time_scale:self.over=True;self.timed_out=True

def cloned_native(robot):
 m=copy.copy(robot);mj,np=robot.mj,robot.np
 flags=mj.mjtState.mjSTATE_INTEGRATION
 state=np.empty(mj.mj_stateSize(robot.model,flags));mj.mj_getState(robot.model,robot.data,state,flags)
 m.data=mj.MjData(robot.model);mj.mj_setState(robot.model,m.data,state,flags);mj.mj_forward(robot.model,m.data)
 # mj_forward updates derived state; retain the exact incoming integrator
 # warm-start state, controls and applied forces before any next native step.
 mj.mj_setState(robot.model,m.data,state,flags)
 m.ik=TiagoIK(robot.model);m.ik.cache={k:v.copy() for k,v in robot.ik.cache.items()}
 m.rule=MechanicalMarkers(robot);m.ctrl=robot.ctrl.copy();m.last_hold=set(robot.last_hold)
 m.shelf_dwell=dict(robot.shelf_dwell);m.scan_dwell=dict(robot.scan_dwell);m.scan_latched=set(robot.scan_latched)
 m.journal_dwell=dict(robot.journal_dwell);m.event_cursor=0;m.recording=None;m.renderer=None
 m.max_actuator_force=np.zeros_like(robot.max_actuator_force);m.max_robot_speed=np.zeros_like(robot.max_robot_speed)
 m.max_finger_position_m=m.data.qpos[m.qpos_indices[11:13]].copy();m.min_finger_position_m=m.max_finger_position_m.copy()
 m.peak_hand_tool_N=0.;m.peak_hand_fixture_N=0.;m.peak_journal_force_N=0.;m.max_journal_travel_m=0.
 m.segment_contact_peaks_N={"hand_fixture":0.,"hand_tool":0.,"journal":0.}
 # Display material is purely visual; scratch markers must never modify the
 # shared native model or call the actual fictional evidence function.
 m.update_displays=lambda ev:None;m.display_values={}
 return m

def physically_safe(r):
 v=r.max_robot_speed
 return (not r.rule.timed_out and r.peak_hand_fixture_N<1.0 and r.peak_hand_tool_N<35.0
         and max(v[11:13])<=.050001 and max(r.max_finger_position_m)<=.040001
         and min(r.min_finger_position_m)>=-1e-6 and v[3]<=.050001)

# Process-local memoization of mechanical simulation results only. The
# exact state preimage is a hash of physical integrator/controller state and
# publicly selected route geometry, never a seed/case/ghost/score/outcome.
_CACHE={}
def mechanical_key(robot,instrument,route):
 mj,np=robot.mj,robot.np;model=robot.model
 flags=mj.mjtState.mjSTATE_INTEGRATION
 sha=hashlib.sha256()
 def array(a):
  a=np.ascontiguousarray(a);sha.update(str(a.shape).encode());sha.update(a.dtype.str.encode());sha.update(a.tobytes())
 def exact(data):
  q=np.empty(mj.mj_stateSize(model,flags));mj.mj_getState(model,data,q,flags);array(q)
 exact(robot.data);exact(robot.ik.data)
 # Include actual native physical model parameters. Material/display IDs
 # are intentionally absent because they do not affect dynamics.
 for name in ("body_mass","body_inertia","body_pos","body_quat","geom_type","geom_bodyid","geom_pos","geom_quat","geom_size","geom_friction","geom_solref","geom_solimp","jnt_type","jnt_axis","jnt_range","actuator_ctrlrange","actuator_forcerange","actuator_gainprm","actuator_biasprm"):
  array(getattr(model,name))
 array(robot.ctrl);array(robot.np.asarray(robot.arm_target));array(robot.np.asarray(robot.carton_qadr,dtype=int))
 for k,v in sorted(robot.ik.cache.items()):
  array(np.asarray(k,dtype=float));array(v)
 public=dict(instrument=int(instrument),route=route,steps=int(robot.steps),epoch=float(robot.epoch),time_scale=float(robot.rule.time_scale),actual_seconds=float(robot.rule.seconds),survey_rooms=sorted(robot.rule.survey),supported=sorted(robot.rule.deployed.items()),shelf=sorted((str(k),v) for k,v in robot.shelf_dwell.items()),scan=sorted(robot.scan_dwell.items()),held=sorted(robot.last_hold),selector_dwell=sorted(robot.journal_dwell.items()))
 sha.update(json.dumps(public,sort_keys=True,separators=(",",":")).encode())
 return sha.hexdigest()

def begin_live_segment(robot):
 robot.segment_contact_peaks_N={"hand_fixture":0.,"hand_tool":0.,"journal":0.}
def end_live_segment(robot,instrument,ok):
 robot.rule.record("physical_replay",instrument=instrument,mechanical_result=bool(ok),actual_contact_peaks_N=dict(robot.segment_contact_peaks_N))

def choose_depth(robot,instrument,segment,post_branches=(),route=()):
 # Synchronize derived current-state kinematics for both live and scratch,
 # without changing qpos/qvel, contacts, geometry or controller targets.
 robot.mj.mj_forward(robot.model,robot.data)
 key=mechanical_key(robot,instrument,route)
 if key in _CACHE:
  choice,receipts=copy.deepcopy(_CACHE[key])
  robot.rule.record("physical_lookahead",instrument=instrument,mechanical_state_sha256=key,route_geometry=route,memoized=True,selected_depth_m=choice,candidates=receipts)
  return choice
 receipts=[]
 for depth in (0.,.015,-.006,.006,-.012,.023,.003,-.003,.009,.012,.018,.026,-.009,.030):
  peak=0.;fixture=0.;tests=[];ok=True;error=None
  # An intermediate freshly cloned MjData can refresh contact/gravity
  # at the branch boundary and create a different physical grip history.
  # Instead, test each possible geometric branch from the same original
  # integrator state, running survey then placement *continuously* in one
  # native plant. Scratch still cannot read any hidden evidence or outcome.
  # The real plant likewise runs the selected trajectory uninterrupted.
  alternatives=post_branches if post_branches else (None,)
  for branch in alternatives:
   q=cloned_native(robot)
   try:
    passed=bool(segment(q,depth)) and physically_safe(q)
    if passed and branch is not None:passed=bool(branch(q)) and physically_safe(q)
    peak=max(peak,float(q.peak_hand_tool_N));fixture=max(fixture,float(q.peak_hand_fixture_N))
    if branch is not None:tests.append(bool(passed))
    ok=ok and passed
   except (ValueError,RuntimeError) as exc:
    ok=False;error=str(exc)
   finally:
    del q
    gc.collect()
   if not ok:break
  receipt=dict(depth_m=depth,feasible=bool(ok),peak_hand_tool_N=round(peak,4),peak_hand_fixture_N=round(fixture,4),mechanical_branch_passes=tests)
  if error is not None:receipt['physical_error']=error
  receipts.append(receipt)
  if ok:
   _CACHE[key]=(depth,copy.deepcopy(receipts))
   robot.rule.record("physical_lookahead",instrument=instrument,mechanical_state_sha256=key,route_geometry=route,memoized=False,selected_depth_m=depth,candidates=receipts)
   return depth
 _CACHE[key]=(None,copy.deepcopy(receipts))
 robot.rule.record("physical_lookahead",instrument=instrument,mechanical_state_sha256=key,route_geometry=route,memoized=False,selected_depth_m=None,candidates=receipts)
 return None
