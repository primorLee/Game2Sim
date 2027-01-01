"""Procedural study desk and a five-joint Cartesian gripper in PyBullet DIRECT."""
import math

import pybullet as p
from pybullet_utils.bullet_client import BulletClient

from env.layout import COLUMNS, DESK_Y, NAMES, HEIGHTS, SIZES, TRAY_Y, layout
from env.rules import HZ

HIGH = .35
LOW = .144
OPEN = .102
PINCH = .018
COLORS = ((.95, .65, .24, 1), (.24, .51, .75, 1), (.22, .69, .57, 1),
          (.87, .37, .31, 1), (.57, .44, .72, 1))
INK = (.12, .21, .27, 1)
CREAM = (1, .93, .76, 1)


class Desk:
    def __init__(self, seed):
        self.b = BulletClient(connection_mode=p.DIRECT)
        try:
            self._reset(seed)
        except BaseException:
            self.close()
            raise

    def close(self):
        if getattr(self, "camera", None) is not None:
            self.camera.close()
        self.b.disconnect()

    def _reset(self, seed):
        b = self.b
        b.setTimeStep(1 / HZ)
        b.setGravity(0, 0, -9.81)
        b.setPhysicsEngineParameter(numSolverIterations=70, deterministicOverlappingPairs=1)
        self.scene = layout(seed)
        self.desk = self.box((1.35, .94, .032), (0, 0, -.032), (.82, .70, .56, 1))
        self.box((3, 2, .02), (0, 0, -.135), (.12, .18, .23, 1), solid=False)
        self.box((.962, .205, .0004), (0, DESK_Y, .0005), (.18, .34, .37, 1), solid=False)
        for x, (width, depth) in zip(COLUMNS, self.scene["pads"]):
            self.box((width/2, depth/2, .0005), (x, DESK_Y, .0015), CREAM, solid=False)
            self.box((width/2-.005, depth/2-.005, .0005), (x, DESK_Y, .0026),
                     (.27, .44, .44, 1), solid=False)
        for side in (-1, 1):
            self.box((.97, .012, .060), (0, TRAY_Y+side*.186, .060), (.61, .42, .26, 1))
            self.box((.012, .188, .060), (side*.964, TRAY_Y, .060), (.61, .42, .26, 1))
        self.lid = self._cover()
        self.items = {}
        for name, color in zip(NAMES, COLORS):
            width, depth = SIZES[name]
            h = HEIGHTS[name]/2
            x, y = self.scene["starts"][name]
            shape = b.createCollisionShape(p.GEOM_BOX, halfExtents=(width/2, depth/2, h))
            visual = b.createVisualShapeArray(
                shapeTypes=[p.GEOM_BOX]*3,
                halfExtents=[(width/2, depth/2, h), (.004, depth/2, .001), (width*.25, depth*.09, .001)],
                visualFramePositions=[(0,0,0), (-width*.35, 0, h), (width*.07, depth*.16, h)],
                rgbaColors=[color, INK, CREAM])
            body = b.createMultiBody(.135, shape, visual, (x, y, h+.001))
            b.changeDynamics(body, -1, lateralFriction=.95, restitution=0)
            self.items[name] = body
        self.robot = self._gantry()
        self.target = [0, 0, HIGH, OPEN, OPEN]
        for j, value in enumerate(self.target):
            b.resetJointState(self.robot, j, value)
        self._command()
        for _ in range(HZ // 2):
            b.stepSimulation()

    def box(self, half, position, color, solid=True):
        b = self.b
        visual = b.createVisualShape(p.GEOM_BOX, halfExtents=half, rgbaColor=color)
        shape = b.createCollisionShape(p.GEOM_BOX, halfExtents=half) if solid else -1
        return b.createMultiBody(0, shape, visual, position)

    def _cover(self):
        """A captive cover slides along two cardboard runners under fingertip pressure."""
        b = self.b
        # The narrow handle is on the far half of the sliding sheet.
        half = [(.978, .198, .006), (.145, .013, .033)]
        offsets = [(0, 0, 0), (0, .06, .039)]
        shape = b.createCollisionShapeArray(shapeTypes=[p.GEOM_BOX]*2,
                                            halfExtents=half, collisionFramePositions=offsets)
        paint = b.createVisualShapeArray(shapeTypes=[p.GEOM_BOX]*2, halfExtents=half,
                                          visualFramePositions=offsets,
                                          rgbaColors=[(.68,.45,.25,1), (.32,.37,.29,1)])
        lid = b.createMultiBody(
            baseMass=0, basePosition=(0, TRAY_Y, .128),
            linkMasses=[.38], linkCollisionShapeIndices=[shape],
            linkVisualShapeIndices=[paint], linkPositions=[(0,0,0)],
            linkOrientations=[(0,0,0,1)], linkInertialFramePositions=[(0,0,0)],
            linkInertialFrameOrientations=[(0,0,0,1)], linkParentIndices=[0],
            linkJointTypes=[p.JOINT_PRISMATIC], linkJointAxis=[(0,-1,0)])
        # A passive brake resists motion. Neither opening nor closing is motor driven.
        b.setJointMotorControl2(lid, 0, p.VELOCITY_CONTROL, targetVelocity=0, force=2.4)
        for y in (-.060, -.889):
            self.box((.96,.011,.009),(0,y,.128),(.44,.31,.14,1))
        return lid

    def cover_position(self):
        return self.b.getJointState(self.lid,0)[0]

    def _gantry(self):
        b = self.b
        pad = (.012, .031, .046)
        palm = (.136, .022, .014)
        body = b.createCollisionShape(p.GEOM_BOX, halfExtents=palm)
        rubber = b.createCollisionShape(p.GEOM_BOX, halfExtents=pad)
        palm_visual = b.createVisualShape(p.GEOM_BOX, halfExtents=palm, rgbaColor=INK)
        finger = b.createVisualShape(p.GEOM_BOX, halfExtents=pad, rgbaColor=(.94, .60, .18, 1))
        robot = b.createMultiBody(
            baseMass=0, linkMasses=[1.4, 1, .5, .1, .1],
            linkCollisionShapeIndices=[-1, -1, body, rubber, rubber],
            linkVisualShapeIndices=[-1, -1, palm_visual, finger, finger],
            linkPositions=[(0,0,0)]*3 + [(-.02,0,-.085), (.02,0,-.085)],
            linkOrientations=[(0,0,0,1)]*5, linkInertialFramePositions=[(0,0,0)]*5,
            linkInertialFrameOrientations=[(0,0,0,1)]*5,
            linkParentIndices=[0,1,2,3,3], linkJointTypes=[p.JOINT_PRISMATIC]*5,
            linkJointAxis=[(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(1,0,0)])
        for j in (3, 4):
            b.changeDynamics(robot, j, lateralFriction=1.65)
        # Mirror the jaw slides through a mechanical transmission. Only robot
        # links participate, so a payload can still slide or fall under gravity.
        gear = b.createConstraint(robot, 3, robot, 4, p.JOINT_GEAR,
                                  (1, 0, 0), (0, 0, 0), (0, 0, 0))
        b.changeConstraint(gear, gearRatio=-1, erp=.8, maxForce=70)
        return robot

    def _command(self):
        for j, target in enumerate(self.target):
            self.b.setJointMotorControl2(self.robot, j, p.POSITION_CONTROL, target,
                                        force=(70, 58, 50, 18, 18)[j],
                                        maxVelocity=(.85, .85, .42, .25, .25)[j],
                                        positionGain=.21)

    def action(self, tool, x=None, y=None):
        if tool == "travel":
            if not (-.94 <= x <= .94 and -.65 <= y <= .46):
                raise ValueError("Travel target falls outside the desk")
            duration = max(abs(x-self.target[0]), abs(y-self.target[1]))/.85 + .25
            self.target[:2] = [x, y]
        elif tool == "engage":
            self.target[2] = .283
            duration = .49
        elif tool in ("lift", "lower"):
            self.target[2] = HIGH if tool == "lift" else LOW
            duration = .72
        elif tool in ("pinch", "release"):
            self.target[3:] = [PINCH if tool == "pinch" else OPEN]*2
            duration = .54
        elif tool == "wait":
            duration = .35
        else:
            raise ValueError(tool)
        self._command()
        return math.ceil(duration * HZ)
