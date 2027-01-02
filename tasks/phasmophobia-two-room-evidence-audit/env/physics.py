"""Actuated manipulator, open-loop tool primitives and camera-only model surface."""
from contextlib import nullcontext
import gzip
import json
import math
from pathlib import Path

from env.graphics import scene_assets
from env.detect import supported_slot, survey_zone
from env.rules import Investigation, INSTRUMENTS
from env.journal import journal_init, journal_tick, journal_snapshot
from env.scene import build_layout
from env.tidybot_model import combined
from env.native_control import NativeControl

DT=.004
N_JOINTS=("base_x","base_y","arm_x","arm_y","lift","finger_l","finger_r")
N_CTRL=len(N_JOINTS)
SAFE_Z=1.02
GRIP_Z=.881
STOW=(0.,0.,SAFE_Z)
FRAME_STRIDE=12  # 20.8 snapshots/s


class FieldRobot(NativeControl):
    def __init__(self, seed, rules_off=(), recording=None):
        import mujoco
        import numpy as np

        self.mj,self.np=mujoco,np
        self.layout=build_layout(seed)
        self.seed=seed
        self.manifest=tuple(self.layout["manifest"])
        xml,assets=combined(seed)
        self.model=mujoco.MjModel.from_xml_string(xml,assets=assets)
        self.data=mujoco.MjData(self.model)
        self.geoms={i:mujoco.mj_id2name(self.model,mujoco.mjtObj.mjOBJ_GEOM,i) for i in range(self.model.ngeom)}
        self.rule=Investigation(seed,tuple(rules_off))
        self.setup_native()
        self.ctrl=np.array([*self.layout["base"],0,0,SAFE_Z,0,0],float)
        self.cartons=[self.model.body(f"device_{i}").id for i in range(3)]
        self.carton_qadr=[self.model.jnt_qposadr[self.model.joint(f"free_{i}").id] for i in range(3)]
        self.carton_vadr=[self.model.jnt_dofadr[self.model.joint(f"free_{i}").id] for i in range(3)]
        self.arm_force_ids=[self.model.actuator(f"joint_{i}").id for i in range(1,8)]
        self.arm_force_max=np.zeros(7)
        self.arm_force_ticks=0
        for _ in range(125):
            mujoco.mj_step(self.model,self.data)
            self.audit_arm_force()
        self.epoch=float(self.data.time)
        self.steps=0
        self.start={"qpos":np.round(self.data.qpos,6).tolist(),"layout":self.layout}
        self.recording=recording
        self.action="reset"
        self.arg=[]
        self.camera_choice="base"
        self.cam_ids={n:self.model.camera(n).id for n in ("base","wrist","overview")}
        self.event_cursor=0
        self.shelf_dwell={}
        self.scan_dwell={}
        self.scan_latched=set()
        self.last_hold=set()
        journal_init(self, ("left_pad1", "left_pad2", "right_pad1", "right_pad2"))
        self.journal_metrics={"max_travel_m": [0.0,0.0,0.0], "hand_contacts":0, "hand_peak_normal_N":0.0, "other_peak_normal_N":0.0}
        self.renderer=None
        self.write_frame()

    def audit_arm_force(self):
        f=self.np.abs(self.data.actuator_force[self.arm_force_ids]);self.arm_force_max=self.np.maximum(self.arm_force_max,f);self.arm_force_ticks+=1
        if self.np.any(f>self.np.array([39]*4+[9]*3)+1e-7):raise RuntimeError("native actuator effort exceeded OEM envelope")

    def xyz(self, sku):
        return self.data.xpos[self.cartons[sku]].copy()

    @property
    def base(self):
        return self.actual_base()[:2]

    @property
    def arm(self):
        return self.data.site_xpos[self.pinch].copy()-self.np.r_[self.base,0.]

    def contacts(self):
        pairs=set()
        for c in self.data.contact:
            a,b=(self.geoms[k] for k in c.geom)
            if a and b:
                pairs.add((a,b))
                pairs.add((b,a))
        return pairs

    def monitor(self):
        pairs=self.contacts(); holding=set()
        for i in range(3):
            cart=f"instrument_{i}"
            if any((cart,f"left_pad{k}") in pairs for k in (1,2)) and any((cart,f"right_pad{k}") in pairs for k in (1,2)):
                holding.add(i)
            p=self.xyz(i)
            v=self.data.qvel[self.carton_vadr[i]:self.carton_vadr[i]+3]
            room=supported_slot(i,p,pairs,float(self.np.linalg.norm(v)),i in holding)
            key=(i,room)
            if room is not None:
                self.shelf_dwell[key]=self.shelf_dwell.get(key,0)+1
                if self.shelf_dwell[key]>=10:
                    self.rule.place(i,room)
            else:
                for r in ("A","B"): self.shelf_dwell[(i,r)]=0
                if i in self.rule.deployed:self.rule.clear(i)
            if i==0:
                survey=survey_zone(p,i in holding) if self.action=="scan" else None
                if survey is not None:
                    self.scan_dwell[survey]=self.scan_dwell.get(survey,0)+1
                    if self.scan_dwell[survey]>=12:self.rule.sample(survey)
                else:
                    self.scan_dwell.clear()
        for i in sorted(holding-self.last_hold):self.rule.record("grip_contact",instrument=INSTRUMENTS[i])
        for i in sorted(self.last_hold-holding):self.rule.record("grip_contact_lost",instrument=INSTRUMENTS[i])
        self.last_hold=holding
        journal_tick(self)
        if self.action=="press":
            self.journal_metrics["max_travel_m"]=[max(v,float(self.data.qpos[q])) for v,q in zip(self.journal_metrics["max_travel_m"],self.journal_qids)]
            force=self.np.zeros(6)
            for k,c in enumerate(self.data.contact):
                if not any(g in c.geom for g in self.journal_geom_ids):continue
                other=int(c.geom2) if c.geom1 in self.journal_geom_ids else int(c.geom1)
                self.mj.mj_contactForce(self.model,self.data,k,force)
                metric="hand_peak_normal_N" if other in self.journal_hand_ids else "other_peak_normal_N"
                self.journal_metrics[metric]=max(self.journal_metrics[metric],float(force[0]))
                self.journal_metrics["hand_contacts"]+=int(other in self.journal_hand_ids)
        self.rule.collect(DT*2,float(self.base[0]))
        if self.rule.evidence!=getattr(self,"display_values",None):
            self.update_displays(self.rule.evidence);self.display_values=dict(self.rule.evidence)

    def update_displays(self,evidence):
        mats=("freezing" if evidence.get("thermometer",1)>-10 and evidence.get("thermometer",1)<0 else "nonfreezing") if "thermometer" in evidence else "thermo", ("emf5" if evidence["emf"]==5 else "emf2") if "emf" in evidence else "emf", "written" if evidence.get("book") else "book"
        for i,mat in enumerate(mats):self.model.geom_matid[self.model.geom(f"instrument_{i}").id]=self.model.material(mat).id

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
             "grip_skus":sorted(self.last_hold),"contacts":contacts,"survey":self.rule.survey,"deployed":{str(k):v for k,v in self.rule.deployed.items()},
             "evidence":self.rule.evidence,"journal_state":journal_snapshot(self),"journal_metrics":self.journal_metrics,"score":100 if self.rule.complete else 0,
             "events":self.rule.events[self.event_cursor:]}
        self.event_cursor=len(self.rule.events)
        self.recording.write(json.dumps(row,separators=(",",":"))+"\n")

    def advance_native(self,target, seconds, action, args=(), record=True):
        if self.rule.over:return
        self.action=action;self.arg=list(args);self.camera_choice="wrist" if action in ("reach","grasp","release","scan","place","lift","press") else "base"
        old=self.data.ctrl.copy();target=self.np.array(target,float);count=max(1,math.ceil(seconds/DT))
        if record and action!="wait":self.rule.record("action",action=action)
        for k in range(1,count+1):
            self.data.ctrl[:]=old+(target-old)*(k/count)
            self.mj.mj_step(self.model,self.data);self.audit_arm_force();self.steps+=1;self.rule.tick(self.steps*DT)
            if not self.rule.over and self.steps%2==0:self.monitor()
            if self.steps%FRAME_STRIDE==0 or self.rule.over:self.write_frame()
            if self.rule.over:break

    def native_command(self):
        return self.np.r_[self.target_base,self.target_arm,self.target_finger]

    def drive(self,x,y):
        if not -1.01<=x<=1.01 or not -2.30<=y<=1.98:raise ValueError("base target beyond room")
        if self.rule.over:return
        old=self.target_base.copy()
        heading=(math.pi if x<-.48 else 0. if x>.48 else old[2])
        self.target_base[:]=(x,y,heading)
        self.ctrl[:2]=(x,y)
        t=max(abs(x-old[0]),abs(y-old[1]))/.64+abs(heading-old[2])/1.70+.45
        self.advance_native(self.native_command(),t,"drive",(x,y))
        self.advance_native(self.native_command(),.45,"wait")

    def arm_to(self,x,y,z,action="reach"):
        if self.rule.over:return
        if not(-.8<=x<=.8 and -.63<=y<=.63 and .765<=z<=1.30):raise ValueError("mast target outside reach")
        if action not in ("reach","lift","place","scan","press"):raise ValueError("unknown arm motion")
        h=self.target_base[2]
        if abs(x)<.025 and abs(y)<.025:
            x=.36*math.cos(h);y=.36*math.sin(h)
        target=self.np.r_[self.target_base[:2]+[x,y],z]
        orig=self.data.site_xpos[self.pinch].copy()
        # Resolve an intermediate Cartesian target for each ~15 cm of motion.
        n=max(1,math.ceil(self.np.linalg.norm(target-orig)/.15))
        for i in range(1,n+1):
            q=orig+(target-orig)*(i/n);a=self.ik(q,h)
            delta=max(abs(a-self.target_arm));self.target_arm=a
            self.advance_native(self.native_command(),max(.25,delta/1.2)+.14,action,(x,y,z),record=i==1)
        self.advance_native(self.native_command(),.32,action,(x,y,z),record=False)
        self.ctrl[2:5]=(x,y,z)

    def grip(self,closed):
        self.target_finger=255. if closed else 0.
        self.advance_native(self.native_command(),.82,"grasp" if closed else "release")
        self.advance_native(self.native_command(),.20,"wait")

    def wait(self,seconds):
        if not .02<=seconds<=6.0:raise ValueError("wait outside bounds")
        self.advance_native(self.native_command(),seconds,"wait")

    def image(self,camera="base", width=640, height=480):
        if camera not in self.cam_ids:
            raise ValueError("use a documented camera")
        if self.renderer is None or (self.renderer.width,self.renderer.height)!=(width,height):
            if self.renderer:
                self.renderer.close()
            self.renderer=self.mj.Renderer(self.model,height=height,width=width)
        self.renderer.update_scene(self.data,camera=camera)
        return self.renderer.render().copy()

    def observe(self,camera="base"):
        from io import BytesIO
        import base64
        from PIL import Image
        if camera not in {"base","wrist"}:
            raise ValueError("overview is unavailable")
        encoded=BytesIO()
        Image.fromarray(self.image(camera)).save(encoded,format="PNG")
        return {"camera":camera,"png_b64":base64.b64encode(encoded.getvalue()).decode("ascii"),
                "proprioception":{"base_xy_m":self.base.round(4).tolist(),"mast_xyz_m":self.arm.round(4).tolist(),
                                  "jaw_commands_m":self.ctrl[5:].round(4).tolist()},
                "kit_manifest":[INSTRUMENTS[i] for i in self.manifest],
                "journal":self.journal()}

    def journal(self):
        return {**journal_snapshot(self),"survey_c":dict(self.rule.survey),"evidence":dict(self.rule.evidence),
                "clock_s":round(self.rule.seconds,3),"ended":self.rule.over,"complete":self.rule.complete}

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
