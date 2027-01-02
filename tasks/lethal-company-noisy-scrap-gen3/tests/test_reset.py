import unittest
from importlib.util import find_spec

from env.rules import Game
from env.trial import layout, describe


class Layouts(unittest.TestCase):
    def test_pairs(self):
        for seed in range(0, 16, 2):
            a, b = layout(seed), layout(seed + 1)
            self.assertEqual({a.pop("loud"), b.pop("loud")}, {3, 4})
            self.assertEqual(a, b)
            self.assertEqual(describe(seed)["problems"], [])


@unittest.skipUnless(find_spec("mujoco"), "needs MuJoCo")
class Physics(unittest.TestCase):
    def test_reset_and_idle(self):
        from env.sim import Simulation, DT

        sim = Simulation(layout(100), Game())
        self.assertEqual(sim.start, Simulation(layout(100), Game()).start)
        sim.advance(round(60 / DT))
        self.assertEqual(sim.game.score, 0)
        self.assertEqual(sim.game.events, [])
        for item, y in zip(sim.cargo, sim.pickups):
            self.assertAlmostEqual(item.qpos[1], y, places=4)
            self.assertAlmostEqual(item.qpos[2], 0.8015, places=3)

    def test_real_grip_and_release(self):
        from env.sim import Simulation

        sim = Simulation(layout(100), Game())
        sim.pick()
        self.assertTrue(sim.lifted[0].on)
        self.assertGreater(sim.cargo[0].qpos[2], 0.90)
        sim.place()
        self.assertFalse(sim.lifted[0].on)
        self.assertEqual(sim.game.score, 0)

    def test_rattle_pair_shares_physics_until_the_route_decision(self):
        from env.sim import Simulation
        import numpy as np

        a, b = [Simulation(layout(seed), Game()) for seed in (100, 101)]
        for sim in (a, b):
            self.assertFalse(sim.cue().any())
            sim.drive(0, sim.pickups[3])
            sim.pick()
            self.assertTrue(sim.lifted[3].on)
            self.assertEqual(sim.cue().shape, (800,))
            self.assertNotIn("heard", [event["event"] for event in sim.game.events])
        np.testing.assert_array_equal(a.d.qpos, b.d.qpos)
        np.testing.assert_array_equal(a.d.qvel, b.d.qvel)
        self.assertNotEqual(bool(a.cue().any()), bool(b.cue().any()))

    def test_patrol_contact_between_control_updates(self):
        from env.sim import Simulation, Tools

        # At -0.287 m the first touch is gone by the next 20 ms update.
        for x in (-0.287, -0.285):
            with self.subTest(x=x):
                sim = Simulation(layout(0), Game())
                robot = Tools(sim)
                robot.grasp()
                robot.drive(x, 3.16)
                self.assertTrue(sim.game.over)
                self.assertFalse(sim.game.completed)
                touch, end = sim.game.events[-2:]
                self.assertEqual(touch["event"], "patrol_contact")
                self.assertEqual(end["event"], "captured")
                self.assertEqual(touch["t"], end["t"])
                self.assertEqual(touch["geoms"], [sim.patrol, sim.m.geom("bumper").id])
                self.assertTrue(
                    any(set(pair) == set(touch["geoms"]) for pair in sim.d.contact.geom)
                )
                self.assertLess(end["t"], 8.08)
                robot.drive(0, 3.16)
                self.assertEqual(sim.game.events[-1], end)

    def test_quiet_crossing_without_contact(self):
        from env.sim import Simulation, Tools

        sim = Simulation(layout(0), Game())
        robot = Tools(sim)
        robot.grasp()
        robot.drive(0, 3.16)
        self.assertFalse(sim.game.over)
        self.assertTrue(sim.lifted[0].on)
        self.assertNotIn("patrol_contact", [e["event"] for e in sim.game.events])

    def test_patrol_contact_exactly_at_deadline(self):
        from env.sim import Simulation, Tools
        import mujoco as mj

        sim = Simulation(layout(0), Game())
        self.addCleanup(sim.close)
        robot = Tools(sim)
        robot.wait(127.86)
        robot.drive(-0.29112, 3.16)
        self.assertEqual(sim.game.seconds, 134.0)
        check = mj.MjData(sim.m)
        check.qpos[:] = sim.d.qpos
        mj.mj_forward(sim.m, check)
        pair = {sim.patrol, sim.m.geom("bumper").id}
        self.assertTrue(any(set(p) == pair for p in check.contact.geom))
        self.assertEqual(sim.game.events[-1]["event"], "captured")
        self.assertFalse(sim.game.timed_out)
        self.assertEqual(sim.game.events[-2]["event"], "patrol_contact")
        self.assertTrue(any(set(p) == pair for p in sim.d.contact.geom))

    def test_clock_observation_follows_active_rule(self):
        from unittest.mock import patch
        from env.sim import Simulation, Tools

        for off, initial, elapsed, remaining in [
            ((), 134, 1, 133),
            (("departure",), 300, 135, 165),
        ]:
            with self.subTest(off=off):
                sim = Simulation(layout(0), Game(off))
                self.addCleanup(sim.close)
                robot = Tools(sim)
                with patch.object(sim, "picture", return_value=None):
                    self.assertEqual(robot.observe()["seconds_left"], initial)
                    robot.wait(elapsed)
                    state = robot.observe()
                    self.assertFalse(state["done"])
                    self.assertEqual(state["seconds_left"], remaining)
