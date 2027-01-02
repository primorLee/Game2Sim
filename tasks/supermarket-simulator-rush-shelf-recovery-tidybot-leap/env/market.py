"""Actuated manipulator, open-loop tool primitives and camera-only model surface."""
from contextlib import nullcontext
import gzip
import json
import math
from pathlib import Path

from env.graphics import scene_assets
from env.detect import in_scan_zone, shelf_contact
from env.day_rules import DayRules as MarketRules
from env.payment_terminal import PaymentDetector
from env.scene import build_layout, world
from env.leap import JOINTS as N_JOINTS, ACT as ACTUATORS

DT=.008
N_CTRL=len(N_JOINTS)
SAFE_Z=.950
GRIP_Z=.785
STOW=(0.,SAFE_Z)
OPEN=(-.0974,-.0496,.1784,.3347,-.0692,-.1655,.1714,.2382,.0961,-.294,.0142,-.0382,.3517,1.5209,1.7828,1.84)
CLOSED=(-.2215,-.1145,.8678,.7852,-.2033,-.3613,.8071,.7954,-.1646,-.5832,.697,.7727,.3583,.9316,1.4686,1.3668)
HOME=(.18,-.15,-.19,1.02,-.03,2.068,-1.60)
PALM_SHIFT=(.015,-.025,-.063)
RAD=.525
# The entire actual distal phalanx carries load, not only the cosmetic pad.
# The three native terminal-link collision pieces are separate meshes. The
# physically opposite thumb and finger groups exclude the palm and proximal
# links. This recognizes a genuinely held carton when a curved digit's side,
# rather than its named tip, bears the contact.
THUMB=('h_th_tip',)+tuple(f'h_th_ds_collision_{i}' for i in (1,2,3))
FINGERS=tuple(f'h_{d}_{k}' for d in ('if','mf','rf') for k in ('tip','md_collision_5','ds_collision_1','ds_collision_2','ds_collision_3'))
FRAME_STRIDE=6  # 20.8 snapshots/s
# Margin below the official SE3 base/lift profile (0.30 and 0.15 m/s).
BASE_TRANSLATION_TARGET=.255
BASE_TRANSLATION_ACCEL=.25
BASE_YAW_ACCEL=.70
DRIVE_RAMP_FRACTION=.22
BASE_YAW_TARGET=.650
LIFT_TARGET=.135
ARM_EXTENSION_TARGET=.195


def smooth_drive_fraction(s):
    """Integrate a half-cosine acceleration ramp, plateau and matching soft stop."""
    ramp=DRIVE_RAMP_FRACTION
    if s<ramp:
        return (s-ramp/math.pi*math.sin(math.pi*s/ramp))/(2*(1-ramp))
    if s>1-ramp:
        return 1-smooth_drive_fraction(1-s)
    return (s-ramp/2)/(1-ramp)


def drive_seconds(displacement, speed_cap, acceleration_cap):
    ramp=DRIVE_RAMP_FRACTION
    return max(displacement/((1-ramp)*speed_cap),
               math.sqrt(math.pi*displacement/(2*ramp*(1-ramp)*acceleration_cap)))


