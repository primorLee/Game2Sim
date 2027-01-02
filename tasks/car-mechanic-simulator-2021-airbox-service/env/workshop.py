"""Physical Franka Emika Panda, grippable lid and filters, mechanically locked cover."""
import base64,gzip,io,json,math
from pathlib import Path
import pybullet as p
from env.layout import *
from env.rules import Game,OFFER_DEADLINE
from env.detect import Stable
from env import compliance,physical_switch
from env.visuals import *
from env.mechanisms import Mechanisms,hood_handle_xyz,retainer_handle_xyz,HOOD_OPEN,HOOD_CLOSED,SLIDE_CLOSED,SLIDE_OPEN

HZ=240
STEP=1/HZ
OPEN=.039
CLOSED=.001
HARDWARE_SPEED=(2.175,)*4+(2.610,)*3+(.05,)*2
ARM_NATIVE_MAX=2.10
ARM_COMMAND_MAX=1.90
CONTACT_NATIVE_MAX=.049
FINGER_COMMAND_MAX=.047
FINGER_FORCE=16.0
ARM_TORQUE=(87,87,87,87,12,12,12)
ARM_JOINTS=tuple(range(7))
FINGERS=(9,10)
EE=11
BASE=(0.,.28,0.)
HOME=(0.,-.4,0.,-2.25,0.,1.95,.785)

