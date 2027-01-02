"""Franka Panda: pinned PyBullet model, 7 revolute joints and native fingers."""
import math
import pybullet as p
import pybullet_data

FINGERS=(9,10)
TCP=11
HOME=(0,-.55,0,-2.25,0,1.75,.785)
MOVABLE=tuple(range(7))+FINGERS
ARM=tuple(range(7))
OPEN=.039
CLOSED=.001
MAX_NATIVE=2.10
CONTACT_NATIVE=.049
MAX_FINGER_SPEED=.047
FINGER_FORCE=16.
SELF_LINKS_6_8=(6,8)  # Authored fixed wrist shells, same rigid assembly.
class Panda:
    def __init__(self, call):
        path=pybullet_data.getDataPath()+"/franka_panda/panda.urdf"
        self.call=call
        self.body=call("loadURDF",path,useFixedBase=True,
                       flags=p.URDF_USE_INERTIA_FROM_FILE|p.URDF_USE_SELF_COLLISION|p.URDF_USE_SELF_COLLISION_EXCLUDE_PARENT)
        # The URDF attaches link 8 rigidly through link 7 to link 6. Their
        # native collision meshes intentionally intersect; leave every
        # other non-parent link pair enabled.
        call("setCollisionFilterPair",self.body,self.body,*SELF_LINKS_6_8,0)
        # Native articulated ceiling applies after solver impulses, including
        # coupled arm dynamics. Retain a separate lower parallel hand limit.
        call("changeDynamics",self.body,-1,maxJointVelocity=MAX_NATIVE)
        self.native_speed=MAX_NATIVE
        # Physically synchronize the opposed hand slides, never weld a part.
        sync=call("createConstraint",self.body,FINGERS[0],self.body,FINGERS[1],
                  p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        call("changeConstraint",sync,gearRatio=-1,erp=.1,maxForce=20)
        self.scratch=p.connect(p.DIRECT)
        self.ik=p.loadURDF(path,useFixedBase=True,
             flags=p.URDF_IGNORE_VISUAL_SHAPES|p.URDF_IGNORE_COLLISION_SHAPES,
             physicsClientId=self.scratch)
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
        q0=[a,-.4,0,-2.4,0,2.1,.785]+[OPEN,OPEN]
        for j,v in zip(MOVABLE,q0): p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
        orient=p.getQuaternionFromEuler((math.pi,0,a))
        for _ in range(3):
            q=p.calculateInverseKinematics(self.ik,TCP,xyz,orient,lowerLimits=self.ll,
                upperLimits=self.ul,jointRanges=[u-l for u,l in zip(self.ul,self.ll)],
                restPoses=q0,maxNumIterations=140,residualThreshold=.00001,physicsClientId=self.scratch)
            for j,v in zip(MOVABLE,q): p.resetJointState(self.ik,j,v,physicsClientId=self.scratch)
        pos=p.getLinkState(self.ik,TCP,physicsClientId=self.scratch)[4]
        if math.dist(pos,xyz)>.008: raise ValueError(f"unreachable Cartesian target: {xyz}, error {math.dist(pos,xyz):.3f}")
        return q[:7]
    def reset(self,xyz):
        q=self.solve(xyz)
        for j,v in zip(MOVABLE,[*q,OPEN,OPEN]): self.call("resetJointState",self.body,j,v)
        self.set(q); self.jaws(OPEN)
    def set(self,q):
        for j,desired in enumerate(q):
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,
                targetPosition=desired,force=87. if j<4 else 12.,
                maxVelocity=1.9,positionGain=.25,velocityGain=1.)
    def jaws(self,q):
        for j in FINGERS:
            self.call("setJointMotorControl2",self.body,j,p.POSITION_CONTROL,targetPosition=q,
                 force=FINGER_FORCE,maxVelocity=MAX_FINGER_SPEED,positionGain=.4,velocityGain=1.)
    def position(self):
        return self.call("getLinkState",self.body,TCP,computeForwardKinematics=1)[4]
    def joints(self): return self.call("getJointStates",self.body,MOVABLE)
