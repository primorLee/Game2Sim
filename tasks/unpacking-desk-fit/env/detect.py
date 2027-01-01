"""A free-running moving-box lid and five bodies on an oak desktop."""

from math import hypot

from env.arm import FINGERS, Arm, p
from env.layout import (
    COLUMNS,
    COVER_Z,
    DESK_X,
    HEIGHTS,
    MAT,
    NAMES,
    RIDGE,
    SIZES,
    TRAY_X,
)


def contained(bounds, center, size):
    low, high = bounds
    return all(center[k] - size[k] / 2 <= low[k] and high[k] <= center[k] + size[k] / 2 for k in (0, 1))


class Station(Arm):
    def build(self):
        for side in (-1, 1):
            self.block((TRAY_X + side * 0.085, 0, 0.033), (0.01, 0.804, 0.066))
            self.block((TRAY_X, side * 0.397, 0.033), (0.16, 0.01, 0.066))
            self.block((0.637, side * 0.410, 0.072), (0.365, 0.009, 0.022))
        for x in (0.452, 0.829):
            self.block((x, 0, 0.077), (0.007, 0.80, 0.011))
        self.lid = self.cover()
        for i, name in enumerate(NAMES):
            h = HEIGHTS[name]
            self.payload(
                name,
                (*self.scene["starts"][name], h / 2 + 0.0007),
                (*SIZES[name], h),
                (0.61, 0.39, 0.27, 1),
                (0.055, 0.100, 0.068, 0.076, 0.084)[i],
            )

    def cover(self):
        b = self.b
        half = [(0.091, 0.404, 0.005), (0.008, 0.055, 0.020)]
        frames = [(0, 0, 0), (RIDGE, 0, 0.025)]
        shape = b.createCollisionShapeArray(
            shapeTypes=[p.GEOM_BOX] * 2, halfExtents=half, collisionFramePositions=frames
        )
        vis = b.createVisualShapeArray(
            shapeTypes=[p.GEOM_BOX] * 2,
            halfExtents=half,
            visualFramePositions=frames,
            rgbaColors=[(0.66, 0.43, 0.23, 1), (0.28, 0.19, 0.11, 1)],
        )
        lid = b.createMultiBody(
            baseMass=0,
            basePosition=(TRAY_X, 0, COVER_Z),
            linkMasses=[0.235],
            linkCollisionShapeIndices=[shape],
            linkVisualShapeIndices=[vis],
            linkPositions=[(0, 0, 0)],
            linkOrientations=[(0, 0, 0, 1)],
            linkInertialFramePositions=[(0, 0, 0)],
            linkInertialFrameOrientations=[(0, 0, 0, 1)],
            linkParentIndices=[0],
            linkJointTypes=[p.JOINT_PRISMATIC],
            linkJointAxis=[(1, 0, 0)],
        )
        # A brake can only resist motion. The fingers supply all forward effort.
        b.setJointMotorControl2(lid, 0, p.VELOCITY_CONTROL, targetVelocity=0, force=2.2)
        return lid

    def cover_position(self):
        return self.b.getJointState(self.lid, 0)[0]

    def cover_force(self):
        return sum(c[9] for c in self.b.getContactPoints(self.robot, self.lid) if c[3] in FINGERS)

    def read(self, body):
        b = self.b
        bounds = b.getAABB(body)
        inside = contained(bounds, (DESK_X, 0), MAT)
        if not inside:
            return False, None, False
        slot = next(
            (
                i
                for i, (y, size) in enumerate(zip(COLUMNS, self.scene["pads"]))
                if contained(bounds, (DESK_X, y), size)
            ),
            None,
        )
        v, w = b.getBaseVelocity(body)
        settled = (
            hypot(*v) < 0.025
            and hypot(*w) < 0.16
            and not b.getContactPoints(body, self.robot)
            and any(c[9] > 0.01 for c in b.getContactPoints(body, self.table))
        )
        return True, slot, settled

    def evaluate(self, g):
        g.cover(self.cover_position(), self.cover_force())
        if not g.opened:
            return
        for name, body in self.parts.items():
            if (
                name not in g.lifted
                and self.b.getBasePositionAndOrientation(body)[0][2] > 0.10
                and set(FINGERS) <= self.grip_contacts(body)
            ):
                g.lift(name)
        g.evaluate({name: self.read(body) for name, body in self.parts.items()})
