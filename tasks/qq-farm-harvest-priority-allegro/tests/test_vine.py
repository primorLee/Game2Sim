"""Static fixture tests. No trial or policy is run."""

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
class Stem(unittest.TestCase):
    def setUp(self):
        from env.layout import layout
        from env.sim import Sim

        self.sim = Sim(layout(6))

    def test_attached_and_above_soil_at_reset(self):
        from env.layout import Z

        s = self.sim
        s.release_stems()
        self.assertTrue(all(s.d.eq_active[s.stems]))
        for i, stem in enumerate(s.stems):
            crop = s.d.body(f"crop{i}")
            self.assertAlmostEqual(crop.xpos[2] - Z, 0.114)
            self.assertAlmostEqual(s.m.eq_data[stem][2], 0.035)
            self.assertAlmostEqual(s.m.eq_data[stem][5], 0.149)
            self.assertTrue(
                s.d.geom(f"fruit{i}").xpos[2] - s.m.geom(f"fruit{i}").size[2] > Z + 0.08
            )
        self.assertFalse(s.game.picked)

    def test_only_upward_load_separates_a_stem(self):
        import mujoco as mj

        s = self.sim
        fruit = s.m.body("crop2").id
        for load in (-3.0, 1.2, 3.0):
            s.d.xfrc_applied[fruit, 2] = load
            mj.mj_forward(s.m, s.d)
            s.release_stems()
            self.assertEqual(bool(s.d.eq_active[s.stems[2]]), load < 3)
        self.assertEqual(
            s.d.eq_active[s.stems].tolist(), [True, True, False, True, True]
        )
        self.assertFalse(s.game.picked)
        self.assertEqual(s.game.score, 0)
        self.assertEqual([e["event"] for e in s.game.events], ["detached"])
