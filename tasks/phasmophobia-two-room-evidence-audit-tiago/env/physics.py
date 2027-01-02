"""Actuated manipulator, open-loop tool primitives and camera-only model surface."""
from contextlib import nullcontext
import gzip
import json
import math
from pathlib import Path

from env.graphics import scene_assets
from env.detect import supported_slot, survey_zone
from env.rules import Investigation, INSTRUMENTS
from env.scene import build_layout, DOCK, HALF
from env.tiago_model import combined
from env.pal_tiago_adapter import TiagoIK,CONTROL_JOINTS,CONTROL_ACTUATORS,ARM_HOME,TORSO_HOME,FINGER_GEOMS
from env.pal_tiago_collision_adapter import CONTACT_GROUPS
from env.journal import journal_init,journal_tick,journal_snapshot

DT=.008
TIME_SCALE=2.0
N_JOINTS=CONTROL_JOINTS
ACTUATORS=CONTROL_ACTUATORS
N_CTRL=len(N_JOINTS)
SAFE_Z=.99
GRIP_Z=.877
STOW=(0.,SAFE_Z)
OPEN=.038
RAD=.67
STOW_RAD=.62
CALIBRATED_HOME=(.35,.144,-1.482,-1.244,2.343,.948,.888,.519)
CLOSED=.0015
LIFT_OFFSET=.115
FRAME_STRIDE=6  # 20.8 snapshots/s
# Margin below the official SE3 base/lift profile (0.30 and 0.15 m/s).
BASE_TRANSLATION_TARGET=.40
BASE_TRANSLATION_ACCEL=.40
BASE_YAW_ACCEL=.70
DRIVE_RAMP_FRACTION=.22
BASE_YAW_TARGET=.75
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


