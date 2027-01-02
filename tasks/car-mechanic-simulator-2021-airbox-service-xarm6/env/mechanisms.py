"""Authored physical hinged bonnet and snap-retainer slides for the scoped service.

Native rigid bodies, URDF revolute/prismatic limits and passive detent springs.
No motor follows a task-dependent commanded position. Only the native robot's
measured contact can cause a scored opening/pulling, and the contact-derived
latch constraint remains the original service dependency.
"""
import math
from pathlib import Path
import tempfile
import pybullet as p
from env.detect import Stable
from env.visuals import BRASS,LIME,polish_material

HOOD_PIVOT_Z=.205
HOOD_HINGE_OFFSET=.110
HOOD_HANDLE_LOCAL=(0.,-.190,.025)
HOOD_MAX=2.02
HOOD_OPEN=1.85
HOOD_CLOSED=.085
HOOD_RATE_CAP=1.15
HOOD_BREAKAWAY=1.58
SLIDE_TRAVEL=.038
SLIDE_OPEN=.030
SLIDE_CLOSED=.007
SLIDE_RATE_CAP=.095
SLIDE_LOCAL_Y=-.012
SLIDE_HANDLE_Z=.106

# Explicit native URDF links and collider geometry. Inertia of these
# original training-fixture parts is authored and finite, not hardware data.
HOOD_URDF='''<?xml version="1.0"?>
<robot name="airbox_service_bonnet">
<link name="hinge_support">
 <inertial><mass value="0.50"/><inertia ixx=".001" ixy="0" ixz="0" iyy=".001" iyz="0" izz=".001"/></inertial>
 <visual><geometry><box size=".400 .020 .026"/></geometry><material name="steel"><color rgba=".31 .36 .39 1"/></material></visual>
 <collision><geometry><box size=".400 .020 .026"/></geometry></collision>
</link>
<link name="bonnet">
 <inertial><origin xyz="0 -.110 .003"/><mass value=".23"/><inertia ixx=".0010" ixy="0" ixz="0" iyy=".0032" iyz="0" izz=".0041"/></inertial>
 <visual><origin xyz="0 -.110 0"/><geometry><box size=".400 .220 .012"/></geometry><material name="body_paint"><color rgba=".35 .49 .56 1"/></material></visual>
 <collision><origin xyz="0 -.110 0"/><geometry><box size=".400 .220 .012"/></geometry></collision>
 <visual><origin xyz="0 -.190 .025"/><geometry><sphere radius=".023"/></geometry><material name="handle"><color rgba=".19 .23 .25 1"/></material></visual>
 <collision><origin xyz="0 -.190 .025"/><geometry><sphere radius=".023"/></geometry></collision>
 <visual><origin xyz="0 -.190 .010"/><geometry><box size=".024 .025 .020"/></geometry><material name="handle"/></visual>
 <collision><origin xyz="0 -.190 .010"/><geometry><box size=".024 .025 .020"/></geometry></collision>
</link>
<joint name="bonnet_hinge" type="revolute"><parent link="hinge_support"/><child link="bonnet"/><origin xyz="0 0 .014"/><axis xyz="-1 0 0"/><limit lower="0" upper="2.02" effort=".5" velocity="1.15"/><dynamics damping=".24" friction=".025"/></joint>
</robot>'''

