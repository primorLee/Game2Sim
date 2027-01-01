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

    def test_its_motors_are_as_weak_as_we_say(self):
        from env.scene import ARM_NM, FORCE, TURN

        m = self.world([], (0, 0)).m
        most = {m.actuator(i).name: m.actuator_forcerange[i].tolist() for i in range(m.nu)}
        joints = {f"joint_{i}": ARM_NM["large" if i < 5 else "small"] for i in range(1, 8)}
        for name, limit in {"joint_x": FORCE, "joint_y": FORCE, "joint_th": TURN, "fingers_actuator": 5.0, **joints}.items():
            self.assertEqual(most.pop(name), [-limit, limit], name)
        self.assertEqual(most, {})

    def test_the_fingertips_lead_when_it_pushes(self):
        from env.world import TIP

        parts = self.parts(self.world([], (0, 0)))
        tip = max(points[:, 0].max() for name, points in parts if name.endswith("_pad"))
        rest = max(points[:, 0].max() for name, points in parts if not name.endswith(("_pad", "_follower")))
        self.assertAlmostEqual(tip, TIP, delta=0.002)
        self.assertGreater(tip - rest, 0.015)

    def test_it_passes_under_the_rail_of_the_door(self):
        """The rail is only drawn, so nothing would stop a robot that is too high."""
        from env.level import make
        from env.scene import BAR_Z, build, downward

        world = self.world([], (0, 0))
        model = build(make(0))
        rail = next(g for g in range(model.ngeom) if model.geom_type[g] == 7 and model.mesh(model.geom_dataid[g]).name == "look_rail")
        first = model.mesh_vertadr[model.geom_dataid[rail]]
        points = (model.mesh_vert[first:first + model.mesh_vertnum[model.geom_dataid[rail]]] @ self.turned(model.geom_quat[rail]).T + model.geom_pos[rail])
        beam = points[points[:, 2] > points[:, 2].max() - 0.05][:, 2].min()
        self.assertGreater(beam, 1.15)
        for lift in (False, True):
            if lift:  # as it holds the handle of a crate in the doorway
                self.assertTrue(world.robot.move_hand([world.robot.local(0.5, BAR_Z)], downward(0, 60), 1.0))
            self.assertLess(max(points[:, 2].max() for _, points in self.parts(world)), beam)

    def turned(self, quat):
        import mujoco
        import numpy as np

        turn = np.empty(9)
        mujoco.mju_quat2Mat(turn, quat)
        return turn.reshape(3, 3)

    def test_it_fits_through_the_frame(self):
        from env.scene import FRAME

        for name, points in self.parts(self.world([], (0, 0))):
            self.assertLess(abs(points[:, 1]).max(), FRAME / 2 - 0.02, name)

    def test_the_hand_goes_where_it_is_sent(self):
        import numpy as np

        from env.scene import downward

        for yaw in (0.0, math.pi / 2, math.pi):
            turned = downward(yaw, 30)
            np.testing.assert_allclose(turned.T @ turned, np.eye(3), atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(turned), 1)
            np.testing.assert_allclose(turned[:, 2], (0.5 * math.cos(yaw), 0.5 * math.sin(yaw), -math.cos(math.radians(30))), atol=1e-12)
            np.testing.assert_allclose(turned[:, 0], (-math.sin(yaw), math.cos(yaw), 0), atol=1e-12)


if __name__ == "__main__":
    unittest.main()
