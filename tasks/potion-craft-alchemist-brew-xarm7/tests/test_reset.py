"""MuJoCo reset determinism and idle-scene tests (skipped cleanly on bare-Python GitHub Check CI)."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class ResetTests(unittest.TestCase):
    def test_same_seed_gives_identical_start_and_different_seed_differs(self):
        from env.sim import ApothecarySim
        from env.trial import ROBOT_KIND

        s0_a = ApothecarySim(seed=0, robot_kind=ROBOT_KIND).start_state
        s0_b = ApothecarySim(seed=0, robot_kind=ROBOT_KIND).start_state
        s1 = ApothecarySim(seed=1, robot_kind=ROBOT_KIND).start_state
        self.assertEqual(str(s0_a), str(s0_b))
        self.assertNotEqual(str(s0_a), str(s1))

    def test_idle_scene_stands_still_without_scoring_or_drifting(self):
        import numpy as np
        from env.layout import HERB_NAMES
        from env.sim import ApothecarySim
        from env.trial import ROBOT_KIND

        sim = ApothecarySim(seed=0, robot_kind=ROBOT_KIND)
        before = {h: sim.data.xpos[sim.herb_body_ids[h]].copy() for h in HERB_NAMES}
        before["ewer"] = sim.data.xpos[sim.ewer_body_id].copy()
        for _ in range(300):  # 3.0 s of 2 ms physics with policy doing nothing
            sim.step_control(action_name="idle")
        after = {h: sim.data.xpos[sim.herb_body_ids[h]].copy() for h in HERB_NAMES}
        after["ewer"] = sim.data.xpos[sim.ewer_body_id].copy()
        max_drift = max(float(np.linalg.norm(after[k] - before[k])) for k in before)
        self.assertLess(max_drift, 0.005)
        self.assertEqual(sim.game.score, 0.0)
        self.assertEqual(sim.game.benchmark_score, 0.0)
        self.assertEqual(sim.game.events, [])


if __name__ == "__main__":
    unittest.main()