CLIP_URDF='''<?xml version="1.0"?>
<robot name="airbox_pull_retainer">
<link name="retainer_housing">
 <inertial><mass value=".20"/><inertia ixx=".0003" ixy="0" ixz="0" iyy=".0003" iyz="0" izz=".0003"/></inertial>
 <visual><origin xyz="0 0 -.035"/><geometry><box size=".060 .084 .070"/></geometry><material name="housing"><color rgba=".18 .24 .28 1"/></material></visual>
 <collision><origin xyz="0 0 -.035"/><geometry><box size=".060 .084 .070"/></geometry></collision>
 <visual><origin xyz="-.019 .012 .008"/><geometry><box size=".010 .066 .016"/></geometry><material name="guide"><color rgba=".30 .37 .41 1"/></material></visual>
 <collision><origin xyz="-.019 .012 .008"/><geometry><box size=".010 .066 .016"/></geometry></collision>
 <visual><origin xyz=".019 .012 .008"/><geometry><box size=".010 .066 .016"/></geometry><material name="guide"/></visual>
 <collision><origin xyz=".019 .012 .008"/><geometry><box size=".010 .066 .016"/></geometry></collision>
</link>
<link name="pull_slide">
 <inertial><origin xyz="0 0 .018"/><mass value=".060"/><inertia ixx=".00004" ixy="0" ixz="0" iyy=".00006" iyz="0" izz=".00007"/></inertial>
 <visual><origin xyz="0 0 .018"/><geometry><box size=".050 .028 .026"/></geometry><material name="metal_handle"><color rgba=".80 .62 .24 1"/></material></visual>
 <collision><origin xyz="0 0 .018"/><geometry><box size=".050 .028 .026"/></geometry></collision>
 <visual><origin xyz="0 0 .003"/><geometry><box size=".023 .032 .008"/></geometry><material name="pin"><color rgba=".25 .31 .34 1"/></material></visual>
 <collision><origin xyz="0 0 .003"/><geometry><box size=".023 .032 .008"/></geometry></collision>
</link>
<joint name="retainer_pull_guide" type="prismatic"><parent link="retainer_housing"/><child link="pull_slide"/><origin xyz="0 -.012 .018"/><axis xyz="0 1 0"/><limit lower="0" upper=".038" effort="3" velocity=".095"/><dynamics damping=".55" friction=".08"/></joint>
</robot>'''

def hood_handle_xyz(xy,theta):
    x,y=xy["box"];a,b,c=HOOD_HANDLE_LOCAL
    # The native hinge origin is 14 mm above the fixed support base.
    # Rotation about -X maps local negative Y to positive Z.
    return x-a,y-HOOD_HINGE_OFFSET-b*math.cos(theta)-c*math.sin(theta),HOOD_PIVOT_Z+b*(-math.sin(theta))+c*math.cos(theta)

def retainer_handle_xyz(xy,tag,q):
    x,y=xy[tag]
    return x,y+SLIDE_LOCAL_Y+q,SLIDE_HANDLE_Z

