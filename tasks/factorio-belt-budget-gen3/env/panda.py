"""Native Kinova Gen3 7-DOF (Menagerie exact source) with mechanically mounted Franka Hand; real mounted Franka Hand and physical finger contacts."""
import math
import pybullet as p
import pybullet_data
from env.build_gen3 import build
import random

FINGERS=(9,10)
TCP=11
HOME=(0.,.6,0.,-1.4,0.,.8,0.)
MOVABLE=tuple(range(7))+FINGERS
ARM=tuple(range(7))
TORQUE=(39,39,39,39,9,9,9)
SPEED=1.1
MAX_NATIVE=1.2
CONTACT_NATIVE=.049
OPEN=.039
CLOSED=.001
MAX_FINGER_SPEED=.044
FINGER_FORCE=16.
SELF_LINKS_6_8=(6,8)  # Authored fixed wrist shells, same rigid assembly.
class Panda:
    def __init__(self, call):
        path=build()
        self.call=call
        # Physical fixed mounting pedestal; robot base is not floating.
        pc=call("createCollisionShape",p.GEOM_CYLINDER,radius=.105,height=.335)
        pv=call("createVisualShape",p.GEOM_CYLINDER,radius=.105,length=.335,rgbaColor=(.34,.39,.41,1))
        self.pedestal=call("createMultiBody",0,pc,pv,(-.04,0,.1675))
        self.body=call("loadURDF",str(path),basePosition=(-.04,0,.335),useFixedBase=True,
                       flags=p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT)
        # Native rigid wrist/adapter/hand collision geometry; all non-parent links enabled.
        # Native articulated ceiling applies after solver impulses, including
        # coupled arm dynamics. Retain a separate lower parallel hand limit.
        call("changeDynamics",self.body,-1,maxJointVelocity=MAX_NATIVE)
        self.native_speed=MAX_NATIVE
        # Physically synchronize the opposed hand slides, never weld a part.
        sync=call("createConstraint",self.body,FINGERS[0],self.body,FINGERS[1],
                  p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        call("changeConstraint",sync,gearRatio=-1,erp=.1,maxForce=20)
        self.scratch=p.connect(p.DIRECT)
        self.ik=p.loadURDF(str(path),basePosition=(-.04,0,.335),useFixedBase=True,
             flags=p.URDF_IGNORE_VISUAL_SHAPES|p.URDF_IGNORE_COLLISION_SHAPES,
             physicsClientId=self.scratch)
        path.unlink()
        self.last_q=None
        self.fixed_yaw=None
        self.ll=[call("getJointInfo",self.body,j)[8] for j in MOVABLE]
        self.ul=[call("getJointInfo",self.body,j)[9] for j in MOVABLE]
        # Each native finger slide gets the same opening/closing
        # position target; the native gear constrains only finger synchronization.
        for finger in FINGERS:
            call("changeDynamics",self.body,finger,lateralFriction=1.0,spinningFriction=.015,frictionAnchor=0,
                 restitution=0.,contactStiffness=8000,contactDamping=80)
    def native_ceiling(self,value):
        if value!=self.native_speed:
            self.call("changeDynamics",self.body,-1,maxJointVelocity=value)
            self.native_speed=value
    def close(self):
        p.disconnect(self.scratch)
    def solve(self, xyz, yaw=None):
        a=math.atan2(xyz[1],xyz[0]) if yaw is None else yaw
        if self.fixed_yaw is not None:a=self.fixed_yaw
        orient=p.getQuaternionFromEuler((math.pi,0,a))
        rng=random.Random(19)
        starts=([self.last_q+[OPEN,OPEN]] if self.last_q is not None else [])+[list(HOME)+[OPEN,OPEN]]
        starts += [[rng.uniform(lo,hi) for lo,hi in zip(self.ll[:-2],self.ul[:-2])]+[OPEN,OPEN] for _ in range(10)]
        for q0 in starts:
            for j,v in zip(MOVABLE,q0):p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
            for _ in range(3):
                q=list(p.calculateInverseKinematics(self.ik,TCP,xyz,orient,lowerLimits=self.ll,
                    upperLimits=self.ul,jointRanges=[u-l for u,l in zip(self.ul,self.ll)],
                    restPoses=q0,maxNumIterations=180,residualThreshold=.00001,physicsClientId=self.scratch))
                q[-2:]=[OPEN,OPEN]
                for j,v in zip(MOVABLE,q):p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
                q0=q
            bounded=list(q)
            # Null-space bias can stop centimeters early; refine from the
            # candidate using native damped least squares, then check limits.
            for _ in range(2):
                q=list(p.calculateInverseKinematics(self.ik,TCP,xyz,orient,
                    jointDamping=[.015]*len(MOVABLE),solver=p.IK_DLS,
                    maxNumIterations=400,residualThreshold=.000001,physicsClientId=self.scratch))
                q[-2:]=[OPEN,OPEN]
                for i in range(len(ARM)):
                    options=[q[i]+k*2*math.pi for k in (-2,-1,0,1,2) if self.ll[i]<=q[i]+k*2*math.pi<=self.ul[i]]
                    if options:q[i]=min(options,key=lambda v:abs(v-bounded[i]))
                for j,v in zip(MOVABLE,q):p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
            if not all(l-.001<=v<=u+.001 for l,v,u in zip(self.ll,q,self.ul)):
                q=bounded
                for j,v in zip(MOVABLE,q):p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
            # A solver may exceed a hard limit by a few milliradians;
            # clamp the actual motor target, recompute true FK, never accept
            # a target based on the illegal pre-clamp position.
            q=[max(l,min(u,x)) for x,l,u in zip(q,self.ll,self.ul)]
            for j,x in zip(MOVABLE,q):p.resetJointState(self.ik,j,x,physicsClientId=self.scratch)
            pos,ori=p.getLinkState(self.ik,TCP,physicsClientId=self.scratch)[4:6]
            err=math.dist(pos,xyz);ang=2*math.acos(min(1.,abs(sum(v*w for v,w in zip(ori,orient)))))
            if err<=.008 and ang<=.12 and all(l-.001<=v<=u+.001 for l,v,u in zip(self.ll,q,self.ul)):
                self.last_q=q[:len(ARM)];return list(self.last_q)
        raise ValueError(f"unreachable Cartesian target: {xyz}, last pos error {err:.3f}, ori {ang:.3f}; bounds {[(i,v,l,u) for i,(v,l,u) in enumerate(zip(q,self.ll,self.ul)) if not l-.001<=v<=u+.001]}")
    def reset(self,xyz):
        q=self.solve(xyz)
        for j,v in zip(MOVABLE,[*q,OPEN,OPEN]): self.call("resetJointState",self.body,j,v)
        self.set(q); self.jaws(OPEN)
    def set(self,q):
        for j,desired in enumerate(q):
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,
                targetPosition=desired,force=TORQUE[j],
                maxVelocity=SPEED,positionGain=.25,velocityGain=1.)
    def jaws(self,q):
        for j in FINGERS:
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,targetPosition=q,
                 force=FINGER_FORCE,maxVelocity=MAX_FINGER_SPEED,positionGain=.4,velocityGain=1.)
    def position(self):
        return self.call("getLinkState",self.body,TCP,computeForwardKinematics=1)[4]
    def joints(self): return self.call("getJointStates",self.body,MOVABLE)
