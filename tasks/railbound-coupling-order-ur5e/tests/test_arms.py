"""The robots by themselves, over an empty table: what a hand weighs in on, how hard it presses, where its ends are, and what it cannot pass through.

Each robot whose files are in downloads/ is tested, and the others are left out. If there is none, the tests are skipped. About 15 s for each.
"""

import math
import unittest

try:
    import mujoco
    import numpy as np

    from env import arms
except ImportError:
    mujoco = None
BLOCK_KG = 0.1


class Bench:
    """One robot, a table, and a block or a post."""

    def __init__(self, kind, thing, place, half, turn=0.0):
        spec = mujoco.MjSpec()
        spec.option.timestep, spec.option.integrator = 0.002, mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
        spec.worldbody.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[2, 2, 0.1])
        thing(spec.worldbody)
        spec.attach(arms.robot_spec(kind), prefix="robot/", frame=spec.worldbody.add_frame())
        self.kind, self.model = kind, spec.compile()
        self.data = mujoco.MjData(self.model)
        self.drive = arms.Drive(kind, self.model)
        self.place, self.turn, self.half, self.touched = np.array(place, float), turn, half, set()
        self.drive.reset(self.data, place, turn, half)

    def tick(self):
        self.drive.step(self.data, self.place, self.turn, self.half)
        mujoco.mj_step(self.model, self.data, nstep=round(arms.CONTROL_S / 0.002))
        for contact in self.data.contact:
            bodies = [int(self.model.geom_bodyid[g]) for g in (contact.geom1, contact.geom2)]
            mine = [b for b in bodies if b in self.drive.bodies]
            if mine:
                self.touched |= {b for b in mine if b not in self.drive.fingers} or {-1}

    def wait(self, seconds):
        for _ in range(round(seconds * self.kind.pace / arms.CONTROL_S)):
            self.tick()

    def go(self, x, y, z, turn=None, fast=0.6):
        begin, first, goal = self.place.copy(), self.turn, np.array([x, y, z])
        last, far = first if turn is None else turn, np.linalg.norm(goal - begin)
        seconds = max(1.875 * far / fast, math.sqrt(5.78 * far / 2.4), 1.875 * abs(last - first) / 1.8, 0.02) * self.kind.pace
        for i in range(1, (steps := math.ceil(seconds / arms.CONTROL_S)) + 1):
            k = i / steps
            k = k**3 * (10 - 15 * k + 6 * k * k)
            self.place, self.turn = begin + k * (goal - begin), first + k * (last - first)
            self.tick()

    def presses(self):
        """The force of each finger on the block, in N."""
        out, force = {}, np.zeros(6)
        for i in range(self.data.ncon):
            pair = [int(self.model.geom_bodyid[g]) for g in (self.data.contact[i].geom1, self.data.contact[i].geom2)]
            if (finger := [b for b in pair if b in self.drive.fingers]) and len(finger) == 1:
                mujoco.mj_contactForce(self.model, self.data, i, force)
                out[finger[0]] = out.get(finger[0], 0.0) + float(force[0])
        return list(out.values())


def block(half, x=0.45, y=0.0, z=0.0205, floats=False):
    def add(world):
        body = world.add_body(name="block", pos=[x, y, z])
        body.add_freejoint(name="block")
        body.gravcomp = float(floats)
        body.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.02, half, 0.02], mass=BLOCK_KG)
    return add


@unittest.skipUnless(mujoco, "needs MuJoCo")
class TestArms(unittest.TestCase):
    def each(self):
        here = [kind for kind in arms.KINDS.values() if arms.downloaded(kind)]
        if not here:
            self.skipTest("no robot model is downloaded, see env/get_robot.py")
        for kind in here:
            with self.subTest(robot=kind.name):
                yield kind

    def test_grip(self):
        """Each finger presses with half of the 40 N, and the ends of the fingers stay within 1.2 mm of their height while the hand closes, whatever the linkage does."""
        for kind in self.each():
            for half in (0.009, 0.030):
                bench, off = Bench(kind, block(half, z=0.3, floats=True), (0.45, 0, 0.3), 0.04), 0.0
                for i in range(100):
                    bench.half = arms.CLOSED if i > 5 else 0.04
                    bench.tick()
                    off = max(off, abs(bench.drive.fingertips(bench.data)[2] - 0.3))
                forces = bench.presses()
                self.assertEqual(len(forces), 2)
                for force in forces:
                    self.assertTrue(18 < force < 26, forces)
                self.assertLess(off, 0.0012)
                self.assertAlmostEqual(bench.drive.opening(bench.data), half, delta=0.0012)

    def test_carry(self):
        """Takes a block, turns it, and sets it down at four places. It stays in the fingers, and the robot stays below the limits of its maker."""
        for kind in self.each():
            wide = 0.016
            bench = Bench(kind, block(0.009), (0.45, 0, 0.25), wide)
            at = bench.model.joint("block").qposadr[0]
            for x, y, turn in ((0.35, 0.30, 1.2), (0.60, -0.25, -1.2), (0.62, 0.20, 0.5), (0.30, -0.30, -0.6)):
                q = bench.data.qpos[at:at + 7]
                angle = (2 * math.atan2(q[6], q[3]) + math.pi / 2) % math.pi - math.pi / 2
                px, py = float(q[0]), float(q[1])
                bench.go(px, py, 0.12, angle)
                bench.go(px, py, 0.0205, fast=0.15)
                bench.wait(0.2)
                bench.half = arms.CLOSED
                bench.wait(0.3)
                bench.go(px, py, 0.12, fast=0.4)
                bench.go(x, y, 0.12, turn)
                self.assertGreater(bench.data.qpos[at + 2], 0.11)
                bench.go(x, y, 0.0215, fast=0.15)
                bench.wait(0.2)
                bench.half = wide
                bench.wait(0.25)
                bench.go(x, y, 0.12, fast=0.4)
                self.assertLess(math.dist(bench.data.qpos[at:at + 2], (x, y)), 0.003)
            self.assertEqual(bench.touched, {-1})  # nothing but the fingers
            self.assertEqual(bench.drive.hurried, 0)
            self.assertLess(bench.drive.hardest.max(), 1.0)
            self.assertLess(bench.drive.missed, 1e-3)

    def test_motors_have_mass(self):
        """Every joint of the robot of this folder carries the turning mass of its motor. Without it, the arm is so light that the fingers shake, and what they hold creeps away."""
        kind = arms.this_robot()
        if not arms.downloaded(kind):
            self.skipTest("its files are not in downloads/")
        robot = arms.robot_spec(kind).compile()
        self.assertEqual([round(float(robot.dof_armature[robot.joint(name).dofadr[0]]), 6) for name in kind.joints], [0.1] * len(kind.joints))

    def test_shell(self):
        """A post stops the palm, and the camera beside it. Nothing passes through."""
        for kind in self.each():
            for post, goal in (((0.45, 0.115, 0.17), (0.45, 0.16, 0.05)), ((0.56, 0, 0.14), (0.62, 0, 0.05))):
                bench = Bench(kind, lambda world: world.add_geom(name="post", type=mujoco.mjtGeom.mjGEOM_BOX, pos=post, size=[0.02, 0.005, 0.02]), (0.45, 0, 0.05), 0.02)
                bench.go(*goal, fast=0.2)
                self.assertTrue(bench.touched - {-1})
                self.assertGreater(math.dist(bench.drive.fingertips(bench.data), goal), 0.03)


if __name__ == "__main__":
    unittest.main()