class Market:
    def __init__(self, seed, rules_off=(), recording=None):
        import mujoco
        import numpy as np

        self.mj,self.np=mujoco,np
        self.layout=build_layout(seed)
        self.seed=seed
        self.manifest=tuple(self.layout["manifest"])
        self.model=mujoco.MjModel.from_xml_string(world(seed),assets=scene_assets()[1])
        self.data=mujoco.MjData(self.model)
        self.geoms={i:mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) for i in range(self.model.ngeom)}
        self.rule=MarketRules(tuple(rules_off))
        self.ctrl=np.array([*self.layout["base"],0,*HOME,*OPEN],dtype=float)
        self.ctrl_indices=[self.model.actuator(n).id for n in ACTUATORS]
        self.qpos_indices=[self.model.jnt_qposadr[self.model.joint(n).id] for n in N_JOINTS]
        self.cartons=[self.model.body(f"sku_{i}").id for i in range(6)]
        self._carton_geom={self.model.geom(f"carton_{i}").id for i in range(6)}
        self.carton_qadr=[self.model.jnt_qposadr[self.model.joint(f"free_{i}").id] for i in range(6)]
        self.carton_vadr=[self.model.jnt_dofadr[self.model.joint(f"free_{i}").id] for i in range(6)]
        self.ik=mujoco.MjData(self.model)
        self.joint_ids=[self.model.joint(n).id for n in N_JOINTS]
        self.dof=np.array(self.model.jnt_dofadr[self.joint_ids[3:10]])
        self.arm_qadr=np.array(self.qpos_indices[3:10])
        self.bounds=np.array(self.model.jnt_range[self.joint_ids[3:10]])
        self.bounds[~self.model.jnt_limited[self.joint_ids[3:10]].astype(bool)]=[-2*np.pi,2*np.pi]
        self.ee=self.model.site("hand_frame").id
        self.arm_target=(.26,SAFE_Z)
        self._ik_cache={}
        self.ctrl[3:10]=self._solve(*self.arm_target,self.ctrl[3:10])
        self.data.qpos[self.qpos_indices]=self.ctrl
        self._apply_controls()
        for _ in range(125):
            mujoco.mj_step(self.model,self.data)
        self.epoch=float(self.data.time)
        self.steps=0
        self.audit_joint_dof=self.np.array([self.model.jnt_dofadr[self.model.joint(n).id] for n in N_JOINTS])
        self.audit_peak_joint=self.np.zeros(len(N_JOINTS))
        self.audit_peak_force=self.np.zeros(len(ACTUATORS))
        self.audit_peak_base_xy=0.
        self.audit_max_joint_limit_excursion=self.np.zeros(len(N_JOINTS))
        self.audit_joint_ids=self.np.array([self.model.joint(n).id for n in N_JOINTS])
        self.audit_min_joint_pos=self.data.qpos[self.qpos_indices].copy()
        self.audit_max_joint_pos=self.data.qpos[self.qpos_indices].copy()
        self.audit_min_act_force=self.np.zeros(len(ACTUATORS))
        self.audit_max_act_force=self.np.zeros(len(ACTUATORS))
        self.start={"qpos":np.round(self.data.qpos,6).tolist(),"layout":self.layout}
        self.recording=recording
        self.action="reset"
        self.arg=[]
        self.camera_choice="head"
        self.cam_ids={n:self.model.camera(k).id for n,k in {"head":"d435i_camera_rgb","nav":"nav_camera_rgb","wrist":"d405_rgb","overview":"overview"}.items()}
        self.event_cursor=0
        self.shelf_dwell={}
        self.scan_dwell={}
        self.scan_latched=set()
        self.last_hold=set()
        self.payment_detector=PaymentDetector(self,THUMB+FINGERS,2*DT)
        self.renderer=None
        self.visual_option=mujoco.MjvOption()
        self.visual_option.geomgroup[3]=0
        from env.day_mechanics import DayMechanics
        self.day=DayMechanics(self)
        self.write_frame()

    def xyz(self, sku):
        return self.data.xpos[self.cartons[sku]].copy()

    @property
    def base(self):
        return self.data.qpos[self.qpos_indices[:2]].copy()

    @property
    def arm(self):
        p=self.data.site_xpos[self.ee]
        a=float(self.data.qpos[self.qpos_indices[2]])
        dx,dy=p[:2]-self.base
        return self.np.array([math.cos(a)*dx+math.sin(a)*dy,p[2]])

    def contacts(self):
        pairs=set()
        for i,j in self.data.contact.geom.tolist():
            if i not in self._carton_geom and j not in self._carton_geom:
                continue
            a,b=self.geoms[i],self.geoms[j]
            if a and b:
                pairs.add((a,b))
                pairs.add((b,a))
        return pairs

    def pack_ready(self):
        """Pending physical parcel must rest on its own real tray surface."""
        from env.scene import PACKS
        sku=self.rule.pending
        if sku is None or sku not in PACKS or sku in self.last_hold:
            return False
        p=self.xyz(sku); v=self.data.qvel[self.carton_vadr[sku]:self.carton_vadr[sku]+3]
        w,x,y,z=self.data.xquat[self.cartons[sku]]
        up=(2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y))
        bottom=float(p[2])-sum(abs(float(k))*half for k,half in zip(up,(.055,.030,.055)))
        target=PACKS[sku]
        return (abs(float(p[0])-target[0])<.19 and abs(float(p[1])-target[1])<.22
                and abs(bottom-.730)<.008 and float(self.np.linalg.norm(v))<.10
                and (f"carton_{sku}",f"pack_table_{sku}") in self.contacts())

    def monitor(self):
        pairs=self.contacts()
        holding=set()
        for i in range(6):
            cart=f"carton_{i}"
            if any((cart,t) in pairs for t in THUMB) and any((cart,f) in pairs for f in FINGERS):
                holding.add(i)
            p=self.xyz(i)
            v=self.data.qvel[self.carton_vadr[i]:self.carton_vadr[i]+3]
            slot=shelf_contact(i,p,self.layout["slots"],pairs,float(self.np.linalg.norm(v)),i in holding)
            key=(i,slot)
            if slot==i and i not in self.rule.stocked:
                self.shelf_dwell[key]=self.shelf_dwell.get(key,0)+1
                if self.shelf_dwell[key]>=5:
                    self.rule.stock(i,slot)
            else:
                self.shelf_dwell[(i,i)]=0
            if self.action=="scan" and in_scan_zone(p,i in holding):
                self.scan_dwell[i]=self.scan_dwell.get(i,0)+1
                if self.scan_dwell[i]>=3 and i not in self.scan_latched:
                    self.scan_latched.add(i)
                    self.rule.scan(i)
            else:
                self.scan_dwell[i]=0
                self.scan_latched.discard(i)
        if holding != self.last_hold:
            for sku in sorted(holding-self.last_hold):
                self.rule.record("grip_contact",sku=sku)
            for sku in sorted(self.last_hold-holding):
                self.rule.record("grip_contact_lost",sku=sku)
            self.last_hold=holding
        self.payment_detector.monitor(empty_gripper=not holding)

    def motor_audit(self):
        return {"native_physics_ticks":self.steps,"controlled_joint_names":list(N_JOINTS),
                "max_abs_joint_velocity":self.np.round(self.audit_peak_joint,7).tolist(),
                "controlled_actuator_names":list(ACTUATORS),
                "max_abs_actuator_force":self.np.round(self.audit_peak_force,7).tolist(),
                "peak_planar_base_speed_mps":round(self.audit_peak_base_xy,7),
                "min_joint_pos":self.np.round(self.audit_min_joint_pos,7).tolist(),"max_joint_pos":self.np.round(self.audit_max_joint_pos,7).tolist(),
                "min_actuator_force":self.np.round(self.audit_min_act_force,7).tolist(),"max_actuator_force":self.np.round(self.audit_max_act_force,7).tolist(),
                "max_abs_joint_limit_excursion":self.np.round(self.audit_max_joint_limit_excursion,7).tolist()}

    def update_motor_audit(self):
        n=self.np
        rate=n.abs(self.data.qvel[self.audit_joint_dof]);self.audit_peak_joint=n.maximum(self.audit_peak_joint,rate)
        self.audit_peak_force=n.maximum(self.audit_peak_force,n.abs(self.data.actuator_force[self.ctrl_indices]))
        self.audit_peak_base_xy=max(self.audit_peak_base_xy,float(n.linalg.norm(rate[:2])))
        actual=self.data.qpos[self.qpos_indices];actual_forces=self.data.actuator_force[self.ctrl_indices]
        self.audit_min_joint_pos=n.minimum(self.audit_min_joint_pos,actual);self.audit_max_joint_pos=n.maximum(self.audit_max_joint_pos,actual)
        self.audit_min_act_force=n.minimum(self.audit_min_act_force,actual_forces);self.audit_max_act_force=n.maximum(self.audit_max_act_force,actual_forces)
        ranges=self.model.jnt_range[self.audit_joint_ids];limited=self.model.jnt_limited[self.audit_joint_ids].astype(bool)
        excursion=n.where(limited,n.maximum(0.,n.maximum(ranges[:,0]-actual,actual-ranges[:,1])),0.)
        self.audit_max_joint_limit_excursion=n.maximum(self.audit_max_joint_limit_excursion,excursion)

    def write_frame(self):
        if self.recording is None:
            return
        n=self.np
        contacts=[]
        force=n.zeros(6)
        for i,c in enumerate(self.data.contact):
            self.mj.mj_contactForce(self.model,self.data,i,force)
            contacts.append([self.geoms[c.geom1],self.geoms[c.geom2],round(float(c.dist),6),
                             n.round(c.pos,5).tolist(),n.round(force,5).tolist()])
        row={"t":round(float(self.data.time)-self.epoch,5),"camera":self.camera_choice,
             "act":self.action,"args":self.arg,"qpos":n.round(self.data.qpos,7).tolist(),
             "qvel":n.round(self.data.qvel,7).tolist(),"ctrl":n.round(self.data.ctrl,6).tolist(),
             "camera_pos":n.round(self.data.cam_xpos,6).tolist(),"camera_axes":n.round(self.data.cam_xmat,6).tolist(),
             "body_pos":n.round(self.data.xpos,6).tolist(),"body_quat":n.round(self.data.xquat,7).tolist(),
             "grip_skus":sorted(self.last_hold),"contacts":contacts,"stocked":sorted(self.rule.stocked),
             "paid":sorted(self.rule.paid),"pending_ticket":self.rule.pending,
             "card_button_travel_m":round(float(self.data.qpos[self.payment_detector.joint_qadr]),6),"score_cents":self.rule.receipts_cents,
             "day_state":{"day_clock":self.rule.day_clock,"open":self.rule.opened and not self.rule.closed,"closed":self.rule.closed,"day_elapsed_s":round(self.rule.trading_seconds,3),"open_time_s":self.rule.open_time,"customer_ready":sorted(self.rule.customer_ready),"customer_exited":sorted(self.rule.customer_exited),"customer_departed":sorted(self.rule.departed),"day_sign_travel_m":round(float(self.data.qpos[self.day.dof]),6),"day_sign_peak_m":self.day.peak_travel,"day_sign_range_excursion_m":self.day.peak_excursion,"ledger":next((e for e in reversed(self.rule.events) if e["event"]=="day_ledger"),None)},
             "motor_audit":self.motor_audit(),"events":self.rule.events[self.event_cursor:]}
        self.event_cursor=len(self.rule.events)
        self.recording.write(json.dumps(row,separators=(",",":"))+"\n")

    def _apply_controls(self):
        self.data.ctrl[self.ctrl_indices]=self.ctrl
        # Feed-forward the measured model gravity and Coriolis bias through
        # the same torque-limited servos, not by applying forces or moving qpos.
        gains=self.model.actuator_gainprm[self.ctrl_indices[3:10],0]
        self.data.ctrl[self.ctrl_indices[3:10]] += self.data.qfrc_bias[self.dof] / gains

    def _solve(self, radial, height, seed):
        np,mj=self.np,self.mj
        key=(round(radial,3),round(height,3))
        if key in self._ik_cache:
            return self._ik_cache[key].copy()
        pitch=-.24*max(0.,min(1.,(height-.80)/.15))
        c,s=math.cos(pitch),math.sin(pitch)
        rot=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        wanted=np.array([radial,0.,height])-rot@np.array(PALM_SHIFT)
        d=self.ik
        d.qpos[self.qpos_indices[:3]]=0
        d.qpos[self.qpos_indices[10:]]=OPEN
        raw=self.np.array(seed,dtype=float)
        Jp,Jr=np.zeros((3,self.model.nv)),np.zeros((3,self.model.nv))
        best=(100.,raw.copy())
        curquat,rv=np.zeros(4),np.zeros(3)
        quat=np.array([math.cos(pitch/2),0.,math.sin(pitch/2),0.])
        for start in (raw,np.asarray(HOME),np.array([-.07,.61,.11,.72,3.08,-1.81,1.57]), np.array([-.14,.61,.28,.72,-.16,1.82,-1.52])):
            q=np.clip(start,*self.bounds.T)
            for _ in range(110):
                d.qpos[self.arm_qadr]=q
                mj.mj_kinematics(self.model,d)
                mj.mj_comPos(self.model,d)
                mj.mju_mat2Quat(curquat,d.site_xmat[self.ee])
                mj.mju_subQuat(rv,quat,curquat)
                # mju_subQuat expresses the rotation in the frame of curquat.
                world_r=d.site_xmat[self.ee].reshape(3,3)@rv
                err=np.r_[wanted-d.site_xpos[self.ee],.35*world_r]
                size=float(np.linalg.norm(err))
                if size<best[0]:
                    best=(size,q.copy())
                if size<.0005:
                    break
                mj.mj_jacSite(self.model,d,Jp,Jr,self.ee)
                J=np.vstack((Jp[:,self.dof],.35*Jr[:,self.dof]))
                dq=J.T@np.linalg.solve(J@J.T+.0025*np.eye(6),err)
                q=np.clip(q+np.clip(dq,-.20,.20),*self.bounds.T)
            if best[0]<.0005:
                break
        if best[0]>.020:
            raise RuntimeError(f"wrist target outside measured reach: {wanted} err={best[0]:.4f}")
        self._ik_cache[key]=best[1]
        return best[1].copy()

    def advance(self,target, seconds, action, args=(), direction=None):
        if self.rule.over:
            return
        self.action=action
        self.arg=list(args)
        if direction:
            self.camera_choice=direction
        start=self.ctrl.copy()
        target=self.np.array(target,dtype=float)
        if not self.np.all(self.np.isfinite(target)) or not math.isfinite(seconds):
            raise ValueError("actuator commands must be finite")
        count=max(1,math.ceil(seconds/DT))
        if action!="wait":
            self.rule.record("action",action=action)
        for step in range(1,count+1):
            progress=min(1,step/count)
            if action=="drive":
                progress=smooth_drive_fraction(progress)
            self.ctrl[:]=start+(target-start)*progress
            self._apply_controls()
            self.day.step_before()
            self.mj.mj_step(self.model,self.data)
            self.steps+=1
            self.day.monitor()
            self.update_motor_audit()
            self.rule.tick(self.steps*DT)
            if not self.rule.over and self.steps%2==0:
                self.monitor()
            if self.steps%FRAME_STRIDE==0 or self.rule.over:
                self.write_frame()
            if self.rule.over:
                break

    def drive(self,x,y,yaw=None):
        if not(-1.01<=x<=1.01 and -2.30<=y<=1.98):
            raise ValueError("drive target is outside the shop aisle")
        goal=self.ctrl.copy()
        goal[:2]=[x,y]
        if yaw is not None:
            goal[2]=self.ctrl[2]+math.atan2(math.sin(yaw-self.ctrl[2]),math.cos(yaw-self.ctrl[2]))
        t=max(drive_seconds(math.hypot(x-self.ctrl[0],y-self.ctrl[1]),BASE_TRANSLATION_TARGET,BASE_TRANSLATION_ACCEL),
              drive_seconds(abs(goal[2]-self.ctrl[2]),BASE_YAW_TARGET,BASE_YAW_ACCEL))+.35
        self.advance(goal,t,"drive",(x,y,goal[2]),"head")

    def arm_to(self,extension,z,action="reach"):
        if not(0<=extension<=.52 and .765<=z<=1.30):
            raise ValueError("arm target outside the reachable volume")
        if action not in ("reach","lift","place","scan","press"):
            raise ValueError("unknown arm action")
        radial=.26 + extension*(RAD-.26)/.22
        goal=self.ctrl.copy()
        goal[3:10]=self._solve(radial,z,goal[3:10])
        t=max(.40,float(self.np.max(self.np.abs(goal[3:10]-self.ctrl[3:10])))/.55)
        self.advance(goal,t+.30,action,(extension,z),"wrist")
        self.arm_target=(radial,z)

    def grip(self,closed):
        goal=self.ctrl.copy()
        goal[10:]=CLOSED if closed else OPEN
        self.advance(goal,1.35,"grasp" if closed else "release","","wrist")

    def wait(self,seconds):
        if not .02<=seconds<=6.0:
            raise ValueError("wait must be .02–6 seconds")
        self.advance(self.ctrl,seconds,"wait")

    def image(self,camera="head", width=640, height=480):
        if camera not in self.cam_ids:
            raise ValueError("use a documented camera")
        if self.renderer is None or (self.renderer.width,self.renderer.height)!=(width,height):
            if self.renderer:
                self.renderer.close()
            self.renderer=self.mj.Renderer(self.model,height=height,width=width)
        self.renderer.update_scene(self.data,camera=self.cam_ids[camera],scene_option=self.visual_option)
        return self.renderer.render().copy()

    def camera_rgb(self,camera="head"):
        """Exact camera pixels used by observe and the native video inset."""
        if camera not in {"head","nav","wrist"}:
            raise ValueError("overview is not available to the agent")
        raw=self.image(camera,640,480)
        # Native D435i's camera-right basis points up. Rotate delivered pixels
        # 90 degrees counterclockwise, retaining every ray and the native mount.
        return raw

    def observe(self,camera="head"):
        from io import BytesIO
        import base64
        from PIL import Image
        from env.rules import URGENT_DEADLINE
        from env.scene import COLOR_NAMES
        if camera not in {"head","nav","wrist"}:
            raise ValueError("overview is not available to the agent")
        encoded=BytesIO()
        Image.fromarray(self.camera_rgb(camera)).save(encoded,format="PNG")
        return {"camera":camera,"png_b64":base64.b64encode(encoded.getvalue()).decode("ascii"),
                "proprioception":{"base_xy_m":self.base.round(4).tolist(),"base_yaw_rad":float(self.data.qpos[self.qpos_indices[2]]),"extension_lift_m":self.arm.round(4).tolist(),
                                  "joint_positions":self.data.qpos[self.qpos_indices].round(4).tolist()},
                "receiving_manifest":[COLOR_NAMES[i] for i in self.manifest],
                "register":{"clock_s":round(self.rule.seconds,3),"urgent_deadline_s":None if self.rule.open_time is None else self.rule.open_time+URGENT_DEADLINE,
                            "urgent_ticket":"red","standard_ticket":"purple","stock_placements":len(self.rule.stocked),"day_clock":self.rule.day_clock,"store_open":self.rule.opened and not self.rule.closed,"customer_ready":sorted(self.rule.customer_ready),"customer_exited":sorted(self.rule.customer_exited),"customer_departed":sorted(self.rule.departed),"day_elapsed_s":round(self.rule.trading_seconds,3),"day_closed":self.rule.closed,"day_ledger":next((e for e in reversed(self.rule.events) if e["event"]=="day_ledger"),None),
                            "paid_tickets":["red" if x==0 else "purple" for x in sorted(self.rule.paid)],
                            "pending_payment":None if self.rule.pending is None else ("red" if self.rule.pending==0 else "purple"),
                            "card_button_travel_m":round(float(self.data.qpos[self.payment_detector.joint_qadr]),6),
                            "receipts_cents":self.rule.receipts_cents,"complete":self.rule.completed,"ended":self.rule.over}}

    def close(self):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer=None


def output(path):
    if path is None:
        return nullcontext(None)
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    return gzip.open(path,"wt",encoding="utf-8",compresslevel=3)
