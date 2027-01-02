import unittest
from importlib.util import find_spec
from pathlib import Path

READY = (
    find_spec("mujoco")
    and (
        Path(__file__).resolve().parents[1] / "downloads/franka_emika_panda/panda.xml"
    ).is_file()
    and (
        Path(__file__).resolve().parents[1] / "downloads/wonik_allegro/right_hand.xml"
    ).is_file()
)


@unittest.skipUnless(READY, "needs MuJoCo and Panda assets")
class Reset(unittest.TestCase):
    def test_same_seed(self):
        import numpy as np

        from env.layout import layout
        from env.sim import Sim

        a, b = (Sim(layout(101)) for _ in range(2))
        np.testing.assert_array_equal(a.d.qpos, b.d.qpos)
        np.testing.assert_array_equal(a.d.ctrl, b.d.ctrl)

    def test_grasp_release_and_rest(self):
        from env.layout import layout
        from env.sim import Sim, Tools

        s = Sim(layout(100))
        t = Tools(s)
        t.dock(0)
        t.pick()
        self.assertEqual(s.game.picked, {0})
        self.assertEqual(s.game.score, 0)
        t.deposit(False)
        self.assertEqual(s.game.score, 0)
        s.move("open", 0.28, jaw=255)
        t.wait(0.4)
        self.assertEqual(s.game.delivered, {0})

    def test_only_release_changes(self):
        from env.layout import layout
        from env.sim import Sim, Tools

        s = Sim(layout(100), ("release",))
        t = Tools(s)
        t.dock(0)
        t.pick()
        self.assertEqual(s.game.score, 0)
        t.deposit(False)
        self.assertEqual(s.game.delivered, {0})
        self.assertEqual(s.game.events[-2]["event"], "unreleased_credit")
        self.assertGreaterEqual(s.sensors[0].rest, 15)

    def test_stationary(self):
        from env.trial import play

        s = play("nothing", 100)
        self.assertEqual(s.game.score, 0)
        self.assertEqual(s.game.events[-1]["event"], "watchdog")
        self.assertFalse(s.game.picked)
