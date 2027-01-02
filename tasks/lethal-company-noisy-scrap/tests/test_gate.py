"""Button edges, physical door interlock and the departure conditions."""

from unittest import TestCase, skipUnless
from importlib.util import find_spec
from env.detect import PushButton, aboard
from env.rules import Game, DEADLINE


class Stroke(TestCase):
    def setUp(self):
        self.pad = PushButton()

    def test_rejected_stroke_cannot_retrigger_until_release(self):
        sample = self.pad.sample
        self.assertIsNone(sample(0, 0.009, True, False))
        self.assertEqual(sample(0.03, 0.009, True, False), "early_press")
        for now, hit in ((0.04, False), (0.05, True), (0.08, True)):
            self.assertIsNone(sample(now, 0.009, hit, True))
        self.assertIsNone(sample(0.09, 0.001, False, True))
        self.assertIsNone(sample(0.10, 0.008, True, True))
        self.assertEqual(sample(0.13, 0.008, True, True), "pressed")

    def test_manifest_cannot_become_ready_mid_stroke(self):
        self.pad.sample(0, 0.009, True, False)
        self.assertEqual(self.pad.sample(0.03, 0.009, True, True), "early_press")

    def test_broken_contact_resets_clock(self):
        for t, finger in [
            (0, True),
            (0.028, True),
            (0.029, False),
            (0.03, True),
            (0.059, True),
        ]:
            self.assertIsNone(self.pad.sample(t, 0.008, finger, True))
        self.assertEqual(self.pad.sample(0.06, 0.008, True, True), "pressed")

    def test_interrupted_dwell_starts_a_new_eligibility_window(self):
        for depth, finger in ((0.005, True), (0.010, False)):
            with self.subTest(depth=depth, finger=finger):
                sample = PushButton().sample
                self.assertIsNone(sample(0.000, 0.010, True, False))
                self.assertIsNone(sample(0.010, depth, finger, False))
                self.assertIsNone(sample(0.020, 0.010, True, True))
                self.assertIsNone(sample(0.049, 0.010, True, True))
                self.assertEqual(sample(0.050, 0.010, True, True), "pressed")

    def test_depth_alone_does_not_press(self):
        for finger, depth in [(False, 0.012), (True, 0.00799)]:
            for t in (0, 0.04):
                self.assertIsNone(self.pad.sample(t, depth, finger, True))

    def test_bay_limits(self):
        self.assertTrue(aboard((0, 4.22)))
        for pos in ((-0.65, 4.22), (0.4, 4.22), (0, 2.95), (0, 4.75)):
            self.assertFalse(aboard(pos))

    def test_five_items_without_closure(self):
        game = Game()
        for item in range(5):
            game.cargo(item, True)
        game.step(1, pushed=True, robot_aboard=True)
        self.assertFalse(game.completed)
        self.assertEqual(game.events[-1]["event"], "door_open")

    def test_removal_and_clock_still_apply(self):
        for t, outcome in [
            (1, "incomplete_departure"),
            (DEADLINE, "departure_timeout"),
        ]:
            game = Game()
            for item in range(5):
                game.cargo(item, True)
            game.sealed = True
            game.cargo(2, False)
            game.step(t, pushed=True, robot_aboard=True)
            self.assertFalse(game.completed)
            self.assertEqual(game.events[-1]["event"], outcome)


@skipUnless(find_spec("mujoco"), "needs MuJoCo")
class GatePhysics(TestCase):
    def sim(self, block=None):
        from env.sim import Simulation
        from env.trial import layout

        spec = layout(100)
        if block:
            spec["obstruction"] = block
        s = Simulation(spec, Game())
        self.addCleanup(s.close)
        return s

    def test_guard_has_its_own_coordinates(self):
        from env.trial import layout

        s = self.sim()
        pos = [s.d.joint("guard_" + a).qpos[0] for a in "xy"]
        self.assertEqual(pos, layout(100)["patrol"])
        self.assertEqual((s.plunger[0], s.hatch[0]), (0.0, 0.0))
        self.assertEqual(s.m.nmocap, 0)
        self.assertEqual(s.d.ncon, 0)
        self.assertFalse(s.game.sealed)
        self.assertTrue(
            all(
                s.m.body(i).id != s.robot
                for i in ("guard", "piece0", "handle", "shutter")
            )
        )

    def test_patrol_collides_with_the_rail_and_scenery(self):
        import mujoco as mj

        s = self.sim()
        m = s.m
        scratch = mj.MjData(m)
        scratch.qpos[:] = s.d.qpos
        guard, rail = m.geom("patrol").id, m.geom("direct_rail").id
        scratch.joint("guard_y").qpos[0] = 0
        # The guard radius is 240 mm and the rail starts at x = 920 mm.
        for x, expected in ((0.670, False), (0.685, True)):
            scratch.joint("guard_x").qpos[0] = x
            mj.mj_forward(m, scratch)
            hit = any(set(pair) == {guard, rail} for pair in scratch.contact.geom)
            self.assertEqual(hit, expected)
        for i in range(m.ngeom):
            if m.geom_contype[i] == 2 and m.geom_conaffinity[i] == 0:
                self.assertTrue(m.geom_conaffinity[guard] & 2, m.geom(i).name)

    def test_closure_is_measured_and_can_be_lost(self):
        # Sensor unit test, no running trial is changed.
        s = self.sim()
        s.hatch[0] = 2.15
        s._door()
        self.assertFalse(s.game.sealed)
        s.close_at = 0.0
        for q, closed in [(2.14499, False), (2.145, True), (2.14, False)]:
            s.hatch[0] = q
            s._door()
            self.assertEqual(s.game.sealed, closed)
        self.assertEqual([e["event"] for e in s.game.events], ["closed", "reopened"])

    def test_drive_cannot_close_through_either_stop(self):
        import mujoco as mj

        for block, panel in [
            ("front", "hatch_panel"),
            ("side", "side_panel"),
            (None, None),
        ]:
            with self.subTest(block=block):
                s = self.sim(block)
                s.door_ctrl[0] = 2.15
                mj.mj_step(s.m, s.d, nstep=900)
                if block:
                    pair = {s.m.geom(panel).id, s.m.geom("test_stop").id}
                    self.assertTrue(any(set(c) == pair for c in s.d.contact.geom))
                    self.assertLess(s.hatch[0], 1.6)
                else:
                    self.assertAlmostEqual(s.hatch[0], 2.15, places=4)
