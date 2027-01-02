"""Pure mechanical current-state lookahead for the reference checkout transfer.
No hidden rule state, seed, receipt, actual case score or urgency is inspected.
The candidate physically moves a separate native MjData; the selected actual
command sequence is replayed once in the live episode. No state is copied back.
"""
import copy, gc, hashlib, json
from env.tiago import TiagoIK
from env.payment_terminal import PaymentDetector
from env.scene import PACKS,SX,YROWS

class MechanicalMarkers:
    def __init__(self,t):
        self.seconds=t;self.over=False;self.timed_out=False
        self.stocked=set();self.detected_scans=set();self.events=[]
    def record(self,*a,**kw):pass
    def stock(self,sku,slot):self.stocked.add(sku)
    def scan(self,sku):self.detected_scans.add(sku)
    def confirm_payment(self):pass
    def tick(self,t):self.seconds=t

_CACHE={}

def state_array(m,data):
    flags=m.mj.mjtState.mjSTATE_INTEGRATION
    a=m.np.empty(m.mj.mj_stateSize(m.model,flags));m.mj.mj_getState(m.model,data,a,flags);return a

def clone_native(m):
    p=copy.copy(m);mj,np=m.mj,m.np;flags=mj.mjtState.mjSTATE_INTEGRATION
    state=state_array(m,m.data);p.data=mj.MjData(m.model);mj.mj_setState(m.model,p.data,state,flags);mj.mj_forward(m.model,p.data);mj.mj_setState(m.model,p.data,state,flags)
    p.ik=TiagoIK(m.model);p.ik.cache={k:v.copy() for k,v in m.ik.cache.items()};ikstate=state_array(m,m.ik.data);mj.mj_setState(m.model,p.ik.data,ikstate,flags)
    p.rule=MechanicalMarkers(float(m.data.time-m.epoch));p.ctrl=m.ctrl.copy();p.last_hold=set(m.last_hold);p.shelf_dwell=dict(m.shelf_dwell);p.scan_dwell={};p.scan_latched=set()
    # Copy the current public customer status and the native force controller
    # into an entirely separate scratch state; separate dynamics, never write
    # or share the live episode's day controller object.
    p.rule.paid=set(m.rule.paid);p.rule.departed=set(m.rule.departed);p.rule.customer_ready=set(m.rule.customer_ready);p.rule.customer_exited=set(m.rule.customer_exited);p.rule.pending=None
    p.rule.toggle_open=lambda:False
    p.day=copy.copy(m.day)
    for k,v in vars(m.day).items():
        if k!="m":setattr(p.day,k,copy.deepcopy(v))
    p.day.m=p
    p.recording=None;p.renderer=None;p.event_cursor=0;p.arg=[];p.payment_detector=PaymentDetector(p,tuple(m.payment_detector.sim.geoms[i] for i in m.payment_detector.fingertips),m.payment_detector.period)
    for k in ('audit_peak_joint','audit_peak_force','audit_max_joint_limit_excursion','audit_min_act_force','audit_max_act_force'):
        setattr(p,k,np.zeros_like(getattr(m,k)))
    p.audit_peak_base_xy=0.;p.audit_min_joint_pos=p.data.qpos[p.qpos_indices].copy();p.audit_max_joint_pos=p.audit_min_joint_pos.copy()
    return p

def mechanical_key(m,sku,from_shelf,goal_kind):
    h=hashlib.sha256();np=m.np
    def add(a):
        a=np.ascontiguousarray(a);h.update(str(a.shape).encode());h.update(a.dtype.str.encode());h.update(a.tobytes())
    add(state_array(m,m.data));add(state_array(m,m.ik.data));add(m.ctrl);add(np.asarray(m.arm_target));add(np.asarray(m.carton_qadr,dtype=int))
    for k,v in sorted(m.ik.cache.items()):add(np.asarray(k,dtype=float));add(v)
    for name in ('body_mass','body_inertia','body_pos','body_quat','geom_type','geom_bodyid','geom_pos','geom_quat','geom_size','geom_friction','geom_solref','geom_solimp','jnt_type','jnt_axis','jnt_range','actuator_ctrlrange','actuator_forcerange','actuator_gainprm','actuator_biasprm'):
        add(getattr(m.model,name))
    h.update(json.dumps({'selected_sku':sku,'from_display_shelf':from_shelf,'time_s':float(m.data.time-m.epoch),'steps':int(m.steps),'held':sorted(m.last_hold),'goal_kind':goal_kind,'target':list(PACKS[sku] if goal_kind=='checkout' else (SX,YROWS[sku]))},sort_keys=True).encode());return h.hexdigest()

