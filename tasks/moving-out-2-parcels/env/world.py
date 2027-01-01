"""Original low-poly warehouse and a contact-driven Cartesian mobile gripper."""

import math
import random

import pybullet as p
from pybullet_utils.bullet_client import BulletClient

from env.rules import BAY, HZ

BASE_OFFSET = 0.47
SPEED = 1.05
TRAVEL_HEIGHT = 0.30
LANES = (-0.60, -0.30, 0.0, 0.30, 0.60)
START = (-1.35, -0.60)
DROP_X = 1.48
DETOUR_Y = 1.45
PALETTE = [
    (0.97, 0.64, 0.32, 1),
    (0.99, 0.74, 0.40, 1),
    (0.90, 0.53, 0.29, 1),
    (0.99, 0.81, 0.53, 1),
    (0.89, 0.66, 0.45, 1),
]


def layout(seed, count=5):
    rng = random.Random(seed)
    return {
        f"box_{i + 1}": (-1.40 + rng.uniform(-0.09, 0.09), lane + rng.uniform(-0.027, 0.027), 0.092)
        for i, lane in enumerate(LANES[:count])
    }


class World:
    def __init__(self, seed, count=5):
        self.b = BulletClient(connection_mode=p.DIRECT)
        try:
            self._setup(seed, count)
        except BaseException:
            self.b.disconnect()
            raise

    def _setup(self, seed, count):
        b = self.b
        b.setGravity(0, 0, -9.81)
        b.setTimeStep(1 / HZ)
        b.setPhysicsEngineParameter(numSolverIterations=65, deterministicOverlappingPairs=1)
        self.floor = self.box((5.6, 4.5, 0.05), (0, 0, -0.05), (0.22, 0.29, 0.34, 1))
        self.obstacle = self.box((0.62, 0.12, 0.22), (0, 0.94, 0.22), (0.73, 0.32, 0.19, 1))
        for x in (BAY[0], BAY[1]):
            self.box((0.016, 0.83, 0.001), (x, 0, 0.002), (0.17, 0.85, 0.65, 1), solid=False)
        for y in (BAY[2], BAY[3]):
            self.box((0.33, 0.016, 0.001), (1.51, y, 0.002), (0.17, 0.85, 0.65, 1), solid=False)
        # Physical bounds of the dock and the stored pallet. Decorative wall fittings
        # lie outside the normal travel envelope.
        self.perimeter = [
            self.box((0.1, 3, 1.1), (2.304, 0, 1.1), (0.31, 0.35, 0.37, 1)),
            self.box((3.8, 0.1, 1.1), (0, 2.228, 1.1), (0.54, 0.61, 0.57, 1)),
            self.box((0.516, 0.237, 0.249), (-1.88, 1.89, 0.249), (0.61, 0.42, 0.27, 1)),
        ]
        self.start = layout(seed, count)
        self.parcels = {
            name: self.box((0.09, 0.09, 0.09), position, PALETTE[i], mass=0.25)
            for i, (name, position) in enumerate(self.start.items())
        }
        for parcel in self.parcels.values():
            b.changeDynamics(parcel, -1, lateralFriction=0.9, restitution=0)
        self.goal = START
        self.robot = self.create_robot()
        self.height = TRAVEL_HEIGHT
        self.opening = 0.11
        self.set_motors()
        for _ in range(HZ // 2):
            b.stepSimulation()

    def shapes(self, half, color):
        return (
            self.b.createCollisionShape(p.GEOM_BOX, halfExtents=half),
            self.b.createVisualShape(p.GEOM_BOX, halfExtents=half, rgbaColor=color),
        )

    def box(self, half, position, color, mass=0, solid=True):
        collision, visual = self.shapes(half, color)
        return self.b.createMultiBody(mass, collision if solid else -1, visual, position)

    def create_robot(self):
        b = self.b
        # A 0.28 m chassis clears adjacent cartons even at maximum opposing jitter.
        base = b.createCollisionShape(p.GEOM_BOX, halfExtents=(0.23, 0.14, 0.105))
        palm = b.createCollisionShape(p.GEOM_BOX, halfExtents=(0.14, 0.047, 0.021))
        jaw = self.shapes((0.014, 0.065, 0.062), (0.73, 0.87, 0.91, 1))
        base_visual = b.createVisualShapeArray(
            shapeTypes=[p.GEOM_BOX] * 6,
            halfExtents=[(0.23, 0.12, 0.105), (0.045, 0.06, 0.22)] + [(0.058, 0.025, 0.065)] * 4,
            visualFramePositions=[(0, 0, 0), (0.12, 0, 0.24)]
            + [(x, y, -0.073) for x in (-0.14, 0.14) for y in (-0.115, 0.115)],
            rgbaColors=[(0.12, 0.44, 0.68, 1), (0.16, 0.36, 0.48, 1)] + [(0.06, 0.10, 0.14, 1)] * 4,
        )
        palm_visual = b.createVisualShapeArray(
            shapeTypes=[p.GEOM_BOX] * 2,
            halfExtents=[(0.14, 0.047, 0.021), (0.16, 0.037, 0.016)],
            visualFramePositions=[(0, 0, 0), (-0.21, 0, 0)],
            rgbaColors=[(0.15, 0.54, 0.74, 1), (0.17, 0.54, 0.71, 1)],
        )
        position = (START[0] - BASE_OFFSET, START[1], 0.14)
        robot = b.createMultiBody(
            baseMass=7,
            baseCollisionShapeIndex=base,
            baseVisualShapeIndex=base_visual,
            basePosition=position,
            linkMasses=[0.6, 0.12, 0.12],
            linkCollisionShapeIndices=[palm, jaw[0], jaw[0]],
            linkVisualShapeIndices=[palm_visual, jaw[1], jaw[1]],
            linkPositions=[(BASE_OFFSET, 0, 0), (-0.035, 0, -0.075), (0.035, 0, -0.075)],
            linkOrientations=[(0, 0, 0, 1)] * 3,
            linkInertialFramePositions=[(0, 0, 0)] * 3,
            linkInertialFrameOrientations=[(0, 0, 0, 1)] * 3,
            linkParentIndices=[0, 1, 1],
            linkJointTypes=[p.JOINT_PRISMATIC] * 3,
            linkJointAxis=[(0, 0, 1), (-1, 0, 0), (1, 0, 0)],
        )
        self.anchor = b.createConstraint(
            robot, -1, -1, -1, p.JOINT_FIXED, (0, 0, 0), (0, 0, 0), position
        )
        b.changeConstraint(self.anchor, position, (0, 0, 0, 1), maxForce=1250)
        for i, initial in enumerate((TRAVEL_HEIGHT, 0.11, 0.11)):
            b.resetJointState(robot, i, initial)
        for jaw_index in (1, 2):
            b.changeDynamics(robot, jaw_index, lateralFriction=1.8, restitution=0)
        return robot

    def set_motors(self):
        b = self.b
        b.setJointMotorControl2(
            self.robot, 0, p.POSITION_CONTROL, self.height, force=170, maxVelocity=0.32, positionGain=0.2
        )
        for i in (1, 2):
            b.setJointMotorControl2(
                self.robot,
                i,
                p.POSITION_CONTROL,
                self.opening,
                force=24,
                maxVelocity=0.22,
                positionGain=0.18,
            )

    def move_target(self, x, y):
        self.goal = (x, y)
        self.b.changeConstraint(self.anchor, (x - BASE_OFFSET, y, 0.14), (0, 0, 0, 1), maxForce=1250)

    def drive(self, x, y):
        origin = self.goal
        ticks = max(1, math.ceil(math.dist(origin, (x, y)) * HZ / SPEED))
        for tick in range(1, ticks + 1):
            fraction = tick / ticks
            self.move_target(
                origin[0] + (x - origin[0]) * fraction, origin[1] + (y - origin[1]) * fraction
            )
            yield

    def wait(self, seconds):
        for _ in range(round(seconds * HZ)):
            yield

    def grip(self):
        self.height = 0.043
        self.set_motors()
        yield from self.wait(0.79)
        self.opening = 0.031
        self.set_motors()
        yield from self.wait(0.52)
        self.height = TRAVEL_HEIGHT
        self.set_motors()
        yield from self.wait(0.96)

    def release(self):
        self.height = 0.044
        self.set_motors()
        yield from self.wait(0.96)
        self.opening = 0.11
        self.set_motors()
        yield from self.wait(0.55)
        self.height = TRAVEL_HEIGHT
        self.set_motors()
        yield from self.wait(0.96)

    def close(self):
        if getattr(self, "camera", None) is not None:
            self.camera.close()
        self.b.disconnect()