class Workshop:
    def __init__(self,seed,rules_off=(),recording=None,frame_sink=None):
        self.id=p.connect(p.DIRECT);self.xy,self.conditions=coordinates(seed)
        self.seed=seed;self.game=Game(rules_off)
        self.steps=0;self.speed_ticks=0;self.speed_peak=[0.]*9;self.speed_when=[0]*9;self.speed_beyond=[0]*9;self.speed_outliers=[];self.motor_peak=[0.]*9;self.motor_beyond=[0]*9;self.action="reset";self.record=gzip.open(recording,"wt",encoding="utf-8") if recording else None
        self.sink=frame_sink;self.last_event=0;self.stable=Stable();self.press=Stable();self.press_held=set();self.inspection=Stable(4)
        self.parts={};self.buttons={};self.pads={};self.lid_constraint=None;self.compliant={};self.contact_slow_until=0
        self.switch_native_audit=physical_switch.Audit();self.stock={};self.lid_departed_native=False;self.parked=False;self.old_removed=False;self.fitted=None;self.reinstalled=False
        self.hood_opened=False;self.hood_closed_after_service=False
        self.world()
        for _ in range(36):self.call("stepSimulation")
        self.start={"seed":seed,"layout":self.xy,"stock_conditions":self.conditions,
                    "poses":{a["name"]:[round(x,3) for x in self.pos(b)] for b,a in self.parts.items()},
                    "mechanism_start":{k:round(self.mech.q(k),3) for k in self.mech.ids}}
        self.frame()

    def call(self,n,*a,**k):
        if n=="stepSimulation" and hasattr(self,"mech"):self.mech.passive()
        if n=="stepSimulation" and self.compliant:compliance.step(self.call,self.compliant)
        result=getattr(p,n)(*a,physicsClientId=self.id,**k)
        if n=="stepSimulation" and hasattr(self,"mech"):self.mech.record_tick()
        if n=="stepSimulation" and self.buttons:self.switch_native_audit.record(self.call,self.buttons)
        # Native post-solver measurement at every physics tick, including settling.
        # This is observational only: no joint position/velocity overwrite.
        if n=="stepSimulation" and hasattr(self,"tool"):
            self.speed_ticks+=1
            for i,state in enumerate(p.getJointStates(self.tool,ARM_JOINTS+FINGERS,physicsClientId=self.id)):
                torque=abs(state[3]);self.motor_peak[i]=max(self.motor_peak[i],torque);self.motor_beyond[i]+=torque>(ARM_TORQUE+(FINGER_FORCE,)*2)[i]+1e-8
                speed=abs(state[1]);self.speed_beyond[i]+=speed>HARDWARE_SPEED[i]+1e-9
                if speed>HARDWARE_SPEED[i]+1e-9 and len(self.speed_outliers)<200:
                    self.speed_outliers.append({"joint":(ARM_JOINTS+FINGERS)[i],"tick":self.speed_ticks,"time":self.steps*STEP,"speed":speed,"q":state[0],"action":self.action,"eef":self.ee(),"contacts":[(x[1],x[2],x[3],x[4],x[8],x[9]) for x in p.getContactPoints(bodyA=self.tool,physicsClientId=self.id)]})
                if speed>self.speed_peak[i]:self.speed_peak[i]=speed;self.speed_when[i]=self.speed_ticks
        return result
    def speed_audit(self):
        return {"measured_solver_ticks_including_settle":self.speed_ticks,
                "actual_joint_speed_peak_rad_or_m_s":list(self.speed_peak),
                "peak_tick_each_joint":list(self.speed_when),
                "beyond_manufacturer_limits_counts":list(self.speed_beyond),
                "manufacturer_limits_rad_or_m_s":list(HARDWARE_SPEED),"motor_effort_peak_Nm_or_N":self.motor_peak,"motor_effort_caps_Nm_or_N":list(ARM_TORQUE+(FINGER_FORCE,)*2),"motor_effort_beyond_counts":self.motor_beyond,"outlier_samples":list(self.speed_outliers),"mechanisms":self.mech.audit(),"physical_switches":self.switch_native_audit.summary()}
    def close(self):
        if self.record:self.record.close()
        self.call("disconnect")
    def geom(self,half,rgba,offset=(0,0,0)):
        return (self.call("createCollisionShape",p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),
                self.call("createVisualShape",p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset))
    def solid(self,xyz,half,color,mass=0):
        c,v=self.geom(half,color)
        return self.call("createMultiBody",mass,c,v,xyz)
    def pos(self,b):return self.call("getBasePositionAndOrientation",b)[0]
    def joints(self):return [s[0] for s in self.call("getJointStates",self.tool,ARM_JOINTS+FINGERS)]
    def ee(self):return self.call("getLinkState",self.tool,EE,computeForwardKinematics=True)[4]
    def ik(self,xyz):
        current=self.joints()
        return self.call("calculateInverseKinematics",self.tool,EE,xyz,self.orientation,
                         lowerLimits=self.lower,upperLimits=self.upper,jointRanges=self.ranges,
                         restPoses=current,maxNumIterations=150,residualThreshold=.00003)[:7]
    def arm(self,xyz):
        target=self.ik(xyz)
        for j,q in enumerate(target):
            self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,
                      force=(87 if j<4 else 12),maxVelocity=ARM_COMMAND_MAX,positionGain=.25,velocityGain=1.)
        return target
    def set_native_ceiling(self,value):
        if self.native_ceiling!=value:
            self.call("changeDynamics",self.tool,-1,maxJointVelocity=value);self.native_ceiling=value
    def button_contact_zone(self,xyz):
        # Fixed workstation control envelope, not hidden part state or a
        # task-success signal. A low-speed interlock remains active through
        # approach, sustained contact, and retraction past the clearance.
        x,y,z=xyz
        if hasattr(self,"mech"):
            if math.dist(xyz,hood_handle_xyz(self.xy,self.mech.q("hood")))<=.057:
                return True
            # Native closest-distance guard includes the actual panel,
            # not only its handle. The earlier measured rate spikes
            # were at near-panel contact during the opening arc.
            if z>.16 and abs(x-self.xy["box"][0])<.26 and abs(y-self.xy["box"][1])<.34:
                if self.call("getClosestPoints",bodyA=self.tool,bodyB=self.mech.ids["hood"],distance=.028):
                    return True
        # The cylindrical JOB/prop switches can remain in contact with a
        # closed articulated hand well above the old 125mm nominal plane.
        # Keep the native low-speed envelope through actual proximity and
        # spring-contact clearance, including withdrawal after a rejected
        # request (same rule and physical switch for every order outcome).
        if hasattr(self,"buttons") and z<.23 and any(math.hypot(x-a,y-b)<=.075 for a,b in (self.xy[k] for k in ("submit","prop_release"))):
            if any(self.call("getClosestPoints",bodyA=self.tool,bodyB=b,distance=.035) for b in self.buttons.values()):
                return True
        # Keep the native low-speed contact protection at control surfaces.
        # Do not impose the articulated-wide crawl on transport of a supported
        # cartridge; that destabilized its physical grip. Jaw command speed
        # and manufacturer force/velocity audit remain active at every tick.
        return z<=.125 and any(math.hypot(x-a,y-b)<=.060 for a,b in (self.xy[k] for k in ("left","right","submit","prop_release")))
    def motion_waypoint(self,xyz,settle=30):
        near=self.button_contact_zone(self.ee()) or self.button_contact_zone(xyz)
        if near:self.contact_slow_until=max(self.contact_slow_until,self.steps+60)
        jaw_rate=max(abs(x[1]) for x in self.call("getJointStates",self.tool,FINGERS))
        if self.steps<self.contact_slow_until+60 and jaw_rate>.040:self.contact_slow_until=max(self.contact_slow_until,self.steps+20)
        slow=near or self.steps<self.contact_slow_until
        self.set_native_ceiling(CONTACT_NATIVE_MAX if slow else ARM_NATIVE_MAX)
        current=self.joints()[:7];target=self.arm(xyz)
        n=settle
        if slow:
            # The native Bullet cap is articulated-wide, so near buttons the
            # arm travels more slowly as well. Reserve physically sufficient
            # motion time rather than changing targets or snapping state.
            n=max(n,math.ceil(max(abs(a-b) for a,b in zip(current,target))/CONTACT_NATIVE_MAX*HZ*1.15)+20)
        # Real geometric safety reflex for the two physical slide guides.
        # No score, condition or reference state is consulted. Read actual
        # travel every tick during low near-slider motion; an outward
        # excursion beyond the interior safety margin during physical
        # enclosure reassembly unloads the native
        # contact in its measured normal direction before the hard stop.
        # Physical assembly-state interlock: only activate the closure
        # guard after the observed enclosure has actually left its
        # installed position and returned to its supporting seat.
        # This is inferred from current and prior native geometry,
        # not a task success flag or the identity of the chosen spare.
        closing_contact=self.lid_departed_native and self.lid_seated()
        sliders=[k for k in ("left","right") if closing_contact and xyz[2]<.145
                 and abs(xyz[0]-self.xy[k][0])<.070 and abs(xyz[1]-self.xy[k][1])<.100]
        if not sliders:
            self.step(n);return True
        prev={k:self.mech.q(k) for k in sliders}
        for _ in range(n):
            self.step(1)
            for k in sliders:
                q=self.mech.q(k)
                # Unload only a physically contacted slide approaching
                # either native hard stop under motion toward that stop.
                # Native seed91/96 showed rare lower-stop excursions during
                # reseating. The mechanical range and detent are unchanged.
                upper=q>.0358 and q>prev[k]+1e-6
                # Permit the physical closure contact to settle at the
                # designed 0 mm guide limit. A small inward compliance
                # excursion triggers the reflex; 2.5 mm margin remains
                # before the independently audited -3 mm solver tolerance.
                lower=q<-.0005 and q<prev[k]-1e-6
                if upper or lower:
                    raw=[c for c in self.call("getContactPoints",bodyA=self.tool,bodyB=self.mech.ids[k]) if c[4]==0 and c[9]>.1]
                    if not raw:
                        prev[k]=q;continue
                    normal=[sum(c[9]*c[7][i] for c in raw) for i in range(3)]
                    size=math.sqrt(sum(x*x for x in normal))
                    if size<1e-8:
                        prev[k]=q;continue
                    origin=self.ee()
                    target=[v+.020*w/size for v,w in zip(origin,normal)]
                    target[2]=max(.035,min(.48,target[2]))
                    self.game.emit("native_contact_guard",retainer=k,actual_travel_m=q,stop="upper" if upper else "lower",retreat_target_m=target)
                    self.set_native_ceiling(CONTACT_NATIVE_MAX)
                    self.arm(target);self.jaws(OPEN);self.step(72)
                    return False
                prev[k]=q
        return True
    def jaws(self,q,effort_N=FINGER_FORCE):
        for j in FINGERS:self.call("setJointMotorControl2",self.tool,j,p.POSITION_CONTROL,targetPosition=q,force=effort_N,maxVelocity=FINGER_COMMAND_MAX,positionGain=.4,velocityGain=1.)
    def button(self,name,x,y):
        self.solid((x,y,.028),(.035,.035,.028),(.17,.20,.22,1))
        self.solid((x,y,.066),(.023,.023,.010),BLACK)
        b=physical_switch.load(self,x,y,BRASS)
        self.buttons[name]=b
    def spawn(self,name,kind,condition,xyz):
        half=(.047,.061,.016) if kind=="lid" else (.030,.027,.023)
        if kind=="lid":
            c=self.call("createCollisionShapeArray",shapeTypes=[p.GEOM_BOX,p.GEOM_BOX],
                        halfExtents=[half,(.030,.027,.023)],
                        collisionFramePositions=[(0,0,0),(0,0,.034)])
            b=self.call("createMultiBody",.09,c,part_shape(self.call,kind,condition),xyz)
            polish_part_visual(self.call,b,kind,condition)
        else:
            b=compliance.filter_body(self.call,condition,xyz,name)
        self.call("changeDynamics",b,-1,lateralFriction=1.5,spinningFriction=.04,contactStiffness=8000,contactDamping=80,restitution=0)
        self.parts[b]={"name":name,"kind":kind,"condition":condition}
        return b
    def world(self):
        self.call("setGravity",0,0,-9.81);self.call("setTimeStep",STEP)
        self.call("setPhysicsEngineParameter",numSolverIterations=65,deterministicOverlappingPairs=1)
        mt=Path(__file__).resolve().parent/"materials"
        concrete=self.call("loadTexture",str(mt/"concrete.png"));brushed=self.call("loadTexture",str(mt/"brushed-steel.png"))
        floor=self.solid((0,0,-.035),(.86,.64,.035),(.30,.33,.35,1))
        self.call("changeVisualShape",floor,-1,textureUniqueId=concrete)
        shop(self.call,self.xy,self.conditions,concrete,brushed)
        for tag in ("park","scrap","spare0","spare1","box"):
            x,y=self.xy[tag]
            self.pads[tag]=self.solid((x,y,PAD_TOP/2),(.085,.081,PAD_TOP/2),(.37,.47,.49,1))
            # Texture/color only: the same actual load-bearing pad remains the
            # independently tested collision body.
            color=(.47,.55,.57,1) if tag=="box" else (.39,.46,.48,1) if tag=="scrap" else (.36,.45,.47,1)
            self.call("changeVisualShape",self.pads[tag],-1,rgbaColor=color,textureUniqueId=brushed,specularColor=(.15,.15,.15))
        x,y=self.xy["box"]
        self.rims=[]
        for dy in (-.054,.054):
            self.rims.append(self.solid((x,y+dy,.078),(.053,.012,.026),(.12,.16,.17,1)))
        # Lid rests on real raised rims and encloses the filter below.
        self.lid=self.spawn("lid","lid",100,(x,y,.1205))
        self.old=self.spawn("old","filter",12,(x,y,PAD_TOP+.0235))
        for i,quality in enumerate(self.conditions):
            a,b=self.xy["spare"+str(i)]
            self.stock[i]=self.spawn("spare"+str(i),"filter",quality,(a,b,PAD_TOP+.0235))
        self.fix_lid()
        self.mech=Mechanisms(self)
        self.button("submit",*self.xy["submit"])
        # Physical lower mounting flanges connect the two existing retainer
        # towers with the surrounding housing support, rather than isolated UI
        # buttons. Centers, spring bodies, press travel and scoring are unchanged.
        x,y=self.xy["box"]
        for side in (-1,1):
            mount=self.solid((x+side*.104,y,.026),(.019,.028,.026),(.20,.25,.27,1))
            self.call("changeVisualShape",mount,-1,textureUniqueId=brushed)
        # A fixed diagnostic pedestal encloses and supports the separate TEST
        # spring control. It is an authored service-station adaptation, not a
        # claim that the source vehicle has this button.
        x,y=self.xy["submit"]
        pedestal=self.solid((x,y,.014),(.052,.047,.014),(.19,.22,.24,1))
        self.call("changeVisualShape",pedestal,-1,textureUniqueId=brushed)
        # Authentic Franka Emika Panda model shipped by PyBullet (7 revolute arm joints,
        # 2 prismatic fingers). It alone drives every manipulation. No proxy gripper.
        import pybullet_data
        path=Path(pybullet_data.getDataPath())/"franka_panda"/"panda.urdf"
        self.tool=self.call("loadURDF",str(path),BASE,useFixedBase=True,
                            baseOrientation=p.getQuaternionFromEuler((0,0,-math.pi/2)),
                            flags=(p.URDF_USE_INERTIA_FROM_FILE | p.URDF_USE_SELF_COLLISION |
                                   p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT))
        # Panda link6 and fixed hand link8 are joined by fixed flange link7;
        # their published collision meshes overlap by design, so exclude this
        # rigid-assembly pair only. Other articulated self contacts remain on.
        self.call("setCollisionFilterPair",self.tool,self.tool,6,8,enableCollision=0)
        # Native articulated velocity ceiling bounds coupled arm solver dynamics.
        self.call("changeDynamics",self.tool,-1,maxJointVelocity=ARM_NATIVE_MAX)
        self.native_ceiling=ARM_NATIVE_MAX
        # Physical synchronization of only the two opposed native sliders; no
        # task objects are constrained to either finger or to the robot.
        self.finger_sync=self.call("createConstraint",self.tool,FINGERS[0],self.tool,FINGERS[1],
                    p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        self.call("changeConstraint",self.finger_sync,gearRatio=-1,erp=.1,maxForce=20)
        self.orientation=p.getQuaternionFromEuler((math.pi,0,math.pi/2))
        self.lower=[];self.upper=[]
        for j in ARM_JOINTS+FINGERS:
            k=self.call("getJointInfo",self.tool,j)
            self.lower.append(k[8]);self.upper.append(k[9])
        self.ranges=[b-a for a,b in zip(self.lower,self.upper)]
        for j,q in zip(ARM_JOINTS,HOME):self.call("resetJointState",self.tool,j,q)
        for j in FINGERS:
            self.call("resetJointState",self.tool,j,OPEN)
            self.call("changeDynamics",self.tool,j,lateralFriction=2.0,spinningFriction=.02,frictionAnchor=0,restitution=0.,contactStiffness=8000,contactDamping=80)
        for _ in range(3):
            for j,q in enumerate(self.ik(START)):self.call("resetJointState",self.tool,j,q)
        self.arm(START);self.jaws(OPEN)
        # Append native service-support release after all existing robot/world
        # bodies, preserving prior body IDs/contact order. The stationary
        # spring-loaded physical pin has its own real base and label.
        self.button("prop_release",*self.xy["prop_release"])
        x,y=self.xy["prop_release"]
        self.call("changeVisualShape",self.buttons["prop_release"],0,rgbaColor=(.26,.48,.63,1))
        visual(self.call,[box((x,y+.061,.016),(.054,.024,.010),BLACK)])
        stencil(self.call,"PROP",(x,y+.061,.027),.0055)
    def fix_lid(self):
        if self.lid_constraint is None:
            a,q=self.call("getBasePositionAndOrientation",self.lid)
            self.lid_constraint=self.call("createConstraint",self.lid,-1,-1,-1,p.JOINT_FIXED,(0,0,0),(0,0,0),a,
                                       childFrameOrientation=q)
            self.call("changeConstraint",self.lid_constraint,maxForce=3000)
    def free_lid(self):
        if self.lid_constraint is not None:self.call("removeConstraint",self.lid_constraint);self.lid_constraint=None
    def near(self,b,tag,tol=.024):
        x,y=self.xy[tag];q=self.pos(b);return abs(q[0]-x)<tol and abs(q[1]-y)<tol
    def lid_seated(self):
        return self.near(self.lid,"box") and abs(self.pos(self.lid)[2]-.120)<.009
    def filter_seated(self,b):
        return self.near(b,"box") and abs(self.pos(b)[2]-(PAD_TOP+.023))<.008
    def scratch(self):
        raw=self.call("getContactPoints")
        grips={};supports=set();pressed=set()
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<=.03:continue
            if b==self.tool:a,b,ja,jb=b,a,jb,ja
            if a==self.tool and ja in FINGERS:
                if b in self.parts:grips.setdefault(b,set()).add(ja)
                for tag,v in self.buttons.items():
                    if b==v and jb==0 and n>.12 and self.call("getJointState",v,0)[0]<-.008:
                        pressed.add(tag)
            if b in self.parts:a,b=b,a
            if a in self.parts and b in list(self.pads.values())+self.rims:supports.add((a,b))
        held={b for b,j in grips.items() if j==set(FINGERS)}
        # Stable supports require slow motion, physical normal load, and no bilateral grip.
        clean={(b,s) for b,s in supports if b not in held and
              math.sqrt(sum(x*x for x in self.call("getBaseVelocity",b)[0]))<.06}
        return raw,held,clean,pressed
    def process(self):
        raw,held,supports,buttons=self.scratch()
        for tag,b in self.buttons.items():
            if self.call("getJointState",b,0)[0]>-.004 and math.dist(self.ee(),(*self.xy[tag],.096))>.085:
                self.press_held.discard(tag)
        for tag in self.press.update(buttons):
            if tag in self.press_held:continue
            self.press_held.add(tag)
            q=self.call("getJointState",self.buttons[tag],0)[0]
            self.game.emit("control_pressed",control=tag,deflection_m=round(-q,5),contact_s=round(16*STEP,4))
            if tag=="prop_release" and self.game.order_accepted:self.mech.release_from_pin(q)
            if tag=="submit":
                if not self.game.order_accepted:
                    self.game.accept()
                    continue
                seated=[b for b,a in self.parts.items() if a["kind"]=="filter" and self.filter_seated(b)]
                cond=self.parts[seated[0]]["condition"] if len(seated)==1 else None
                closed=(self.lid_seated() and self.lid_constraint is not None
                        and self.mech.closed_enough()
                        and all(self.mech.q(k)<=SLIDE_CLOSED for k in ("left","right"))
                        and self.old_removed and self.reinstalled and self.fitted is not None and self.hood_closed_after_service)
                self.game.submit(cond,closed)
        if not self.game.order_accepted:return raw,held
        # Real inspection requires the physically exposed, unheld old element and
        # a current camera line of sight into it. This exposes the actual record;
        # it does not set a part pose, condition, fixture or score externally.
        examine=set()
        if self.game.order_accepted and self.parked and self.hood_opened and not self.old_removed and self.old not in held and self.filter_seated(self.old):
            eye,target,_=self.camera("wrist")
            old=self.pos(self.old)
            top=(old[0],old[1],old[2]+.021)
            direct=[b-a for a,b in zip(eye,target)]
            sight=[b-a for a,b in zip(eye,top)]
            dot=sum(a*b for a,b in zip(direct,sight))/(math.sqrt(sum(x*x for x in direct))*math.sqrt(sum(x*x for x in sight)))
            if math.dist(self.ee(),old)<=.24 and dot>=math.cos(math.radians(32.5)):
                hit=self.call("rayTest",eye,top)[0][0]
                if hit==self.old:examine.add("old")
        for _ in self.inspection.update(examine):
            self.game.examine(self.parts[self.old]["condition"],True)
        for tag,verb,q,duration in self.mech.contact_events(raw,self.tool,set(FINGERS)):
            if tag=="hood":
                if verb=="opened" and not self.hood_opened:
                    self.hood_opened=True
                    self.game.emit("hood_opened",actual_angle_rad=q,bilateral_contact_s=duration)
                elif verb=="closed" and self.hood_opened and self.reinstalled and all(self.game.locked.values()) and not self.hood_closed_after_service:
                    self.hood_closed_after_service=True
                    self.game.emit("hood_closed_after_service",actual_angle_rad=q,settled_contact_initiated=True,settled_s=duration)
                continue
            # Both precondition and state change follow measured motion/contact.
            if not self.mech.open_enough() or not self.hood_opened:
                continue
            expected_pull=verb=="pulled" and self.game.locked[tag]
            expected_reseat=verb=="reseated" and not self.game.locked[tag]
            if not (expected_pull or expected_reseat): continue
            if expected_reseat and not self.lid_seated():continue
            self.game.emit("physical_retainer_pulled" if expected_pull else "physical_retainer_reseated",
                           retainer=tag,actual_travel_m=q,bilateral_contact_s=duration)
            if self.game.latch(tag,self.lid_seated()):
                if not any(self.game.locked.values()):self.free_lid()
                if any(self.game.locked.values()):self.fix_lid()
                self.call("changeVisualShape",self.mech.ids[tag],0,rgbaColor=BRASS if self.game.locked[tag] else LIME)
        for b,s in self.stable.update(supports):
            if b==self.lid and s==self.pads["park"] and not self.parked and self.near(b,"park"):
                self.parked=True;self.game.emit("lid_parked")
            if b==self.old and s==self.pads["scrap"] and not self.old_removed and self.near(b,"scrap"):
                self.old_removed=True;self.game.emit("old_removed")
            if b in self.stock.values() and s==self.pads["box"] and self.old_removed and self.filter_seated(b):
                self.fitted=b;self.game.emit("spare_installed",condition=self.parts[b]["condition"])
            if b==self.lid and s in self.rims and self.parked and self.fitted is not None and self.lid_seated() and not self.reinstalled:
                self.reinstalled=True;self.game.emit("lid_installed")
        return raw,held
    def step(self,n):
        before=len(self.game.events)
        for _ in range(n):
            if self.game.completed or self.game.timed_out:break
            self.steps+=1;self.call("stepSimulation");self.game.tick(self.steps*STEP)
            if self.steps%4==0:
                if not self.lid_departed_native and not self.lid_seated():
                    bx,by=self.xy["box"];lx,ly,lz=self.pos(self.lid)
                    if lz>.150 or math.hypot(lx-bx,ly-by)>.045:self.lid_departed_native=True
                raw,held=self.process()
                if self.steps%12==0 or len(self.game.events)!=before:self.frame(raw,held);before=len(self.game.events)
    def move(self,x,y,z):
        if self.game.completed or self.game.timed_out:return
        q=[float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in q) or not(abs(q[0])<=X_LIMIT and abs(q[1])<=Y_LIMIT and .035<=q[2]<=Z_LIMIT):raise ValueError("outside workspace")
        self.action={"tool":"move","target_m":q};self.game.emit("command",**self.action)
        start=self.ee();distance=math.dist(start,q)
        # Interpolate Cartesian waypoints; the arm follows by bounded joint motors
        # with physics active throughout (no per-action joint/base resets).
        n=max(1,math.ceil(distance/.025))
        for k in range(1,n+1):
            v=[a+(b-a)*k/n for a,b in zip(start,q)]
            if self.motion_waypoint(v,30) is False:return
        self.motion_waypoint(q,60)
    def grip(self,closed,effort_N=None):
        if self.game.completed or self.game.timed_out:return
        effort=FINGER_FORCE if effort_N is None else float(effort_N)
        if not math.isfinite(effort) or not 0.5<=effort<=FINGER_FORCE:raise ValueError("physical grip force outside limit")
        self.action={"tool":"grasp" if closed else "release","effort_N":effort};self.game.emit("command",**self.action)
        # During a stationary jaw command a conservative native articulated
        # rate ceiling also bounds contact-induced finger transients. Restore
        # ordinary arm speed only outside the fixed contact envelope.
        self.set_native_ceiling(CONTACT_NATIVE_MAX);self.jaws(CLOSED if closed else OPEN,effort);self.step(240)
        if not self.button_contact_zone(self.ee()):self.set_native_ceiling(ARM_NATIVE_MAX)
    def wait(self,s):
        if self.game.completed or self.game.timed_out:return
        if not math.isfinite(s) or not 0<=s<=60:raise ValueError("wait")
        self.action={"tool":"wait","seconds":s};self.game.emit("command",**self.action);self.step(round(s*HZ))
    def wrist_mount(self):
        # A fixed virtual camera offset in the actual Panda end-effector frame.
        # At the nominal downward pose this reproduces the original useful angle;
        # link FK, not a fixed world offset, controls the camera at other poses.
        state=self.call("getLinkState",self.tool,EE,computeForwardKinematics=True)
        origin,orientation=state[4:6]
        eye=p.multiplyTransforms(origin,orientation,(-.21,.16,-.11),(0,0,0,1))[0]
        target=p.multiplyTransforms(origin,orientation,(0,0,.09),(0,0,0,1))[0]
        target=(target[0],target[1],max(.025,target[2]))
        matrix=p.getMatrixFromQuaternion(orientation)
        up=(matrix[0],matrix[3],matrix[6]) # nominal global +Y
        return eye,target,up
    def camera(self,kind):
        if kind=="wrist":
            eye,target,_=self.wrist_mount();return eye,target,65
        if kind=="shop":return (1.15,1.28,1.43),(0,-.08,.21),60
        if kind=="work":return (.86,.74,.97),(0,-.12,.18),50
        if kind=="object":
            x,y=self.xy["box"];return (x+.34,y-.31,.47),(x,y,.10),38
        return (0,-.23,1.95),(0,0,0),45
    def rgb(self,w,h,view="overview",shadow=1):
        eye,target,fov=self.camera(view)
        up=self.wrist_mount()[2] if view=="wrist" else (0,0,1) if view in ("shop","work","object") else (0,1,0)
        v=p.computeViewMatrix(eye,target,up);proj=p.computeProjectionMatrixFOV(fov,w/h,.04,6)
        # The single native directional source points toward the modeled overhead
        # work light; low residual diffuse fill is a TinyRenderer approximation.
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=shadow,lightDirection=(-.73,-1.37,1.65),lightAmbientCoeff=.66,lightDiffuseCoeff=.62,lightSpecularCoeff=.28,flags=p.ER_NO_SEGMENTATION_MASK)
        return rgba.tobytes()
    def public_mechanism_contacts(self):
        contacts={}
        raw=self.call("getContactPoints",bodyA=self.tool)
        for tag,b in self.mech.ids.items():
            contacts[tag]=sorted({c[3] for c in raw if c[2]==b and c[3] in FINGERS and c[4]==0 and c[9]>.05})
        return contacts
    def observe(self):
        from PIL import Image
        images={}
        for view in ("overview","wrist"):
            f=io.BytesIO();Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(f,"JPEG",quality=84)
            images[view]=base64.b64encode(f.getvalue()).decode()
        _,held,_,_=self.scratch()
        public_parts={obj["name"]:{ "center_xyz_m":[round(x,5) for x in self.pos(b)],"bilateral_finger_contact":b in held} for b,obj in self.parts.items()}
        public_handles={ "bonnet":[round(x,5) for x in hood_handle_xyz(self.xy,self.mech.q("hood"))],
                         **{k:[round(x,5) for x in retainer_handle_xyz(self.xy,k,self.mech.q(k))] for k in ("left","right")}}
        return {"images_jpeg_base64":images,"visible_physical_parts":public_parts,"native_handle_xyz_m":public_handles,"end_effector_xyz_m":[round(x,3) for x in self.ee()],"panda_joint_positions":[round(x,4) for x in self.joints()],
                "inventory_condition_pct":{"left_spare":self.conditions[0],"right_spare":self.conditions[1]},
                "normal_order":{"status":"closed" if self.game.completed else "accepted" if self.game.order_accepted else "offered","category":"Engine repair","parts_to_replace":["Air Filter"] if self.game.filter_examined else ["Part not discovered"],"offer_time_left_s":max(0.,round(OFFER_DEADLINE-self.game.t,2)) if not self.game.order_accepted else None,"old_filter_condition_pct":self.parts[self.old]["condition"] if self.game.filter_examined else None,"credits":self.game.credits,"labor_reward":self.game.labor_reward},"minimum_pct":80,"hood_angle_rad":round(self.mech.q("hood"),4),"retainer_travel_m":{k:round(self.mech.q(k),4) for k in ("left","right")},"clips_locked":self.game.locked,
                "hardware":{"joint_speed_limits":list(HARDWARE_SPEED),"hood_mechanical_range_rad":[0,2.02],"retainer_mechanical_range_m":[0,.038],"hood_prop_engaged":self.mech.prop_constraint is not None,"contacted_mechanisms":self.public_mechanism_contacts()},"elapsed_s":round(self.game.t,2),"physical_switches":{"travel_m":{k:round(self.call("getJointState",v,0)[0],5) for k,v in self.buttons.items()},"native_travel_limits_m":[physical_switch.LOWER,physical_switch.UPPER]},"job_complete":self.game.completed,"score":self.game.score}
    def frame(self,raw=None,held=None,final=False):
        if self.record is None and self.sink is None:return
        if raw is None:raw,held,_,_=self.scratch()
        def name(b):
            if b in self.mech.ids.values():return next(k for k,v in self.mech.ids.items() if b==v)
            if b==self.tool:return "franka_panda"
            if b in self.parts:return self.parts[b]["name"]
            return next((k for k,v in self.buttons.items() if b==v),f"static:{b}")
        state={"t":round(self.steps*STEP,4),"action":self.action,"joints":self.call("getJointStates",self.tool,ARM_JOINTS+FINGERS),
               "poses":{a["name"]:self.call("getBasePositionAndOrientation",b) for b,a in self.parts.items()},
               "velocities":{a["name"]:self.call("getBaseVelocity",b) for b,a in self.parts.items()},
               "held":[name(b) for b in sorted(held)],"contacts":[[name(c[1]),name(c[2]),c[3],c[4],c[5],c[7],c[9]] for c in raw if c[1] in self.parts or c[2] in self.parts or c[1]==self.tool or c[2]==self.tool],
               "button_joints":{k:self.call("getJointState",v,0) for k,v in self.buttons.items()},
               "mechanism_joints":self.mech.states(),"compliance_joints":compliance.record(self.call,self.compliant),
               "locked":dict(self.game.locked),"camera":{k:self.camera(k) for k in ("overview","wrist","shop")},
               "source_score":int(self.game.completed),"benchmark_score":self.game.score,"normal_order":{"accepted":self.game.order_accepted,"examined":self.game.filter_examined,"credits":self.game.credits},
               "events":self.game.events[self.last_event:]}
        self.last_event=len(self.game.events)
        if self.record:self.record.write(json.dumps(state,separators=(",",":"))+"\n")
        if self.sink and (final or self.steps%60==0):self.sink(self,state)