def supported_pack(m,sku):
    pos=m.xyz(sku);w,x,y,z=m.data.xquat[m.cartons[sku]];vertical=(2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y));bottom=float(pos[2]-sum(abs(v)*half for v,half in zip(vertical,(.055,.030,.055))))
    return ((f'carton_{sku}',f'pack_table_{sku}') in m.contacts() and sku not in m.last_hold and abs(bottom-.730)<.004 and all(abs(float(a)-b)<d for a,b,d in zip(pos[:2],PACKS[sku],(.19,.22))))

def supported_shelf(m,sku):
    pos=m.xyz(sku)
    return ((f'carton_{sku}',f'shelf_top_{sku}') in m.contacts() and sku not in m.last_hold and .770<float(pos[2])<.829 and abs(float(pos[0])-SX)<.090 and abs(float(pos[1])-YROWS[sku])<.100)

def motor_safe(m):
    q=m.motor_audit();return max(q['max_abs_joint_limit_excursion'])<=1e-6 and max(q['max_abs_joint_velocity'][11:13])<=.050001 and q['max_abs_joint_velocity'][3]<=.050001 and q['peak_planar_base_speed_mps']<=.300001

def choose(m,sku,from_shelf,segment,poses,goal_kind="checkout"):
    # Forward derived kinematics only, not state/force or gains. This ensures
    # identical live/scratch initial geometry and warmstart.
    flags=m.mj.mjtState.mjSTATE_INTEGRATION;s=state_array(m,m.data);m.mj.mj_forward(m.model,m.data);m.mj.mj_setState(m.model,m.data,s,flags)
    key=mechanical_key(m,sku,from_shelf,goal_kind);receipts=[]
    support=supported_pack if goal_kind=="checkout" else supported_shelf
    marker="physical_checkout_lookahead" if goal_kind=="checkout" else "physical_restock_lookahead"
    if key in _CACHE:
        pose,receipts=copy.deepcopy(_CACHE[key]);m.rule.record(marker,sku=sku,mechanical_state_sha256=key,memoized=True,selected_pose=pose,candidates=receipts);return pose
    for pose in poses:
        p=clone_native(m)
        try:
            ok=bool(segment(p,pose)) and (goal_kind!="checkout" or sku in p.rule.detected_scans) and support(p,sku) and motor_safe(p)
            q=p.motor_audit();receipts.append({'native_grasp_z_m':pose[0],'extra_insertion_m':pose[1],'feasible':ok,'physical_scan_detected':sku in p.rule.detected_scans,'true_target_supported':bool(support(p,sku)), 'goal_kind':goal_kind,'finger_peak_m_s':q['max_abs_joint_velocity'][11:13],'max_joint_excursion':max(q['max_abs_joint_limit_excursion'])})
        except (ValueError,RuntimeError) as e:
            ok=False;receipts.append({'native_grasp_z_m':pose[0],'extra_insertion_m':pose[1],'feasible':False,'physical_error':str(e)})
        finally:del p;gc.collect()
        if ok:
            _CACHE[key]=(pose,copy.deepcopy(receipts));m.rule.record(marker,sku=sku,mechanical_state_sha256=key,memoized=False,selected_pose=pose,candidates=receipts);return pose
    _CACHE[key]=(None,copy.deepcopy(receipts));m.rule.record(marker,sku=sku,mechanical_state_sha256=key,memoized=False,selected_pose=None,candidates=receipts);return None