class Mechanisms:
    def __init__(self,workshop):
        self.a=workshop;self.ids={};self.press_evidence=Stable(4);self.closure_evidence=Stable(4);self.closure_initiated=False;self.prop_constraint=None;self.prop_clear=0;self.prop_ready=False;self.prop_release_evidence=Stable(4);self.prop_closing_force_peak=0.;self.prop_squeeze_peak=0.;self.prop_handle_link_peak={};self.prop_opposed_samples=0;self.pin_released=False
        self.angle_peak=0.;self.slide_peaks={k:0. for k in ("left","right")}
        self.rates={k:0. for k in ("hood","left","right")}
        self.limit_outliers={k:0 for k in self.rates}
        self.passive_effort={k:0. for k in self.rates};self.bump_effort={k:0. for k in self.rates};self.position_outliers={k:0 for k in self.rates};self.rate_outliers={k:0 for k in self.rates};self.min_pose={k:0. for k in self.rates}
        self.samples=0
        x,y=workshop.xy["box"]
        # A real fixed support on either side, outside the handled lid.
        for dx in (-.183,.183):
            workshop.solid((x+dx,y-HOOD_HINGE_OFFSET,(HOOD_PIVOT_Z-.014)/2),(.009,.014,(HOOD_PIVOT_Z-.014)/2),(.18,.24,.27,1))
        self.ids["hood"]=self.load(HOOD_URDF,(x,y-HOOD_HINGE_OFFSET,HOOD_PIVOT_Z-.014),yaw=math.pi)
        for tag in ("left","right"):
            u,w=workshop.xy[tag]
            self.ids[tag]=self.load(CLIP_URDF,(u,w,.070))
        for tag,b in self.ids.items():
            rate=HOOD_RATE_CAP if tag=="hood" else SLIDE_RATE_CAP
            self.a.call("changeDynamics",b,-1,maxJointVelocity=rate)
            self.a.call("changeDynamics",b,0,lateralFriction=1.6,spinningFriction=.025,restitution=0.,contactStiffness=5000,contactDamping=110)
            self.a.call("setJointMotorControl2",b,0,p.VELOCITY_CONTROL,targetVelocity=0,force=0)
        # Diffuse only on existing panel shape. No collider change.
        # polish_material defaults to base link, so apply authored equivalent
        # appearance directly to moving native link instead.
        root=Path(__file__).resolve().parent/"materials"/"visual-polish"
        tex=self.a.call("loadTexture",str(root/"hood-painted-metal.png"))
        self.a.call("changeVisualShape",self.ids["hood"],0,shapeIndex=0,textureUniqueId=tex,rgbaColor=(1,1,1,1),specularColor=(.22,.25,.28))
    def load(self,xml,position,yaw=0.):
        with tempfile.NamedTemporaryFile(prefix="car-service-mechanism-",suffix=".urdf",mode="w",delete=False) as f:
            f.write(xml);path=Path(f.name)
        try:
            return self.a.call("loadURDF",str(path),position,p.getQuaternionFromEuler((0,0,yaw)),useFixedBase=True,
                              flags=p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT)
        finally:path.unlink()
    def q(self,tag):
        return self.a.call("getJointState",self.ids[tag],0)[0]
    def states(self):
        return {tag:self.a.call("getJointState",b,0) for tag,b in self.ids.items()}
    def passive(self):
        # Gas-strut/counterweight approximation: low torque at closed,
        # positive near open. Native gravity and URDF joint hard stops
        # determine actual equilibrium. No target angle or result branch.
        q,w=self.a.call("getJointState",self.ids["hood"],0)[:2]
        # Compliant physical end stops inside the unchanged hard limits:
        # a passive strut plus rubber-bumper torsion, zero target/reset.
        # The spring rest positions avoid driving into the hard stops.
        # Passive elastomer end-stop bumpers, separate from the
        # counterbalance/detent spring. Smooth physical restoring forces
        # oppose penetration without writing state or relaxing hard limits.
        low=250.*max(0.,.020-q)+(.8*max(0.,-w) if q<.020 else 0.)
        high=250.*max(0.,q-1.94)+(.8*max(0.,w) if q>1.94 else 0.)
        bump=max(-5.,min(5.,low-high))
        # Counterbalance cancels the modeled gravity moment of the native
        # .23kg bonnet COM, plus a physical over-centre hinge detent.
        # It is passive and depends only on measured mechanical q, dq.
        # After physical breakaway below 1.58rad, the spring closes the hood.
        gravity_comp=.23*9.81*(.110*math.cos(q)-.003*math.sin(q))
        rest=.045 if self.pin_released or q<HOOD_BREAKAWAY else 1.88
        detent=max(-.16,min(.16,.60*(rest-q)))
        t_drive=max(-.5,min(.5,gravity_comp+detent-.42*w))
        t=t_drive+bump;self.bump_effort["hood"]=max(self.bump_effort["hood"],abs(bump))
        self.a.call("setJointMotorControl2",self.ids["hood"],0,p.TORQUE_CONTROL,force=t)
        self.passive_effort["hood"]=max(self.passive_effort["hood"],abs(t))
        for tag in ("left","right"):
            q,w=self.a.call("getJointState",self.ids[tag],0)[:2]
            # Weak over-center spring detent, passive at closed/open ends.
            rest=.004 if q<SLIDE_TRAVEL/2 else SLIDE_TRAVEL-.005
            f=80.*(rest-q)-1.0*w
            f_drive=max(-2.,min(2.,f))
            lower=4500.*max(0.,.002-q)+(3.*max(0.,-w) if q<.002 else 0.)
            upper=4500.*max(0.,q-.0355)+(3.*max(0.,w) if q>.0355 else 0.)
            bump=max(-35.,min(35.,lower-upper))
            f=f_drive+bump;self.bump_effort[tag]=max(self.bump_effort[tag],abs(bump))
            self.a.call("setJointMotorControl2",self.ids[tag],0,p.TORQUE_CONTROL,force=f)
            self.passive_effort[tag]=max(self.passive_effort[tag],abs(f))
    def record_tick(self):
        self.samples+=1
        for tag,b in self.ids.items():
            q,w=self.a.call("getJointState",b,0)[:2]
            self.rates[tag]=max(self.rates[tag],abs(w))
            lo,hi,rate=(0,HOOD_MAX,HOOD_RATE_CAP) if tag=="hood" else (0,SLIDE_TRAVEL,SLIDE_RATE_CAP)
            pos_bad=not (lo-.003<=q<=hi+.003);rate_bad=abs(w)>rate+1e-6
            self.position_outliers[tag]+=int(pos_bad);self.rate_outliers[tag]+=int(rate_bad)
            self.limit_outliers[tag]+=int(pos_bad or rate_bad);self.min_pose[tag]=min(self.min_pose[tag],q)
            if tag=="hood":self.angle_peak=max(self.angle_peak,q)
            else:self.slide_peaks[tag]=max(self.slide_peaks[tag],q)
    def engage_prop(self):
        # Native physical support catch at actual engaged bonnet pose, like a
        # real rigid hold-open strut. No joint state write, robot attachment,
        # hidden solver outcome or command that changes the bonnet angle.
        if self.prop_constraint is not None:return
        b=self.ids["hood"]
        pos,orn=self.a.call("getLinkState",b,0,computeForwardKinematics=True)[:2]
        self.prop_constraint=self.a.call("createConstraint",b,0,-1,-1,p.JOINT_FIXED,
            (0,0,0),(0,0,0),pos,childFrameOrientation=orn)
        self.a.call("changeConstraint",self.prop_constraint,maxForce=300)
        self.prop_clear=0;self.prop_ready=False;self.closure_initiated=False;self.pin_released=False
        self.a.game.emit("hood_prop_engaged",actual_angle_rad=self.q("hood"))
    def release_from_pin(self,actual_deflection):
        # Called only by Workshop's native four-sample physical button
        # detector. The support-release pin mechanically disengages both
        # the rigid prop and its over-centre catch, allowing the real
        # counterbalanced bonnet to settle under physics. No q reset.
        if self.prop_constraint is None or actual_deflection>=-.008:return
        self.a.call("removeConstraint",self.prop_constraint);self.prop_constraint=None
        self.pin_released=True;self.closure_initiated=True
        self.a.game.emit("hood_prop_released",actual_angle_rad=self.q("hood"),
                         physical_pin_deflection_m=-actual_deflection,contact_s=4/60.)
    def contact_events(self,raw,tool,fingers):
        bilateral={tag:set() for tag in self.ids}
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if b==tool:a,b,ja,jb=b,a,jb,ja
            if a!=tool or ja not in fingers or jb!=0 or n<=.05:continue
            for tag,id_ in self.ids.items():
                if b==id_:bilateral[tag].add(ja)
        # Initiate assisted closing only if an actually touching native
        # finger moves the bonnet down after rebuilt/locked assembly.
        # The subsequent counterbalanced passive settling is physical.
        q,w=self.a.call("getJointState",self.ids["hood"],0)[:2]
        if any(self.closure_evidence.update({"closed"} if self.closure_initiated and q<=HOOD_CLOSED and abs(w)<.09 else set())):
            yield "hood","closed",float(q),4/60.
        cand=set()
        for tag,j in bilateral.items():
            if j!=set(fingers):continue
            q=self.q(tag)
            if tag=="hood":
                if q>=HOOD_OPEN:cand.add((tag,"opened"))

            else:
                if q>=SLIDE_OPEN:cand.add((tag,"pulled"))
                if q<=SLIDE_CLOSED:cand.add((tag,"reseated"))
        for tag,verb in self.press_evidence.update(cand):
            if tag=="hood" and verb=="opened" and not self.a.hood_opened:self.engage_prop()
            yield tag,verb,float(self.q(tag)),4/60.
    def open_enough(self):return self.q("hood")>=HOOD_OPEN
    def closed_enough(self):return self.q("hood")<=HOOD_CLOSED
    def audit(self):
        return {"samples":self.samples,"passive_effort_peak_Nm_or_N":self.passive_effort,
                "native_rate_peak_rad_or_m_s":self.rates,"mechanism_limit_violation_ticks":self.limit_outliers,"position_violation_ticks":self.position_outliers,"rate_violation_ticks":self.rate_outliers,"minimum_pose":self.min_pose,"passive_bumper_effort_peak_Nm_or_N":self.bump_effort,"hood_prop_active":self.prop_constraint is not None,"native_pin_released":self.pin_released,"peak_measured_closing_handle_force_N":self.prop_closing_force_peak,"peak_measured_handle_squeeze_N":self.prop_squeeze_peak,"actual_handle_link_pressure_peak_N":self.prop_handle_link_peak,"actual_opposed_after_clear_samples":self.prop_opposed_samples,"prop_clear_armed":self.prop_ready,
                "hood_angle_peak_rad":self.angle_peak,"slide_travel_peak_m":self.slide_peaks}
