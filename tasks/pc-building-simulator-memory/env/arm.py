"""A contact-driven Panda workbench with spring-loaded switches. SI units."""
from math import ceil, dist, isfinite, pi
from pathlib import Path

import pybullet as p
import pybullet_data
from pybullet_utils.bullet_client import BulletClient

HZ = 240
HOME = (0., -.35, 0., -2.16, 0., 1.81, .785398)
EFFORT = (87., 87., 87., 87., 12., 12., 12., 14., 14.)
JOINTS = (0,1,2,3,4,5,6,9,10)
FINGERS = (9,10)
TOP = .202
OPEN = .039
BUTTON_TOP = .045
PAD = (.21, .44, .52, 1)


class Arm:
    def __init__(self, scene):
        self.b = BulletClient(connection_mode=p.DIRECT)
        self.scene = scene
        self.camera = None
        self.parts = {}
        self.keys = {}
        self.buttons = {}
        try:
            self.setup()
        except BaseException:
            self.close()
            raise

    def setup(self):
        b = self.b
        b.setTimeStep(1/HZ)
        b.setGravity(0,0,-9.81)
        b.setPhysicsEngineParameter(numSolverIterations=95, deterministicOverlappingPairs=1)
        self.table = self.block((.34,0,-.032), (1.40,1.42,.064), (.36,.32,.28,1))
        model = Path(pybullet_data.getDataPath())/"franka_panda"/"panda.urdf"
        self.robot = b.loadURDF(str(model), useFixedBase=True,
                    flags=p.URDF_USE_INERTIA_FROM_FILE | p.URDF_USE_SELF_COLLISION)
        # Links 6 and 8 share a fixed flange. Their mesh overlap is intentional.
        b.setCollisionFilterPair(self.robot,self.robot,6,8,0)
        # The two pads are coupled and are allowed to close against each other.
        b.setCollisionFilterPair(self.robot,self.robot,9,10,0)
        gear=b.createConstraint(self.robot,9,self.robot,10,p.JOINT_GEAR,(1,0,0),(0,0,0),(0,0,0))
        b.changeConstraint(gear,gearRatio=-1,erp=.7,maxForce=20)
        self.gap = OPEN
        self.goal = HOME
        self.rotation=b.getQuaternionFromEuler((pi,0,0))
        for j,value in zip(JOINTS,(*HOME,OPEN,OPEN)):
            b.resetJointState(self.robot,j,value)
        for j in FINGERS:
            b.changeDynamics(self.robot,j,lateralFriction=1.35,frictionAnchor=1)
        self.command()
        self.build()
        for _ in range(HZ):
            b.stepSimulation()
        self.target = self.tip()

    def close(self):
        if self.camera is not None:
            self.camera.close()
        self.b.disconnect()

    def block(self,center,size,color=PAD,mass=0):
        half=[x*.5 for x in size]
        collision=self.b.createCollisionShape(p.GEOM_BOX,halfExtents=half)
        visual=self.b.createVisualShape(p.GEOM_BOX,halfExtents=half,rgbaColor=color)
        return self.b.createMultiBody(mass,collision,visual,center)

    def payload(self,name,center,size,color,mass):
        body=self.block(center,size,color,mass)
        self.b.changeDynamics(body,-1,lateralFriction=.95,spinningFriction=.002,
                              rollingFriction=.00002,restitution=0)
        self.parts[name]=body

    def slide(self,center,size,axis,color,mass=.075):
        b=self.b
        half=[side/2 for side in size]
        collision=b.createCollisionShape(p.GEOM_BOX,halfExtents=half)
        visual=b.createVisualShape(p.GEOM_BOX,halfExtents=half,rgbaColor=color)
        return b.createMultiBody(
            baseMass=0,basePosition=center,linkMasses=[mass],
            linkCollisionShapeIndices=[collision],linkVisualShapeIndices=[visual],
            linkPositions=[(0,0,0)],linkOrientations=[(0,0,0,1)],
            linkInertialFramePositions=[(0,0,0)],linkInertialFrameOrientations=[(0,0,0,1)],
            linkParentIndices=[0],linkJointTypes=[p.JOINT_PRISMATIC], linkJointAxis=[axis])

    def button(self,name,color):
        x,y=self.scene[name]
        actuator=self.slide((x,y,BUTTON_TOP-.009),(.052,.060,.018),(0,0,-1),color)
        self.buttons[name]=actuator
        self.block((x,y,.008),(.066,.074,.016),(.13,.16,.18,1))
        self.b.setJointMotorControl2(actuator,0,p.POSITION_CONTROL,0,
                                     force=4.,positionGain=.18,velocityGain=.97)
        self.keys[name]=False

    def switches(self, allow_hover=False):
        """Raise one edge per stroke. The diagnostic relaxes the designated switch only."""
        b=self.b
        for name,body in self.buttons.items():
            z=b.getJointState(body,0)[0]
            touch=any(c[3] in FINGERS and c[9] > .25 for c in b.getContactPoints(self.robot,body))
            down=touch and z >= .003
            near=False
            if allow_hover and name==self.output_key:
                x,y,h=self.tip()
                near=(dist((x,y),self.scene[name])<.014 and BUTTON_TOP-.019 < h < BUTTON_TOP+.032)
            if (down or near) and not self.keys[name]:
                self.keys[name]=True
                yield name,down
            if not near and z < .001 and not touch:
                self.keys[name]=False

    def tip(self):
        return self.b.getLinkState(self.robot,11,computeForwardKinematics=True)[4]

    def grip_contacts(self,body):
        return {c[3] for c in self.b.getContactPoints(self.robot,body) if c[9]>.001}

    def seated(self,body,target,half_height,tolerance):
        b=self.b
        xyz,q=b.getBasePositionAndOrientation(body)
        v,w=b.getBaseVelocity(body)
        return (dist(xyz[:2],target)<tolerance and abs(xyz[2]-half_height)<.003
                and abs(q[3])>.998 and dist(v,(0,0,0))<.018 and dist(w,(0,0,0))<.22
                and not self.grip_contacts(body) and any(c[9]>.01 for c in b.getContactPoints(body,self.table)))

    def command(self):
        self.b.setJointMotorControlArray(self.robot,JOINTS,p.POSITION_CONTROL,
                targetPositions=(*self.goal,self.gap,self.gap),forces=EFFORT,
                positionGains=[.20]*7+[.12]*2,velocityGains=[1.0]*9)

    def wait(self,seconds):
        for _ in range(round(seconds*HZ)):
            yield

    def move(self,x,y,z):
        if not all(map(isfinite,(x,y,z))) or not (.21<=x<=.67 and abs(y)<=.36 and .019<=z<=.29):
            raise ValueError("Target outside the service area")
        start=self.target
        target=(x,y,z)
        # Cubic segment with zero end velocities. 60 Hz IK, four physics substeps.
        n=max(16,ceil(60*dist(start,target)/.245))
        for k in range(1,n+1):
            t=k/n
            u=t*t*(3-2*t)
            pos=tuple(a+(b-a)*u for a,b in zip(start,target))
            self.goal=self.b.calculateInverseKinematics(self.robot,11,pos,self.rotation,
                                  maxNumIterations=25,residualThreshold=.00002)[:7]
            self.command()
            self.target=pos
            for _ in range(4):
                yield
        yield from self.wait(.12)

    def fingers(self,gap):
        if not 0. <= gap <= .04:
            raise ValueError("Finger travel must lie in [0, .04] m")
        origin=self.gap
        for i in range(1,73):
            self.gap=origin+(gap-origin)*i/72
            self.command()
            yield
        yield from self.wait(.18)

    def action(self,name,*args):
        if name=="move":
            return self.move(*args)
        if name=="fingers":
            return self.fingers(*args)
        if name=="wait":
            return self.wait(.25)
        raise ValueError(name)


def transfer(source, target, z, gap, drop=.005):
    """The jaws must hold the part against gravity throughout the crossing."""
    yield "move",*source,TOP
    yield "move",*source,z
    yield "fingers",gap
    yield "move",*source,TOP
    yield "move",*target,TOP
    yield "move",*target,z+drop
    yield "fingers",OPEN
    yield "move",*target,TOP


def press(xy,air=False):
    yield "move",*xy,TOP
    yield "fingers",.006
    yield "move",*xy,BUTTON_TOP+(.026 if air else -.002)
    yield "wait",
    yield "move",*xy,TOP
    yield "fingers",OPEN
