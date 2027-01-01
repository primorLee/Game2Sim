import unittest
from importlib.util import find_spec
from env.trial import describe


class Reset(unittest.TestCase):
    def test_repeatable(self):
        self.assertEqual(describe(1000), describe(1000))
        self.assertNotEqual(describe(1000), describe(1001))

    @unittest.skipUnless(find_spec("mujoco") and find_spec("numpy"), "physics optional")
    def test_real_lift_and_release(self):
        from env.robot import Robot
        from env.rules import Game, layout, X, TARGET

        for _ in range(2):
            g = Game(layout(1010))
            with Robot(g, 1010, "smoke") as r:
                if _ == 0:
                    start = r.start
                self.assertEqual(start, r.start)
                b = g.books[0]
                r.move("drive", x=b["x"], y=b["y"])
                r.move("lower", z=0.001)
                r.move("grasp", gap=0.008)
                r.move("lift", z=0.115)
                self.assertGreater(r.d.qpos[r.offset + 2], 0.10)
                r.move("carry", x=X[2], y=TARGET)
                self.assertGreater(r.d.qpos[r.offset + 2], 0.10)
                self.assertFalse(g.slots)
                r.move("place", z=0.001)
                r.move("release", gap=0.037)
                r.move("retract", z=0.115)
                self.assertEqual(g.slots, {2: 0})


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy"), "physics optional")
class MobileTests(unittest.TestCase):
    def robot(self, plan):
        from env.robot import Robot
        from env.rules import Game, layout

        return Robot(Game(layout(1042)), 1042, plan)

    def test_traction_controls_drive(self):
        for grip in (True, False):
            with self.robot("traction-" + str(grip)) as r:
                if not grip:
                    r.m.geom_friction[list(r.wheels), 0] = 0.00001
                r.move("drive", x=0.25)
                self.assertEqual(r.loaded, 4)
                q = r.d.qpos[r.qidx[0]]
                self.assertAlmostEqual(q, 0.25 if grip else 0, delta=0.001)
                self.assertGreater(abs(r.d.joint("axle0").qpos[0]), 4)

    def test_empty_grasp_does_not_carry(self):
        with self.robot("empty") as r:
            r.transfer(0.0, 0.0, -0.3, -0.115)
            events = {e["event"] for e in r.game.events}
            self.assertIn("grip_missed", events)
            self.assertNotIn("carry", events)
            self.assertEqual(r.game.slots, {})

    def test_clamp_and_route(self):
        with self.robot("loaded") as r:
            b = r.game.books[3]
            r.move("drive", x=b["x"], y=b["y"])
            r.move("lower", z=0.001)
            r.move("grasp", gap=0.008)
            r.move("lift", z=0.115)
            for x, y in [
                (-0.30, -0.11),
                (0.30, -0.11),
                (0.3, 0.11),
                (-0.3, 0.11),
                (0, -0.11),
                (0.30, 0),
            ]:
                r.move("carry", x=x, y=y)
                self.assertEqual(r.held, [3])
                self.assertGreater(min(r.pad_force), 1)
                self.assertEqual(r.loaded, 4)
                self.assertGreater(r.d.qpos[r.offset + 7 * 3 + 2], 0.1)

    def test_chassis_and_force_limits(self):
        import mujoco as mj

        with self.robot("chassis") as r:
            self.assertEqual(r.m.joint("drive").type[0], mj.mjtJoint.mjJNT_FREE)
            self.assertAlmostEqual(r.m.body("base").subtreemass[0], 4.75, places=4)
            self.assertTrue(all(r.m.body_gravcomp == 0))
            for i in range(4):
                self.assertAlmostEqual(r.m.geom(f"tire{i}").size[0], 0.045)
            self.assertEqual(r.m.neq, 1)
            self.assertLessEqual(max(abs(r.d.actuator_force[:4])), 0.28)
            self.assertGreater(r.feed_z, 0)
