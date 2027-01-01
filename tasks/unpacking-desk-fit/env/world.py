"""Procedural study desk and a five-joint Cartesian gripper in PyBullet DIRECT."""

import math

import pybullet as p
from pybullet_utils.bullet_client import BulletClient

from env.layout import COLUMNS, DESK_Y, NAMES, HEIGHTS, SIZES, TRAY_Y, layout
from env.rules import HZ

HIGH = 0.35
LOW = 0.144
OPEN = 0.102
PINCH = 0.018
COLORS = (
    (0.95, 0.65, 0.24, 1),
    (0.24, 0.51, 0.75, 1),
    (0.22, 0.69, 0.57, 1),
    (0.87, 0.37, 0.31, 1),
    (0.57, 0.44, 0.72, 1),
)
INK = (0.12, 0.21, 0.27, 1)
CREAM = (1, 0.93, 0.76, 1)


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
        self.desk = self.box((1.35, 0.94, 0.032), (0, 0, -0.032), (0.82, 0.70, 0.56, 1))
        self.box((3, 2, 0.02), (0, 0, -0.135), (0.12, 0.18, 0.23, 1), solid=False)
        self.box((0.962, 0.205, 0.0004), (0, DESK_Y, 0.0005), (0.18, 0.34, 0.37, 1), solid=False)
        for x, (width, depth) in zip(COLUMNS, self.scene["pads"]):
            self.box((width / 2, depth / 2, 0.0005), (x, DESK_Y, 0.0015), CREAM, solid=False)
            self.box(
                (width / 2 - 0.005, depth / 2 - 0.005, 0.0005),
                (x, DESK_Y, 0.0026),
                (0.27, 0.44, 0.44, 1),
                solid=False,
            )
        for side in (-1, 1):
            self.box((0.97, 0.012, 0.060), (0, TRAY_Y + side * 0.186, 0.060), (0.61, 0.42, 0.26, 1))
            self.box((0.012, 0.188, 0.060), (side * 0.964, TRAY_Y, 0.060), (0.61, 0.42, 0.26, 1))
        self.lid = self._cover()
        self.items = {}
        for name, color in zip(NAMES, COLORS):
            width, depth = SIZES[name]
            h = HEIGHTS[name] / 2
            x, y = self.scene["starts"][name]
            shape = b.createCollisionShape(p.GEOM_BOX, halfExtents=(width / 2, depth / 2, h))
            visual = b.createVisualShapeArray(
                shapeTypes=[p.GEOM_BOX] * 3,
                halfExtents=[
                    (width / 2, depth / 2, h),
                    (0.004, depth / 2, 0.001),
                    (width * 0.25, depth * 0.09, 0.001),
                ],
                visualFramePositions=[(0, 0, 0), (-width * 0.35, 0, h), (width * 0.07, depth * 0.16, h)],
                rgbaColors=[color, INK, CREAM],
            )
            body = b.createMultiBody(0.135, shape, visual, (x, y, h + 0.001))
            b.changeDynamics(body, -1, lateralFriction=0.95, restitution=0)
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
        half = [(0.978, 0.198, 0.006), (0.145, 0.013, 0.033)]
        offsets = [(0, 0, 0), (0, 0.06, 0.039)]
        shape = b.createCollisionShapeArray(
            shapeTypes=[p.GEOM_BOX] * 2, halfExtents=half, collisionFramePositions=offsets
        )
        paint = b.createVisualShapeArray(
            shapeTypes=[p.GEOM_BOX] * 2,
            halfExtents=half,
            visualFramePositions=offsets,
            rgbaColors=[(0.68, 0.45, 0.25, 1), (0.32, 0.37, 0.29, 1)],
        )
        lid = b.createMultiBody(
            baseMass=0,
            basePosition=(0, TRAY_Y, 0.128),
            linkMasses=[0.38],
            linkCollisionShapeIndices=[shape],
            linkVisualShapeIndices=[paint],
            linkPositions=[(0, 0, 0)],
            linkOrientations=[(0, 0, 0, 1)],
            linkInertialFramePositions=[(0, 0, 0)],
            linkInertialFrameOrientations=[(0, 0, 0, 1)],
            linkParentIndices=[0],
            linkJointTypes=[p.JOINT_PRISMATIC],
            linkJointAxis=[(0, -1, 0)],
        )
        # A passive brake resists motion. Neither opening nor closing is motor driven.
        b.setJointMotorControl2(lid, 0, p.VELOCITY_CONTROL, targetVelocity=0, force=2.4)
        for y in (-0.060, -0.889):
            self.box((0.96, 0.011, 0.009), (0, y, 0.128), (0.44, 0.31, 0.14, 1))
        return lid

    def cover_position(self):
        return self.b.getJointState(self.lid, 0)[0]

    def _gantry(self):
        b = self.b
        pad = (0.012, 0.031, 0.046)
        palm = (0.136, 0.022, 0.014)
        body = b.createCollisionShape(p.GEOM_BOX, halfExtents=palm)
        rubber = b.createCollisionShape(p.GEOM_BOX, halfExtents=pad)
        palm_visual = b.createVisualShape(p.GEOM_BOX, halfExtents=palm, rgbaColor=INK)
        finger = b.createVisualShape(p.GEOM_BOX, halfExtents=pad, rgbaColor=(0.94, 0.60, 0.18, 1))
        robot = b.createMultiBody(
            baseMass=0,
            linkMasses=[1.4, 1, 0.5, 0.1, 0.1],
            linkCollisionShapeIndices=[-1, -1, body, rubber, rubber],
            linkVisualShapeIndices=[-1, -1, palm_visual, finger, finger],
            linkPositions=[(0, 0, 0)] * 3 + [(-0.02, 0, -0.085), (0.02, 0, -0.085)],
            linkOrientations=[(0, 0, 0, 1)] * 5,
            linkInertialFramePositions=[(0, 0, 0)] * 5,
            linkInertialFrameOrientations=[(0, 0, 0, 1)] * 5,
            linkParentIndices=[0, 1, 2, 3, 3],
            linkJointTypes=[p.JOINT_PRISMATIC] * 5,
            linkJointAxis=[(1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (1, 0, 0)],
        )
        for j in (3, 4):
            b.changeDynamics(robot, j, lateralFriction=1.65)
        # Mirror the jaw slides through a mechanical transmission. Only robot
        # links participate, so a payload can still slide or fall under gravity.
        gear = b.createConstraint(robot, 3, robot, 4, p.JOINT_GEAR, (1, 0, 0), (0, 0, 0), (0, 0, 0))
        b.changeConstraint(gear, gearRatio=-1, erp=0.8, maxForce=70)
        return robot

    def _command(self):
        for j, target in enumerate(self.target):
            self.b.setJointMotorControl2(
                self.robot,
                j,
                p.POSITION_CONTROL,
                target,
                force=(70, 58, 50, 18, 18)[j],
                maxVelocity=(0.85, 0.85, 0.42, 0.25, 0.25)[j],
                positionGain=0.21,
            )

    def action(self, tool, x=None, y=None):
        if tool == "travel":
            if not (-0.94 <= x <= 0.94 and -0.65 <= y <= 0.46):
                raise ValueError("Travel target falls outside the desk")
            duration = max(abs(x - self.target[0]), abs(y - self.target[1])) / 0.85 + 0.25
            self.target[:2] = [x, y]
        elif tool == "engage":
            self.target[2] = 0.283
            duration = 0.49
        elif tool in ("lift", "lower"):
            self.target[2] = HIGH if tool == "lift" else LOW
            duration = 0.72
        elif tool in ("pinch", "release"):
            self.target[3:] = [PINCH if tool == "pinch" else OPEN] * 2
            duration = 0.54
        elif tool == "wait":
            duration = 0.35
        else:
            raise ValueError(tool)
        self._command()
        return math.ceil(duration * HZ)
