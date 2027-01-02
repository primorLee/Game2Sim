"""The robot: how hard it pushes, what it pushes with, and where it fits."""

import math
import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda" / "panda.xml").exists()


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class Panda(unittest.TestCase):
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

    def outline(self, kind, size):
        """Points on the surface of a box, a capsule, or a cylinder. Those on a round one lie close enough to miss its edge by less than 0.1 mm."""
        import numpy as np

        if kind == 6:
            return size * [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        self.assertIn(kind, (3, 5))
        around = np.linspace(0, 2 * math.pi, 120, endpoint=False)
        ring = np.stack([np.cos(around), np.sin(around), 0 * around], 1)
        ends = [(ring, size[1])] if kind == 5 else [(ring * (c, c, 0) + (0, 0, s), size[1]) for c, s in ((math.cos(t), math.sin(t)) for t in np.linspace(0, math.pi / 2, 31))]
        return np.concatenate([(points * (size[0], size[0], size[0]) + (0, 0, half)) * (1, 1, way) for points, half in ends for way in (-1, 1)])

    def parts(self, world):
        """Points on the outline of every shape of the robot that can touch, in front of the middle of its base."""
        import numpy as np

        m, d, found = world.m, world.d, []
        for g in range(m.ngeom):
            if m.body_rootid[m.geom_bodyid[g]] == world._robot and m.geom_contype[g]:
                if m.geom_type[g] == 7:
                    first = m.mesh_vertadr[m.geom_dataid[g]]
                    points = m.mesh_vert[first:first + m.mesh_vertnum[m.geom_dataid[g]]]
                else:
                    points = self.outline(m.geom_type[g], m.geom_size[g])
                found.append((m.body(m.geom_bodyid[g]).name, points @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g] - (*world.robot.base()[:2], 0)))
        return found

    def test_it_pushes_one_crate_and_not_two(self):
        from env.arm import TIP

        for crates, far in (([(1, 2)], True), ([(1, 2), (1.76, 2)], False)):  # the handles of the two touch
            world = self.world(crates, (0.7 - TIP - 0.001, 2))
            world.robot.drive(2.2, 2, limit=10, speed=0.3)
            went = world.place(0)[0] - 1
            self.assertEqual((went > 1, went < 0.05), (far, not far), went)
            self.assertEqual(world.touched, {"left_finger", "right_finger"})  # and with nothing else, although the handle of the crate is close

    def test_it_is_made_of_the_published_models(self):
        """Every part of the arm and of the base is as published, but for what env/arm.py says."""
        import mujoco
        import numpy as np

        from env.arm import ARM, BASE

        ours = self.world([], (0, 0)).m
        models = [mujoco.MjModel.from_xml_path(str(path)) for path in (ARM, BASE)]
        parts = [(models[0], i, models[0].body(i).name) for i in range(1, models[0].nbody)]
        parts += [(models[1], i, models[1].body(i).name) for i in range(1, models[1].nbody) if models[1].body(i).name == "base_link"]
        self.assertEqual(len(parts), sum(1 for i in range(1, ours.nbody) if ours.body_rootid[i] == ours.body("base_link").id))
        for theirs, i, name in parts:
            body = ours.body(name)
            moved = name in ("link0",)  # where one model stands on the other
            for field in ("mass", "inertia", "ipos", *(() if moved else ("pos", "quat"))):
                np.testing.assert_allclose(getattr(body, field), getattr(theirs.body(i), field), atol=1e-9, err_msg=f"{name} {field}")
            shapes = [[g for g in range(m.ngeom) if m.geom_bodyid[g] == at and m.geom(g).name not in ("mast", "eye")] for m, at in ((ours, body.id), (theirs, i))]
            self.assertEqual(*map(len, shapes), name)
            for field in ("type", "contype", "conaffinity", "size", "friction", "priority", "solref", "solimp", "pos", "quat"):
                np.testing.assert_allclose(getattr(ours, f"geom_{field}")[shapes[0]], getattr(theirs, f"geom_{field}")[shapes[1]], atol=1e-9, err_msg=f"{name} {field}")
            for k in range(theirs.body_jntnum[i]):
                joint = theirs.joint(theirs.body_jntadr[i] + k)
                for field in ("range", "limited", "axis", "stiffness", "damping", "armature", "frictionloss"):
                    np.testing.assert_array_equal(getattr(ours.joint(joint.name), field), getattr(joint, field), f"{joint.name} {field}")
        for i in range(7):
            motor = models[0].actuator(i)
            for field in ("gainprm", "biasprm", "ctrlrange", "forcerange"):
                np.testing.assert_array_equal(getattr(ours.actuator(motor.name), field), getattr(motor, field), f"{motor.name} {field}")
        self.assertTrue(ours.geom("mast").contype[0] and ours.geom("eye").contype[0])

    def test_its_motors_are_as_weak_as_we_say(self):
        m = self.world([], (0, 0)).m
        most = {m.actuator(i).name: m.actuator_forcerange[i].tolist() for i in range(m.nu)}
        self.assertEqual(most, {name: [-limit, limit] for name, limit in {"joint_x": 60, "joint_y": 60, "joint_th": 20, **{f"actuator{i}": 87 if i < 5 else 12 for i in range(1, 8)}, "actuator8": 100}.items()})
        self.assertEqual(m.opt.timestep, 0.002)

    def test_the_fingers_close_gently_and_hold_a_handle(self):
        import mujoco
        import numpy as np

        world, fastest, depth = self.world([(1, 2)], (0, 2)), [0.0], [0.0]
        robot, after = world.robot, world.robot.after_tick
        fingers = [world.m.joint(name).dofadr[0] for name in ("finger_joint1", "finger_joint2")]

        def watch():
            fastest[0] = max(fastest[0], abs(world.d.qvel[fingers]).max())
            depth[0] = max([depth[0], *(-contact.dist for contact in world.d.contact if robot.grip)])
            after()

        robot.after_tick = watch
        self.assertIsNone(world._grab(0, (-1, 0)))
        robot.wait(0.5)
        pressed = {}
        for i, contact in enumerate(world.d.contact):
            for shape in contact.geom:
                name = world.m.body(world.m.geom_bodyid[shape]).name
                if name.endswith(("_finger", "_pad")):
                    force = np.zeros(6)
                    mujoco.mj_contactForce(world.m, world.d, i, force)
                    pressed[name] = pressed.get(name, 0) + force[0]
        self.assertEqual(len(pressed), 2, pressed)
        for force in pressed.values():
            self.assertTrue(40 < force < 55, pressed)
        self.assertLess(depth[0], 0.004)
        self.assertLess(fastest[0], 0.055)  # m/s, the real ones move at 0.05

    def test_the_grip_stays_firm_while_it_pulls(self):
        import mujoco
        import numpy as np

        world, weakest = self.world([(3, 2)], (2, 2)), {}
        robot, after = world.robot, world.robot.after_tick
        self.assertIsNone(world._grab(0, (-1, 0)))

        def watch():
            pressed, force = {"left_finger": 0.0, "right_finger": 0.0}, np.zeros(6)
            for i, contact in enumerate(world.d.contact):
                for shape in contact.geom:
                    name = world.m.body(world.m.geom_bodyid[shape]).name
                    if name in pressed:
                        mujoco.mj_contactForce(world.m, world.d, i, force)
                        pressed[name] += force[0]
            for name, newton in pressed.items():
                weakest[name] = min(newton, weakest.get(name, newton))
            after()

        robot.after_tick = watch
        x, y = robot.base()[:2]
        robot.drive(x - 1.5, y, limit=12, speed=0.25, near=0.012)
        self.assertLess(world.place(0)[0], 1.6)  # it came along
        self.assertGreater(min(weakest.values()), 20, weakest)  # N, right at the start, while they still close. Fingers that bounce let go for moments

    def test_the_fingertips_lead_when_it_pushes(self):
        from env.arm import TIP
        from env.scene import DOOR_AT, DOOR_HALF

        parts = self.parts(self.world([], (0, 0)))
        tip = max(points[:, 0].max() for name, points in parts if name.endswith("_finger"))
        rest = max(points[:, 0].max() for name, points in parts if not name.endswith("_finger"))
        self.assertAlmostEqual(tip, TIP, delta=0.002)
        self.assertGreater(tip - rest, 0.015)
        self.assertLess(tip, 1 + DOOR_AT - DOOR_HALF[0] - 0.01)  # it passes the open door in the next row of cells without a touch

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

        from env.arm import CARRY, LEAN
        from env.scene import downward

        world, draw, tried = self.world([], (0, 0)), np.random.default_rng(0), 0
        robot, start = world.robot, world.robot.target.copy()
        while tried < 60:
            there = robot.reach(robot.local(draw.uniform(-0.6, 0.8), draw.uniform(0.4, 1.3)), downward(0, draw.uniform(0, 150)), start)
            if there is None:
                continue
            tried += 1
            there = there + 2 * math.pi * draw.integers(-2, 3, len(there)) * robot.endless
            back = robot.reach(robot.local(*CARRY), downward(0, LEAN), there)
            self.assertIsNotNone(back, there)
            self.assertLess(abs(back - there).max(), 2 * math.pi)
        self.assertTrue(robot.move_hand([robot.local(0.6, 1.0)], downward(0, 90), 1.5))
        self.assertTrue(world._lower())
        np.testing.assert_allclose(self.hand(world)[0], (CARRY[0], 0, CARRY[1]), atol=0.01)


if __name__ == "__main__":
    unittest.main()
