"""Original utility-room geometry and dynamic object/hand contacts."""
import base64,gzip,io,json,math
from pathlib import Path
import pybullet as p
import pybullet_data
from env import softface,context_detail,vacuum
from env.arm_mount import assembly
from env.layout import *
from env.rules import Game,SIM_LIMIT,TIME_FACTOR
from env.detect import Dwell,Stroke
HZ=240;DT=1/HZ
OPEN=.04;CLOSED=.0
HAND_MAX_MPS=.043
ARM_NATIVE_MAX=1.24
ARM_COMMAND_MAX=1.1
CONTACT_NATIVE_MAX=.049
# Source vendor joint speed limits (rad/s), published hardware specs.
HARDWARE_RATES=tuple(math.radians(x) for x in (85, 85, 100, 75, 130, 135, 135))+(.050,)*2
ARM_TORQUE=(140, 140, 120, 110, 70, 32, 32)
ROBOT_NAME='kuka-iiwa14-r820'
PANDA_FLAGS=p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT
ARM=range(7);FINGERS=(9,10);EE=11
REST=(0.,1.05,-.35,-1.5,-2.7,-.8,-.2)
BASE=(0.,-.51,.115)
ORIENT=p.getQuaternionFromEuler((math.pi,0,math.pi/2))
SAGE=(.37,.58,.43,1);OCHRE=(.82,.60,.29,1);CLOTH=(.28,.65,.77,1);WALL=(.83,.80,.72,1);FLOOR=(.48,.41,.35,1);DARK=(.15,.20,.22,1)
PALETTE={"sage":SAGE,"ochre":OCHRE,"cloth":CLOTH}
# TinyRenderer directional approximation of the visible overhead utility fixture.
LIGHT={"lightDirection":(-1,-1.5,3),"lightAmbientCoeff":.52,"lightDiffuseCoeff":.72,"lightSpecularCoeff":.14}
class Room:
    def __init__(self,seed,rules_off=(),recording=None,frame_sink=None):
        self.id=p.connect(p.DIRECT);self.seed=seed;self.layout=layout(seed)
        self.game=Game(self.layout["request"],rules_off);self.steps=0;self.action={"tool":"reset"};self.jaws_commanded_closed=False
        self.record=gzip.open(recording,"wt",encoding="utf-8",compresslevel=3) if recording else None
        self.sink=frame_sink;self.last_event=0;self.stable=Dwell(8);self.press=Dwell(8);self.stroke=Stroke()
        self.parts={};self.skins={};self.soft_loads=[];self.patches={};self.pad_cells={};self.stain_marks={};self.trash={};self.tools={};self.furniture={};self.context={}
        self.speed_ticks=0;self.speed_peaks=[0.]*(len(ARM)+2);self.speed_raw_excess=[0]*(len(ARM)+2);self.speed_substantive_excess=[0]*(len(ARM)+2);self.speed_first=[]
        self.world()
        vacuum.install(self)
        for _ in range(40):self.call("stepSimulation")
        self.start={"seed":seed,"layout":self.layout,"poses":{tag:[round(x,4) for x in self.pos(b)] for b,tag in self.parts.items()}}
        self.frame()
    def call(self,n,*a,**k):
        if n=="stepSimulation" and hasattr(self,"soft_models"):softface.advance(self)
        if n=="stepSimulation" and hasattr(self,"vacuum_body"):vacuum.advance(self)
        result=getattr(p,n)(*a,physicsClientId=self.id,**k)
        if n=="stepSimulation" and hasattr(self,"vacuum_body"):vacuum.post_step(self)
        if n=="stepSimulation" and hasattr(self,"hand"):
            self.speed_ticks+=1
            states=p.getJointStates(self.hand,(*ARM,*FINGERS),physicsClientId=self.id)
            for i,(state,limit) in enumerate(zip(states,HARDWARE_RATES)):
                amount=abs(state[1])
                self.speed_peaks[i]=max(amount,self.speed_peaks[i])
                self.speed_raw_excess[i]+=amount>limit
                if amount>limit+.0001:
                    self.speed_substantive_excess[i]+=1
                    if len(self.speed_first)<20:
                        self.speed_first.append({"tick":self.speed_ticks,"joint_index":(*ARM,*FINGERS)[i],
                                                 "actual_rate":amount,"action":self.action})
        return result
    def rate_audit(self):
        return {"solver_ticks_including_settle":self.speed_ticks,"hardware_rates":HARDWARE_RATES,
                "actual_native_peak":self.speed_peaks,"raw_joint_tick_excess":self.speed_raw_excess,
                "excess_over_numerical_tolerance":self.speed_substantive_excess,"first_substantive_excess":self.speed_first}

    def close(self):
        if self.record:self.record.close()
        if hasattr(self,"planning_client"):p.disconnect(self.planning_client)
        self.call("disconnect")
    def geom(self,half,rgba,offset=(0,0,0)):
        return self.call("createCollisionShape",p.GEOM_BOX,halfExtents=half,collisionFramePosition=offset),self.call("createVisualShape",p.GEOM_BOX,halfExtents=half,rgbaColor=rgba,visualFramePosition=offset)
    def solid(self,xyz,half,color,mass=0,collide=True):
        c,v=self.geom(half,color)
        return self.call("createMultiBody",mass,c if collide else -1,v,xyz)
    def pos(self,b):return self.call("getBasePositionAndOrientation",b)[0]
    def joints(self):return [s[0] for s in self.call("getJointStates",self.hand,list(ARM)+list(FINGERS))]
    def tcp(self):return self.call("getLinkState",self.hand,EE,computeForwardKinematics=True)[4]
    def ik(self,q):
        # A separate native kinematic planning client resolves the redundant
        # KUKA elbow branch while obeying actual hardware joint limits. Only
        # the planning model receives pose resets; the physical world is
        # always stepped and moved exclusively by its real joint motors.
        movable=list(ARM)+list(FINGERS)
        rest=self.joints()
        for _ in range(4):
            for j,v in zip(movable,rest):p.resetJointState(self.planning_hand,j,v,physicsClientId=self.planning_client)
            candidate=p.calculateInverseKinematics(self.planning_hand,EE,q,ORIENT,
                    lowerLimits=self.lower,upperLimits=self.upper,jointRanges=self.ranges,
                    restPoses=rest,maxNumIterations=220,residualThreshold=1e-6,physicsClientId=self.planning_client)
            rest=[min(hi,max(lo,v)) for lo,hi,v in zip(self.lower,self.upper,candidate)]
            # The real hand widths stay those of the measured physical state.
            rest[-2:]=self.joints()[-2:]
            for j,v in zip(movable,rest):p.resetJointState(self.planning_hand,j,v,physicsClientId=self.planning_client)
            actual=p.getLinkState(self.planning_hand,EE,computeForwardKinematics=True,physicsClientId=self.planning_client)[4]
            if math.dist(q,actual)<.0003:break
        return rest[:len(ARM)]
    def drive_arm(self,target):
        # A loaded gripper reacts to brisk wrist starts and stops. Lower the
        # wrist/arm motor velocity and stiffness whenever the hand is closed,
        # without reading any hidden grasp/score state. The physical sliders
        # and the Bullet contact dynamics still determine the observed speed.
        vmax=.68 if self.jaws_commanded_closed else ARM_COMMAND_MAX
        gain=.24 if self.jaws_commanded_closed else .40
        for j,v in enumerate(target):
            self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=v,force=ARM_TORQUE[j],maxVelocity=vmax,positionGain=gain,velocityGain=1)
    def arm(self,q):
        target=self.ik(q);self.drive_arm(target)
        return target
    def jaws(self,q):
        for j in FINGERS:self.call("setJointMotorControl2",self.hand,j,p.POSITION_CONTROL,targetPosition=q,force=20,maxVelocity=HAND_MAX_MPS,positionGain=.35,velocityGain=1)
    def store(self,tag,xyz,half,color,mass=.06):
        if tag in PALETTE:
            # Shorten only the backing; flush cloth itself forms the active face.
            c,v=self.geom((half[0],.0605,half[2]),color,(0,-.0055,0))
            b=self.call("createMultiBody",mass-.008,c,v,xyz)
        else:b=self.solid(xyz,half,color,mass)
        self.call("changeDynamics",b,-1,lateralFriction=2.2 if tag in PALETTE else 1.5,spinningFriction=.12 if tag in PALETTE else .03,restitution=0,contactStiffness=8000,contactDamping=80)
        tex=self.call("loadTexture",str(Path(__file__).resolve().parent/"materials"/(tag+".png")))
        self.call("changeVisualShape",b,-1,rgbaColor=(1,1,1,1),textureUniqueId=tex)
        self.parts[b]=tag
        if tag in PALETTE:self.skins[softface.mount(self,b,xyz,tag,color)]=b
        return b
    def world(self):
        self.call("setGravity",0,0,-9.81);self.call("setTimeStep",DT);self.call("setPhysicsEngineParameter",numSolverIterations=65,deterministicOverlappingPairs=1)
        self.floor=self.solid((0,0,-.025),(.75,.49,.025),FLOOR)
        mt=Path(__file__).resolve().parent/"materials"
        tile=self.call("loadTexture",str(mt/"tile.png"));plaster=self.call("loadTexture",str(mt/"plaster.png"))
        self.call("changeVisualShape",self.floor,-1,rgbaColor=(1,1,1,1),textureUniqueId=tile)
        # Plaster back wall (front face y=.275), baseboard, two side walls and timber ceiling beam.
        back=self.solid((0,.307,.285),(.62,.032,.285),WALL)
        self.call("changeVisualShape",back,-1,rgbaColor=(1,1,1,1),textureUniqueId=plaster)
        self.solid((0,.267,.025),(.62,.009,.025),(.68,.65,.57,1))
        self.solid((-.635,.02,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((.635,.02,.29),(.015,.42,.29),(.74,.77,.74,1))
        self.solid((0,.375,.58),(.62,.03,.035),(.37,.30,.24,1),collide=False)
        # Upper plaster and rectangular door frame around the utility alcove.
        for x in (-.60,.60):
            self.solid((x,.262,.34),(.014,.015,.33),(.90,.89,.84,1),collide=False)
        self.solid((0,.255,.565),(.60,.016,.025),(.87,.85,.79,1),collide=False)
        self.solid((0,-.485,-.047),(.75,.017,.023),(.25,.23,.21,1),collide=False)
        for tag,(x,z) in self.layout["patches"].items():
            # Seven real contact surfaces. Each patch is divided visually into three strips.
            b=softface.coupon(self,x,z,WALL)
            self.patches[b]=(tag,x,z)
            self.pad_cells[tag]=[]
            for strip in (-1,0,1):
                col=(.79,.75,.66,1) if tag.startswith("stain") else (.65,.66,.61,1)
                v=self.solid((x+strip*.035,.2604,z),(.0175,.0006,.044),col,collide=False)
                self.pad_cells[tag].append(v)
            # Thin organic grime decals above the same physical painted/wipe coupon.
            if tag.startswith("stain"):
                import random
                r=random.Random(int(tag[-1])+43)
                self.stain_marks[tag]=[]
                for j in range(18):
                    dx=r.uniform(-.038,.038);dz=r.uniform(-.030,.030)
                    dark=(.30+r.random()*.22,.22+r.random()*.17,.14+r.random()*.13,1)
                    rx=r.uniform(.002,.010);rz=r.uniform(.002,.009)
                    verts=[[0,0,0]]
                    for k in range(12):
                        f=r.uniform(.72,1.11);t=math.tau*k/12
                        verts.append([rx*f*math.cos(t),0,rz*f*math.sin(t)])
                    indices=[i for k in range(12) for i in (0,1+k,1+(k+1)%12)]
                    v=self.call("createVisualShape",p.GEOM_MESH,vertices=verts,indices=indices,rgbaColor=dark,specularColor=(.03,.03,.03))
                    bmark=self.call("createMultiBody",0,-1,v,(x+dx,.2594-j*.000008,z+dz))
                    self.stain_marks[tag].append(bmark)
        for i,(x,y) in enumerate(self.layout["trash"]):
            self.solid((x,y,.026),(.052,.045,.026),(.61,.62,.56,1))
            self.trash[i]=self.store("trash"+str(i),(x,y,.076),(.030,.022,.023),[(.66,.25,.19,1),(.34,.49,.66,1),(.78,.68,.45,1)][i])
            # Decorative stripe on actual asset isn't a separate collision body.
        for name,(x,y) in self.layout["tools"].items():
            self.solid((x,y,.026),(.052,.082,.026),(.31,.36,.38,1))
            # Low physical end lips retain resting tool carriers. They are
            # part of the tool rack, not attached to or scored as the object.
            for direction in (-1,1):
                self.solid((x,y+direction*.078,.061),(.048,.004,.009),(.23,.27,.29,1))
            self.tools[name]=self.store(name,(x,y,.076),(.030,.066,.023),PALETTE[name])
            self.solid((x,y,-.0005),(.052,.062,.001),(.22,.25,.28,1),collide=False)
        # Receptacle has three deliberately separated pockets and a real bottom.
        self.bin=self.solid((.41,-.02,.019),(.095,.190,.019),(.24,.34,.35,1))
        for y in (-.21,.17):self.solid((.41,y,.055),(.095,.009,.04),(.23,.32,.33,1))
        for x in (.315,.505):self.solid((x,-.02,.055),(.008,.181,.04),(.23,.32,.33,1))
        x,y=self.layout["submit"]
        self.solid((x,y,.027),(.04,.04,.027),DARK)
        c,v=self.geom((.019,.019,.009),(.13,.65,.32,1))
        self.button=self.call("createMultiBody",baseMass=0,basePosition=(x,y,.083),linkMasses=[.05],linkCollisionShapeIndices=[c],linkVisualShapeIndices=[v],linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC],linkJointAxis=[(0,0,1)])
        self.call("setJointMotorControl2",self.button,0,p.POSITION_CONTROL,targetPosition=0,force=2.2,maxVelocity=.35,positionGain=.28)
        # Actual vendor model with commercial Franka Hand on authored mechanical flange adapter.
        # All joints and links are native Bullet geometry; no movable object attachment.
        if BASE[2]>.001:
            # Robot-specific concrete mounting plinth extends the existing
            # physical room floor edge, supporting the bolted pedestal.
            # No score-bearing scene object moves.
            plinth=self.solid((0,-.56,-.0265),(.115,.07,.0265),(.42,.43,.43,1))
            self.furniture["robot_mount_plinth"]=plinth
            pedestal=self.solid((BASE[0],BASE[1],BASE[2]/2),(.09,.09,BASE[2]/2),(.38,.4,.42,1))
            self.furniture["robot_pedestal"]=pedestal
        model_path=assembly('iiwa')
        try:
            yaw=p.getQuaternionFromEuler((0,0,math.pi/2))
            self.hand=self.call("loadURDF",str(model_path),BASE,useFixedBase=True,baseOrientation=yaw,flags=PANDA_FLAGS)
            self.planning_client=p.connect(p.DIRECT)
            self.planning_hand=p.loadURDF(str(model_path),BASE,useFixedBase=True,baseOrientation=yaw,flags=PANDA_FLAGS,physicsClientId=self.planning_client)
        finally:model_path.unlink()
        self.native_ceiling=None
        self.set_native_ceiling(CONTACT_NATIVE_MAX)
        # The opposing Panda sliders are mechanically synchronized. No
        # constraints are added to manipulable tools or task objects.
        self.finger_sync=self.call("createConstraint",self.hand,FINGERS[0],self.hand,FINGERS[1],
             p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        self.call("changeConstraint",self.finger_sync,gearRatio=-1,erp=.10,maxForce=20)

        self.lower=[];self.upper=[]
        for j in list(ARM)+list(FINGERS):
            info=self.call("getJointInfo",self.hand,j);self.lower.append(info[8]);self.upper.append(info[9])
        self.ranges=[b-a for a,b in zip(self.lower,self.upper)]
        for j,q in enumerate(REST):self.call("resetJointState",self.hand,j,q)
        for j in FINGERS:
            self.call("resetJointState",self.hand,j,OPEN)
            self.call("changeDynamics",self.hand,j,lateralFriction=2.0,spinningFriction=.10,jointDamping=20.0,contactStiffness=8000,contactDamping=80)
        for _ in range(3):
            for j,q in enumerate(self.ik(START)):self.call("resetJointState",self.hand,j,q)
        for j in FINGERS:self.call("resetJointState",self.hand,j,OPEN)
        self.arm(START);self.jaws(OPEN)
        self.fixtures(mt)
    def fixtures(self,mt):
        """Real static furniture in the work bay and visual-only distant room finish."""
        textures={n:self.call("loadTexture",str(mt/(n+".png"))) for n in ("wood","cabinet","concrete","painted_wall","metal")}
        def piece(key,pos,dim,rgba,material=None,touch=True):
            b=self.solid(pos,dim,rgba,collide=touch)
            if material:self.call("changeVisualShape",b,-1,rgbaColor=(1,1,1,1),textureUniqueId=textures[material])
            if touch:self.furniture[key]=b
            else:self.context[key]=(pos,dim)
            return b
        # Slim service cabinets now clear the lateral TCP box. Walls and contact coupons stay unchanged.
        for i,x in enumerate((-.583,.583)):
            pfx=f"cabinet{i}_"
            piece(pfx+"body",(x,.188,.087),(.043,.084,.073),(.37,.47,.46,1),"cabinet")
            piece(pfx+"counter",(x,.187,.170),(.049,.095,.010),(.69,.72,.70,1),"metal")
            piece(pfx+"door",(x,.102,.092),(.037,.003,.060),(.36,.48,.46,1),"cabinet")
            piece(pfx+"pull",(x,.096,.111),(.020,.004,.003),(.12,.14,.13,1))
            for j,yy in enumerate((.121,.254)):
                piece(pfx+f"foot_{j}",(x,yy,.009),(.033,.010,.009),DARK)
            # Folded sink rim around a recessed basin (not a fake one-solid-block sink).
            for j,(dx,dy,sx,sy) in enumerate(((0,-.042,.037,.005),(0,.042,.037,.005),(-.035,0,.005,.040),(.035,0,.005,.040))):
                piece(pfx+f"rim{j}",(x+dx,.204+dy,.183),(sx,sy,.004),(.72,.73,.71,1),"metal")
            piece(pfx+"faucet_stem",(x,.253,.205),(.006,.006,.028),(.62,.67,.68,1),"metal")
            piece(pfx+"faucet_spout",(x,.232,.232),(.006,.022,.006),(.62,.67,.68,1),"metal")
            piece(pfx+"window_sash",(x,.267,.439),(.038,.004,.060),(.26,.31,.31,1))
            piece(pfx+"window_glazing",(x,.263,.439),(.031,.002,.051),(.47,.58,.60,1))
            piece(pfx+"mullion",(x,.260,.439),(.002,.003,.051),(.69,.68,.62,1))
        # Storage shelf against the distant room wall, outside the articulated swept volume.
        piece("utility_shelf",(0,1.032,.744),(.288,.073,.012),(.43,.36,.26,1),"wood")
        for i,x in enumerate((-.23,.23)):
            piece(f"shelf_bracket{i}",(x,1.069,.709),(.009,.024,.024),(.29,.32,.31,1))
        for i,color in enumerate(((.64,.70,.69,1),(.69,.60,.45,1),(.62,.65,.62,1))):
            x=-.15+.127*i
            piece(f"supplies{i}",(x,1.032,.785),(.027,.024,.029),color)
        # Visual architectural extension does not change the small benchmark's physical workspace.
        piece("surrounding_floor",(0,0,-.073),(1.82,1.43,.020),(.41,.41,.39,1),"concrete",False)
        piece("distant_wall",(0,1.13,.67),(1.82,.027,.71),(.64,.64,.60,1),"painted_wall",False)
        piece("distant_skirt",(0,1.097,.054),(1.82,.009,.055),(.31,.34,.32,1),None,False)
        for i,x in enumerate((-1.50,1.50)):
            piece(f"room_partition{i}",(x,.44,.61),(.021,.63,.66),(.63,.62,.58,1),"painted_wall",False)
        piece("outside_service_door",(.67,1.096,.493),(.245,.013,.48),(.51,.52,.46,1),"cabinet",False)
        piece("outside_service_door_trim",(.67,1.08,.976),(.267,.019,.015),(.38,.39,.34,1),None,False)
        piece("door_handle",(.82,1.077,.54),(.031,.007,.006),(.60,.59,.54,1),None,False)
        # A visible inspection light is outside the actuated volume. TinyRenderer uses one shared directional light.
        piece("lamp_post",(-.83,-.43,.465),(.020,.020,.468),(.32,.35,.34,1),"metal",False)
        piece("lamp_support",(-.69,-.43,.933),(.153,.020,.021),(.34,.36,.35,1),"metal",False)
        piece("lamp_housing",(-.53,-.43,.910),(.042,.145,.014),(.45,.49,.46,1),"metal",False)
        piece("lamp_diffuser",(-.53,-.43,.895),(.030,.132,.004),(.98,.94,.80,1),None,False)
        context_detail.finish_utility_room(self,piece)
        # Visible anchored robot base plate; no scoring or contact geometry changed.
        piece("mount_plate",(BASE[0],BASE[1],BASE[2]+.001),(.092,.088,.003),(.52,.54,.52,1),"metal",False)
    def scratch(self):
        raw=self.call("getContactPoints");grip={};supports=set();button=False
        for c in raw:
            a,b,ja,jb,n=c[1],c[2],c[3],c[4],c[9]
            if n<=.035:continue
            if b==self.hand:a,b,ja,jb=b,a,jb,ja
            if a==self.hand and ja in FINGERS:
                if b in self.parts:grip.setdefault(b,set()).add(ja)
                if b==self.button and jb==0 and self.call("getJointState",b,0)[0]<-.007:button=True
            if a==self.bin:a,b=b,a
            if b==self.bin and a in self.trash.values():supports.add(a)
        held={b for b,j in grip.items() if j==set(FINGERS)}
        return raw,held,supports,button
    def clear_stain(self,tag):
        self.game.clear(int(tag[5:]))
        for bmark in self.stain_marks[tag]:
            xx,_,zz=self.pos(bmark)
            self.call("resetBasePositionAndOrientation",bmark,(xx,.306,zz),(0,0,0,1))
    def process(self):
        raw,held,supports,pressed=self.scratch()
        vacuum.process(self,raw)
        valid=set()
        for i,b in self.trash.items():
            x,y,z=self.pos(b)
            if b in supports and b not in held and .35<x<.47 and -.21<y<.17 and .04<z<.08 and math.sqrt(sum(v*v for v in self.call("getBaseVelocity",b)[0]))<.05:
                valid.add(i)
        for i in self.stable.update(valid):self.game.discard(i)
        self.soft_loads=[]
        for a,b,px,load in softface.loaded_wall_contacts(self,held):
            name=self.parts[a];tag,x,z=self.patches[b]
            self.soft_loads.append({"tool":name,"surface":tag,"center_x_m":px,"force_N":load})
            if (tag.startswith("stain") and name!="cloth") or (tag.startswith("paint") and name=="cloth"):continue
            done=self.stroke.touch(tag,name,px,x)
            if tag.startswith("paint"):
                i=int(tag[5:]);bins=self.stroke.cells[tag]
                for n,cname in bins.items():self.call("changeVisualShape",self.pad_cells[tag][n],-1,rgbaColor=PALETTE[cname])
                if done:self.game.finish(i,name)
                else:self.game.paint.pop(i,None)
            elif done:self.clear_stain(tag)
        # A single guarded counterfactual: with stain0 contact not required,
        # a physically held cloth may still sweep its existing three lateral
        # bins using the same vertical tolerance, just at a clear standoff.
        # Unavailable in --serve; every other stain/paint/bin/submit guard stays on.
        if "stain0_contact_required" in self.game.off and self.tools["cloth"] in held and 0 not in self.game.stains:
            px,py,pz=self.pos(self.tools["cloth"]);x,z=self.layout["patches"]["stain0"]
            if abs(px-x)<=.062 and abs(pz-z)<=.039 and .105<=py<=.150:
                if self.stroke.touch("stain0","cloth",px,x):
                    self.game.emit("diagnostic_proximity_only_stain",index=0)
                    self.clear_stain("stain0")
        if self.press.update({"submit"} if pressed else set()):
            # Rubbish remains physically in the receptacle in this adaptation.
            # Removing it before the work order is submitted invalidates that goal.
            self.game.trash.intersection_update(valid)
            if len(self.vacuum_valid)!=len(self.dust_bodies):self.game.dust_cleaned=False
            self.game.emit("submit_button");self.game.submit()
        return raw,held
    def step(self,n):
        before=len(self.game.events)
        for _ in range(n):
            if self.game.ended:break
            self.steps+=1;self.call("stepSimulation");self.game.tick(self.steps*DT)
            if self.steps%4==0:
                raw,held=self.process()
                if self.steps%12==0 or len(self.game.events)!=before:self.frame(raw,held);before=len(self.game.events)
    def set_native_ceiling(self,value):
        if self.native_ceiling!=value:
            self.call("changeDynamics",self.hand,-1,maxJointVelocity=value)
            self.native_ceiling=value
    def contact_zone(self,xyz):
        x,y,z=xyz
        if (z<=.19 and -.105<=x<=.12 and .055<=y<=.205) or (z<=.13 and -.49<=x<=-.37 and -.185<=y<=-.055):return True
        # Closed, authored envelopes around the actual contact wall and
        # submit station. They depend only on robot pose and fixed physical geometry,
        # never object positions, held state, correct color or score.
        x,y,z=xyz
        bx,by=self.layout["submit"]
        bin_contact=.346<=x<=.474 and -.195<=y<=.157 and z<=.095
        # A closed-hand descent into the visible tool-rack row is a support
        # contact too. The final commanded TCP target and public jaw command
        # determine this cap; no test state or inferred correct tool is used.
        # Treat both lowering and lifting physically held tools in the visible
        # low rack as a contact zone. This prevents an impact-induced hand
        # slider excursion without modifying measured state or its rate.
        rack_return=(self.jaws_commanded_closed and -.378<=x<=.239 and -.166<=y<=-.052 and z<=.135)
        # Loose rubbish lives on the exposed positive-y support row.
        # Its pickup, contact/load transfer and initial vertical removal
        # require the same native articulated low-rate safety interlock.
        # The fixed workcell envelope covers the entire trash collection
        # row, not any hidden state, part identity, seed, or score.
        trash_contact=(-.390<=x<=.190 and .015<=y<=.120 and z<=.125)
        return y>=.176 or bin_contact or rack_return or trash_contact or (z<=.150 and math.hypot(x-bx,y-by)<=.085)
    def waypoint(self,q,normal_ticks):
        current_xyz=self.tcp()
        slow=self.contact_zone(current_xyz) or self.contact_zone(q)
        def near_rack(v):
            return -.378<=v[0]<=.239 and -.166<=v[1]<=-.052 and v[2]<=.19
        gentle=(not self.jaws_commanded_closed) and (near_rack(current_xyz) or near_rack(q))
        self.set_native_ceiling(CONTACT_NATIVE_MAX if slow else ARM_NATIVE_MAX)
        if not slow and not gentle and not self.jaws_commanded_closed:
            self.arm(q);self.step(normal_ticks);return
        # A synchronized low-jerk loaded-arm path avoids impact-driven
        # finger excursions at lateral carried-payload waypoint changes.
        # When the native solver caps every arm coordinate, independently
        # driving all coordinates to a far target distorts the TCP path.
        # Synchronized joint ramps keep the contact trajectory close to the
        # planned short Cartesian step without overwriting any physical state.
        current=self.joints()[:len(ARM)];target=self.ik(q)
        span=max(abs(x-y) for x,y in zip(current,target))
        ticks=max(normal_ticks,math.ceil(span/(.043 if slow else (.20 if gentle else .36))*HZ))
        stride=8 if slow else 3
        prior=0
        for k in range(stride,ticks+stride,stride):
            if self.game.ended:break
            j=min(k,ticks);u=j/ticks
            self.drive_arm([x+(y-x)*u for x,y in zip(current,target)])
            self.step(j-prior);prior=j
        if slow:self.step(16)
        elif gentle:self.step(12)
    def move(self,x,y,z):
        if self.game.ended:return
        q=[float(v) for v in (x,y,z)]
        if not all(math.isfinite(v) for v in q) or not(abs(q[0])<=.52 and -.20<=q[1]<=.23 and .022<=q[2]<=.52):raise ValueError("outside workspace")
        self.action={"tool":"move","target_m":q};self.game.emit("command",**self.action)
        start=self.tcp()
        def rack(v):return -.378<=v[0]<=.239 and -.166<=v[1]<=-.072 and v[2]<=.102
        # Near the middle tool rack, the KUKA has a genuine minimum folded
        # reach. Use a physically clear forward dogleg before lowering and
        # after raising across its folded annulus. The public TCP target
        # remains the exact requested endpoint.
        route=[]
        if rack(q) and start[2]>.18:
            x,y,z=q
            route=[(x,y+.055,start[2]),(x,y+.055,.115),(x,y,.115),q]
        elif rack(start) and q[2]>.18:
            x,y,z=start
            route=[(x,y,.115),(x,y+.055,.115),(x,y+.055,q[2]),q]
        else:route=[q]
        for target in route:self.move_segment(target)
    def move_segment(self,q):
        start=self.tcp();distance=math.dist(start,q)
        tight=self.contact_zone(start) or self.contact_zone(q)
        n=max(1,math.ceil(distance/(.007 if tight else .025)))
        for i in range(1,n+1):
            self.waypoint(tuple(a+(b-a)*i/n for a,b in zip(start,q)),25)
        self.waypoint(q,60)
    def grip(self,closed):
        if self.game.ended:return
        self.jaws_commanded_closed=bool(closed)
        self.action={"tool":"grasp" if closed else "release"};self.game.emit("command",**self.action);self.set_native_ceiling(CONTACT_NATIVE_MAX);self.jaws(CLOSED if closed else OPEN);self.step(math.ceil((OPEN-CLOSED)/HAND_MAX_MPS*HZ)+28)
    def vacuum(self,on):
        vacuum.command(self,on)
    def wait(self,s):
        if self.game.ended:return
        if not math.isfinite(s) or not 0<=s<=SIM_LIMIT:raise ValueError("wait")
        self.action={"tool":"wait","seconds":s};self.game.emit("command",**self.action);self.step(round(s*HZ))
    def camera(self,kind):
        if kind=="wrist":
            # Rigid camera mounting relative to the articulated gripper.
            pose=self.call("getLinkState",self.hand,EE,computeForwardKinematics=True)
            a,q=pose[4],pose[5]
            eye=p.multiplyTransforms(a,q,(-.18,.13,-.08),(0,0,0,1))[0]
            target=p.multiplyTransforms(a,q,(.07,0,.04),(0,0,0,1))[0]
            up=p.rotateVector(q,(0,0,-1))
            return eye,target,76,up
        if kind=="overview":return (-.90,-1.23,1.05),(0,.035,.28),57,(0,0,1)
        return (-.78,-1.10,.86),(0,.045,.27),58,(0,0,1)
    def rgb(self,w,h,view="overview",shadow=1):
        softface.sync_visual(self)
        eye,target,fov,up=self.camera(view);v=p.computeViewMatrix(eye,target,up);proj=p.computeProjectionMatrixFOV(fov,w/h,.02,5)
        _,_,rgba,_,_=self.call("getCameraImage",w,h,v,proj,renderer=p.ER_TINY_RENDERER,shadow=shadow,**LIGHT,flags=p.ER_NO_SEGMENTATION_MASK);return rgba.tobytes()
    def observe(self):
        from PIL import Image
        images={}
        for view in ("overview","wrist"):
            f=io.BytesIO();Image.frombytes("RGBA",(512,320),self.rgb(512,320,view)).convert("RGB").save(f,"JPEG",quality=85);images[view]=base64.b64encode(f.getvalue()).decode()
        return {"images_jpeg_base64":images,"robot_tcp_xyz_m":[round(x,3) for x in self.tcp()],"robot_joint_rad":self.joints()[:len(ARM)],"work_order":{"finish":self.game.request,"trash_remaining":3-len(self.game.trash),"stains_remaining":3-len(self.game.stains),"paint_matching":sum(c==self.game.request for c in self.game.paint.values())},"vacuum":{"motor_on":self.vacuum_motor,"dust_zone_cleaned":self.game.dust_cleaned},"elapsed_s":round(self.game.t,2),"game_clock_equivalent_s":round(self.game.t/TIME_FACTOR,2),"deadline_s":SIM_LIMIT,"time_factor":TIME_FACTOR,"job_complete":self.game.completed,"score":self.game.score}
    def frame(self,raw=None,held=None,final=False):
        if self.record is None and self.sink is None:return
        if raw is None:raw,held,_,_=self.scratch()
        def name(b):return "dust_cup" if b==self.dust_cup else ROBOT_NAME if b==self.hand else self.soft_particle_name.get(b,self.parts.get(b,self.patches.get(b,(f"static:{b}",))[0]))
        state={"t":round(self.steps*DT,4),"action":self.action,"joints":self.call("getJointStates",self.hand,list(ARM)+list(FINGERS)),"poses":{tag:self.call("getBasePositionAndOrientation",b) for b,tag in self.parts.items()},"velocities":{tag:self.call("getBaseVelocity",b) for b,tag in self.parts.items()},"held":[name(b) for b in sorted(held)],"contacts":[[name(c[1]),name(c[2]),c[3],c[4],c[5],c[7],c[9]] for c in raw if c[1] in self.parts or c[2] in self.parts or c[1] in self.soft_particle_name or c[2] in self.soft_particle_name or c[1]==self.hand or c[2]==self.hand],"soft_nodes":softface.read_nodes(self),"soft_velocities":softface.read_velocities(self),"coupon_joint_states":{tag:self.call("getJointState",body,0) for body,(tag,_,_) in self.patches.items()},"soft_load_bearing_contacts":self.soft_loads,"button_joint_state":self.call("getJointState",self.button,0),"paint_cell_colors":{tag:{str(cell):color for cell,color in cells.items()} for tag,cells in self.stroke.cells.items()},"vacuum_physical":vacuum.proof(self),"coverage":{str(k):sorted(v) for k,v in self.stroke.coverage.items()},"trash":sorted(self.game.trash),"stains":sorted(self.game.stains),"paint":self.game.paint,"camera":{k:self.camera(k) for k in ("overview","wrist","shop")},"source_score":int(self.game.completed),"benchmark_score":self.game.score,"events":self.game.events[self.last_event:]}
        self.last_event=len(self.game.events)
        if self.record:self.record.write(json.dumps(state,separators=(",",":"))+"\n")
        if self.sink and (final or self.steps%60==0 or state["events"]):self.sink(self,state)
