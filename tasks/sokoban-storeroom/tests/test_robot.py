"""The robot: how hard it pushes, what it pushes with, and where it fits."""

import math
import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "stanford_tidybot" / "tidybot.xml").exists()


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class TidyBot(unittest.TestCase):
    def world(self, crates, robot):
        """A hall with crates at the given places. The others stand far away."""
        import mujoco

        from env.rules import RULES
        from env.world import World

        world = World(0, list(RULES), record=False)
        for i, body in enumerate(world.ids):
            at = world.m.jnt_qposadr[world.m.body_jntadr[body]]
            world.d.qpos[at:at + 2] = crates[i] if i < len(crates) else (-4 - i, -8)
        world.d.qpos[world.robot.q0:world.robot.q0 + 2] = world.robot.goal[:2] = robot
        mujoco.mj_forward(world.m, world.d)
        return world

    def parts(self, world):
        """The corners of every shape of the robot that can touch, in front of the middle of its base."""
        import numpy as np

        m, d, found = world.m, world.d, []
        for g in range(m.ngeom):
            if m.body_rootid[m.geom_bodyid[g]] == world._robot and m.geom_contype[g]:
                if m.geom_type[g] == 7:
                    first = m.mesh_vertadr[m.geom_dataid[g]]
                    points = m.mesh_vert[first:first + m.mesh_vertnum[m.geom_dataid[g]]]
                else:
                    points = m.geom_size[g] * [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
                    if m.geom(g).name == "mast":  # radius and half length
                        points = np.array([(a * m.geom_size[g][0], b * m.geom_size[g][0], c * m.geom_size[g][1]) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
                found.append((m.body(m.geom_bodyid[g]).name, points @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g] - (*world.robot.base()[:2], 0)))
        return found

    def test_it_pushes_one_crate_and_not_two(self):
        from env.world import TIP

        for crates, far in (([(1, 2)], True), ([(1, 2), (1.76, 2)], False)):  # the handles of the two touch
            world = self.world(crates, (0.7 - TIP - 0.001, 2))
            world.robot.drive(2.2, 2, limit=10, speed=0.3)
            went = world.place(0)[0] - 1
            self.assertEqual((went > 1, went < 0.05), (far, not far), went)

    def test_it_is_the_published_robot_but_for_its_motors_and_the_mast(self):
        import mujoco
        import numpy as np

        from env.scene import ROBOT

        ours, theirs = self.world([], (0, 0)).m, mujoco.MjModel.from_xml_path(str(ROBOT))
        for i in range(1, theirs.nbody):
            body = ours.body(theirs.body(i).name)
            for field in ("mass", "inertia", "pos", "quat", "ipos"):
                np.testing.assert_allclose(getattr(body, field), getattr(theirs.body(i), field), atol=1e-9, err_msg=f"{body.name} {field}")
            shapes = [[g for g in range(m.ngeom) if m.geom_bodyid[g] == at and m.geom(g).name not in ("mast", "eye")] for m, at in ((ours, body.id), (theirs, i))]
            self.assertEqual(*map(len, shapes))
            for field in ("type", "contype", "conaffinity", "size", "friction", "priority", "solref", "solimp", "pos", "quat"):
                np.testing.assert_allclose(getattr(ours, f"geom_{field}")[shapes[0]], getattr(theirs, f"geom_{field}")[shapes[1]], atol=1e-9, err_msg=f"{body.name} {field}")
        for i in range(theirs.njnt):
            joint = ours.joint(theirs.joint(i).name)
            for field in ("range", "limited", "axis", "stiffness", "damping", "armature", "frictionloss"):
                np.testing.assert_array_equal(getattr(joint, field), getattr(theirs.joint(i), field), f"{joint.name} {field}")
        pairs = [{tuple(m.body(k).name for k in (code >> 16, code & 0xFFFF)) for code in m.exclude_signature.tolist()} for m in (ours, theirs)]
        self.assertEqual(*pairs)
        self.assertEqual((ours.neq, ours.ntendon), (theirs.neq, theirs.ntendon))
        for name in [theirs.actuator(i).name for i in range(3, theirs.nu)]:
            for field in ("gainprm", "biasprm", "ctrlrange"):
                np.testing.assert_array_equal(getattr(ours.actuator(name), field), getattr(theirs.actuator(name), field), f"{name} {field}")
        self.assertTrue(ours.geom("mast").contype[0] and ours.geom("eye").contype[0])

    def test_its_motors_are_as_weak_as_we_say(self):
        m = self.world([], (0, 0)).m
        most = {m.actuator(i).name: m.actuator_forcerange[i].tolist() for i in range(m.nu)}
        joints = {f"joint_{i}": 54 if i < 5 else 34 for i in range(1, 8)}
        self.assertEqual(most, {name: [-limit, limit] for name, limit in {"joint_x": 60, "joint_y": 60, "joint_th": 20, "fingers_actuator": 5, **joints}.items()})
        self.assertEqual(m.opt.timestep, 0.002)

    def test_the_fingertips_lead_when_it_pushes(self):
        from env.world import TIP

        parts = self.parts(self.world([], (0, 0)))
        tip = max(points[:, 0].max() for name, points in parts if name.endswith("_pad"))
        rest = max(points[:, 0].max() for name, points in parts if not name.endswith(("_pad", "_follower")))
        self.assertAlmostEqual(tip, TIP, delta=0.002)
        self.assertGreater(tip - rest, 0.015)

    def test_it_passes_under_the_rail_of_the_door(self):
        from env.scene import BAR_Z, downward

        world = self.world([], (0, 0))
        rail = world.m.geom("rail")
        self.assertTrue(rail.contype[0])
        for lift in (False, True):
            if lift:  # as it holds the handle of a crate in the doorway
                self.assertTrue(world.robot.move_hand([world.robot.local(0.5, BAR_Z)], downward(0, 60), 1.0))
            self.assertLess(max(points[:, 2].max() for _, points in self.parts(world)), rail.pos[2] - rail.size[2])

    def test_it_fits_through_the_frame(self):
        from env.scene import FRAME

        for name, points in self.parts(self.world([], (0, 0))):
            self.assertLess(abs(points[:, 1]).max(), FRAME / 2 - 0.02, name)

    def hand(self, world):
        site = world.d.site("pinch_site")
        return site.xpos.copy(), site.xmat.reshape(3, 3).copy()

    def test_the_hand_goes_where_it_is_sent(self):
        import numpy as np

        from env.scene import downward

        for yaw in (0.0, math.pi / 2, math.pi):
            world = self.world([], (2, 2))
            self.assertTrue(world.robot.drive(2, 2, yaw))
            c, s = math.cos(yaw), math.sin(yaw)
            self.assertTrue(world.robot.move_hand([world.robot.local(0.5, 0.7)], downward(yaw, 30), 1.5))
            at, turned = self.hand(world)
            np.testing.assert_allclose(at, (2 + 0.5 * c, 2 + 0.5 * s, 0.7), atol=0.004)
            np.testing.assert_allclose(turned[:, 2], (0.5 * c, 0.5 * s, -math.cos(math.radians(30))), atol=0.03)  # where the fingers point
            np.testing.assert_allclose(turned[:, 0], (-s, c, 0), atol=0.03)  # where they open

    def test_it_does_not_move_when_a_point_is_out_of_reach(self):
        from env.scene import downward

        world = self.world([], (0, 0))
        self.assertFalse(world.robot.move_hand([world.robot.local(3.0, 0.7)], downward(0, 30), 1.0))
        self.assertEqual(world.d.time, 0)

    def test_it_gets_back_from_every_pose_that_it_can_reach(self):
        import numpy as np

        from env.robot import CARRY, LEAN
        from env.scene import downward

        world, draw, tried = self.world([], (0, 0)), np.random.default_rng(0), 0
        robot, start = world.robot, world.robot.target.copy()
        while tried < 60:
            there = robot.reach(robot.local(draw.uniform(-0.6, 0.8), draw.uniform(0.4, 1.3)), downward(0, draw.uniform(0, 150)), start)
            if there is None:
                continue
            tried += 1
            there = there + 2 * math.pi * draw.integers(-2, 3, 7) * robot.endless
            back = robot.reach(robot.local(*CARRY), downward(0, LEAN), there)
            self.assertIsNotNone(back, there)
            self.assertLess(abs(back - there).max(), 2 * math.pi)
        self.assertTrue(robot.move_hand([robot.local(-0.417, 1.246)], downward(0, 147.7), 1.5))
        self.assertTrue(world._lower())
        np.testing.assert_allclose(self.hand(world)[0], (CARRY[0], 0, CARRY[1]), atol=0.01)


if __name__ == "__main__":
    unittest.main()