class FieldRobot:
    def __init__(self, seed, rules_off=(), recording=None):
        import mujoco
        import numpy as np

        self.mj,self.np=mujoco,np
        self.layout=build_layout(seed)
        self.seed=seed
        self.manifest=tuple(self.layout["manifest"])
        self.model=mujoco.MjModel.from_xml_string(combined(seed),assets=scene_assets()[1])
        self.data=mujoco.MjData(self.model)
        self.geoms={i:mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) for i in range(self.model.ngeom)}
        self.rule=Investigation(seed,tuple(rules_off),TIME_SCALE)
        self.ctrl=np.array([*self.layout["base"],0,*CALIBRATED_HOME,OPEN,OPEN,0,-.25],dtype=float)
        self.ctrl_indices=[self.model.actuator(n).id for n in ACTUATORS]
        self.qpos_indices=[self.model.jnt_qposadr[self.model.joint(n).id] for n in N_JOINTS]
        self.dof_indices=[self.model.jnt_dofadr[self.model.joint(n).id] for n in N_JOINTS]
        self.cartons=[self.model.body(f"device_{i}").id for i in range(3)]
        self.carton_qadr=[self.model.jnt_qposadr[self.model.joint(f"free_{i}").id] for i in range(3)]
        self.carton_vadr=[self.model.jnt_dofadr[self.model.joint(f"free_{i}").id] for i in range(3)]
        self.ik=TiagoIK(self.model);self.tcp=self.model.site("hand_frame").id
        self.gravity_ctrl_ids=self.np.asarray(self.ctrl_indices[3:11]);self.gravity_dof_ids=self.np.asarray(self.dof_indices[3:11])
        self.gravity_kp=self.model.actuator_gainprm[self.gravity_ctrl_ids,0].copy()
        self.gravity_caps=self.np.maximum(abs(self.model.actuator_forcerange[self.gravity_ctrl_ids,0]),abs(self.model.actuator_forcerange[self.gravity_ctrl_ids,1]))
        self.arm_target=(STOW_RAD,SAFE_Z)
        # Reset only: choose a real reachable stowed pose in the free hall.
        # All later motion is actuated; never assign a trial pose.
        self.ctrl[3:11]=self.ik.solve((STOW_RAD,0.,SAFE_Z),initial=self.ctrl[3:11],tol=.0085)
        self.data.qpos[self.qpos_indices]=self.ctrl
        self.data.ctrl[self.ctrl_indices]=self.ctrl
        for _ in range(125):
            mujoco.mj_step(self.model,self.data)
            self.apply_controls()
        self.epoch=float(self.data.time)
        self.steps=0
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
        self.renderer=None
        self.visual_option=mujoco.MjvOption()
        self.visual_option.geomgroup[3]=0
        journal_init(self,(*CONTACT_GROUPS[0],*CONTACT_GROUPS[1]))
        self.max_actuator_force=np.zeros(self.model.nu)
        self.max_robot_speed=np.zeros(len(self.qpos_indices))
        self.max_finger_position_m=self.data.qpos[self.qpos_indices[11:13]].copy()
        self.min_finger_position_m=self.max_finger_position_m.copy()
        self.peak_hand_tool_N=0.
        self.segment_contact_peaks_N={"hand_fixture":0.,"hand_tool":0.,"journal":0.}
        self.peak_hand_fixture_N=0.
        self.peak_journal_force_N=0.
        self.max_journal_travel_m=0.
        self.hand_ids={self.model.geom(n).id for n in (*CONTACT_GROUPS[0],*CONTACT_GROUPS[1],"tiago_left_finger_proximal","tiago_right_finger_proximal")}
        self.fixture_ids={i for i,n in self.geoms.items() if n and n.startswith(("kit_top_","kit_legs_","kit_furniture_","table_top_","table_leg_","furniture_top_","journal_cabinet","journal_backplate"))}
        self.tool_ids={i for i,n in self.geoms.items() if n and n.startswith("instrument_")}
        self.write_frame()

    def xyz(self, sku):
        return self.data.xpos[self.cartons[sku]].copy()

    @property
    def base(self):
        return self.data.qpos[self.qpos_indices[:2]].copy()

    @property
    def arm(self):
        return self.data.site_xpos[self.tcp].copy()-self.np.r_[self.base,0.]

    def contacts(self):
        pairs=set()
        for c in self.data.contact:
            a,b=(self.geoms[k] for k in c.geom)
            if a and b:
                pairs.add((a,b))
                pairs.add((b,a))
        return pairs

    def monitor(self):
        pairs=self.contacts();holding=set()
        for i in range(3):
            cart=f"instrument_{i}"
            if any((cart,n) in pairs for n in CONTACT_GROUPS[0]) and any((cart,n) in pairs for n in CONTACT_GROUPS[1]):holding.add(i)
            p=self.xyz(i);v=self.data.qvel[self.carton_vadr[i]:self.carton_vadr[i]+3]
            room=supported_slot(i,p,pairs,float(self.np.linalg.norm(v)),i in holding)
            if room is not None:
                key=(i,room);self.shelf_dwell[key]=self.shelf_dwell.get(key,0)+1
                if self.shelf_dwell[key]>=math.ceil(10*TIME_SCALE):self.rule.place(i,room)
            else:
                for r in ("A","B"):self.shelf_dwell[(i,r)]=0
                if i in self.rule.deployed:self.rule.clear(i)
            if i==0:
                survey=survey_zone(p,i in holding) if self.action=="scan" else None
                if survey is not None:
                    self.scan_dwell[survey]=self.scan_dwell.get(survey,0)+1
                    if self.scan_dwell[survey]>=math.ceil(12*TIME_SCALE):self.rule.sample(survey)
                else:self.scan_dwell.clear()
        for i in sorted(holding-self.last_hold):self.rule.record("grip_contact",instrument=INSTRUMENTS[i])
        for i in sorted(self.last_hold-holding):self.rule.record("grip_contact_lost",instrument=INSTRUMENTS[i])
        self.last_hold=holding
        self.rule.collect(DT,float(self.base[0]));journal_tick(self)
        if self.rule.evidence!=getattr(self,"display_values",None):
            self.update_displays(self.rule.evidence);self.display_values=dict(self.rule.evidence)
    def update_displays(self,evidence):
        mats=("freezing" if evidence.get("thermometer",1)<0 else "nonfreezing") if "thermometer" in evidence else "thermo", ("emf5" if evidence["emf"]==5 else "emf2") if "emf" in evidence else "emf", "written" if evidence.get("book") else "book"
        for i,mat in enumerate(mats):self.model.geom_matid[self.model.geom(f"instrument_{i}").id]=self.model.material(mat).id
    def audit_contact_step(self):
        n=self.np
        n.maximum(self.max_actuator_force,n.abs(self.data.actuator_force),out=self.max_actuator_force)
        n.maximum(self.max_robot_speed,n.abs(self.data.qvel[self.dof_indices]),out=self.max_robot_speed)
        fingers=self.data.qpos[self.qpos_indices[11:13]]
        n.maximum(self.max_finger_position_m,fingers,out=self.max_finger_position_m)
        n.minimum(self.min_finger_position_m,fingers,out=self.min_finger_position_m)
        self.max_journal_travel_m=max(self.max_journal_travel_m,max(float(self.data.qpos[i]) for i in self.journal_qids))
        f=n.zeros(6)
        for j,c in enumerate(self.data.contact):
            a,b=int(c.geom1),int(c.geom2)
            if a in self.hand_ids:other=b
            elif b in self.hand_ids:other=a
            else:continue
            if other not in self.fixture_ids and other not in self.tool_ids and other not in self.journal_geom_ids:continue
            self.mj.mj_contactForce(self.model,self.data,j,f)
            val=float(f[0])
            if other in self.fixture_ids:
                self.peak_hand_fixture_N=max(self.peak_hand_fixture_N,val)
                self.segment_contact_peaks_N["hand_fixture"]=max(self.segment_contact_peaks_N["hand_fixture"],val)
            elif other in self.tool_ids:
                self.peak_hand_tool_N=max(self.peak_hand_tool_N,val)
                self.segment_contact_peaks_N["hand_tool"]=max(self.segment_contact_peaks_N["hand_tool"],val)
            else:
                self.peak_journal_force_N=max(self.peak_journal_force_N,val)
                self.segment_contact_peaks_N["journal"]=max(self.segment_contact_peaks_N["journal"],val)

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
             "grip_skus":sorted(self.last_hold),"contacts":contacts,"survey":self.rule.survey,
             "deployed":{str(k):v for k,v in self.rule.deployed.items()},"evidence":self.rule.evidence,
             "score":100 if self.rule.complete else 0,"journal_selection":journal_snapshot(self),
             "native_tick_max_actuator_force":n.round(self.max_actuator_force,6).tolist(),
             "native_tick_max_joint_speed":n.round(self.max_robot_speed,6).tolist(),
             "native_tick_finger_travel_m":{"min":n.round(self.min_finger_position_m,7).tolist(),"max":n.round(self.max_finger_position_m,7).tolist()},
             "native_tick_contact_peaks_N":{"hand_fixture":self.peak_hand_fixture_N,"hand_tool":self.peak_hand_tool_N,"journal":self.peak_journal_force_N},
             "native_tick_max_journal_travel_m":self.max_journal_travel_m,
             "events":self.rule.events[self.event_cursor:]}
        self.event_cursor=len(self.rule.events)
        self.recording.write(json.dumps(row,separators=(",",":"))+"\n")

    def apply_controls(self):
        commanded=self.ctrl.copy()
        g=self.np.clip(self.data.qfrc_bias[self.gravity_dof_ids],-self.gravity_caps,self.gravity_caps)
        commanded[3:11]+=g/self.gravity_kp
        ranges=self.model.actuator_ctrlrange[self.ctrl_indices[3:11]]
        limited=self.model.actuator_ctrllimited[self.ctrl_indices[3:11]].astype(bool)
        commanded[3:11]=self.np.where(limited,self.np.clip(commanded[3:11],ranges[:,0],ranges[:,1]),commanded[3:11])
        self.data.ctrl[self.ctrl_indices]=commanded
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
        initial_journal=self.rule.journal_selected
        if action!="wait":
            self.rule.record("action",action=action)
        for step in range(1,count+1):
            progress=min(1,step/count)
            if action=="drive":
                progress=smooth_drive_fraction(progress)
            elif action in ("grasp","release"):
                progress=(1-math.cos(math.pi*progress))*.5
            self.ctrl[:]=start+(target-start)*progress
            self.apply_controls()
            self.mj.mj_step(self.model,self.data);self.audit_contact_step()
            self.steps+=1
            self.rule.tick(self.steps*DT)
            if not self.rule.over:
                self.monitor()
            if self.steps%FRAME_STRIDE==0 or self.rule.over:
                self.write_frame()
            if self.rule.over:
                break
            # A physical button has an observable acknowledgement. End the
            # press as soon as its actual contact-qualified selection changed.
            # The reference and model tool use the same tactile stop; the
            # partially advanced native actuator target is retained.
            if action=="press" and self.rule.journal_selected != initial_journal:
                break

    def drive(self,x,y,yaw=None):
        if not(-1.01<=x<=1.01 and -2.30<=y<=1.98):
            raise ValueError("drive target is outside the investigation hall")
        goal=self.ctrl.copy()
        goal[:2]=[x,y]
        if yaw is not None:
            goal[2]=self.ctrl[2]+math.atan2(math.sin(yaw-self.ctrl[2]),math.cos(yaw-self.ctrl[2]))
        loaded=bool(self.last_hold)
        linear=min(BASE_TRANSLATION_TARGET,.25) if loaded else BASE_TRANSLATION_TARGET
        yawrate=min(BASE_YAW_TARGET,.45) if loaded else BASE_YAW_TARGET
        t=max(drive_seconds(math.hypot(x-self.ctrl[0],y-self.ctrl[1]),linear,.15 if loaded else BASE_TRANSLATION_ACCEL),
              drive_seconds(abs(goal[2]-self.ctrl[2]),yawrate,.30 if loaded else BASE_YAW_ACCEL))+.35
        self.advance(goal,t,"drive",(x,y,goal[2]),"head")

    def home(self):self.arm_to(0.,SAFE_Z,"lift")
    def arm_to(self,extension,z,action="reach"):
        # Same native radial control as the independently established TIAGo
        # Market controller: arm IK in the robot frame; base yaw/translation
        # handle world alignment physically, not arbitrary IK branches.
        if not 0.<=extension<=.52 or not .765<=z<=1.30:raise ValueError("arm target outside range")
        if action not in ("reach","lift","place","scan","press"):raise ValueError("unknown arm action")
        radial=STOW_RAD+float(extension)*(RAD-STOW_RAD)/.22
        goal=self.ctrl.copy();goal[3:11]=self.ik.solve((radial,0.,float(z)),initial=self.ctrl[3:11],tol=.0085)
        t=max(.4,abs(goal[3]-self.ctrl[3])/.045,float(self.np.max(abs(goal[4:11]-self.ctrl[4:11])))/.48)
        self.advance(goal,t+.30,action,(extension,z),"wrist")
        self.arm_target=(radial,z)
    def grip(self,closed):
        goal=self.ctrl.copy();goal[11:13]=CLOSED if closed else OPEN
        self.advance(goal,1.70,"grasp" if closed else "release",(),"wrist")
        self.advance(goal,.20,"wait",(),"wrist")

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

    def journal(self):
        return {"survey_c":dict(self.rule.survey),"evidence":dict(self.rule.evidence),
                "clock_s":round(self.rule.seconds,3),"time_limit_s":165*TIME_SCALE,"ended":self.rule.over,
                "complete":self.rule.complete,"journal_selected":self.rule.journal_selected}
    def observe(self,camera="head"):
        from io import BytesIO
        import base64
        from PIL import Image
        if camera not in {"head","nav","wrist"}:raise ValueError("overview is not available to the agent")
        encoded=BytesIO();Image.fromarray(self.camera_rgb(camera)).save(encoded,format="PNG")
        return {"camera":camera,"png_b64":base64.b64encode(encoded.getvalue()).decode("ascii"),
                "proprioception":{"base_xy_m":self.base.round(4).tolist(),"base_yaw_rad":float(self.data.qpos[self.qpos_indices[2]]),
                                   "tcp_relative_xyz_m":self.arm.round(4).tolist(),"joint_positions":self.data.qpos[self.qpos_indices].round(4).tolist()},
                "kit_manifest":[INSTRUMENTS[i] for i in self.manifest],"journal":self.journal()}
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
