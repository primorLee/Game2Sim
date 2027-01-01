"""Simulator-level reset, determinism, and 60-second stillness tests.

The CI folder check runs without MuJoCo, so these tests skip themselves when
`mujoco` is not installed and run automatically whenever MuJoCo is available.
"""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.sim import ShrineSim

        s1 = ShrineSim(seed=100)
        s2 = ShrineSim(seed=100)
        try:
            self.assertEqual(str(s1.start_state), str(s2.start_state))
        finally:
            s1.close()
            s2.close()

    def test_level_stands_still_for_one_minute_with_nobody_acting(self):
        import numpy as np
        from env.sim import ShrineSim

        sim = ShrineSim(seed=100)
        try:
            start_robot = sim.base_pose().copy()
            start_bridge = sim.bridge_angle_deg()
            start_objs = {n: sim.body_pos(n).copy() for n in (*sim.cw_names, *sim.orb_names)}

            # Stand completely still for 60 simulated seconds
            sim.wait(60.0)

            self.assertFalse(sim.game.over)
            self.assertFalse(sim.game.completed)
            self.assertEqual(sim.game.score, 0.0)
            self.assertEqual(sim.game.benchmark_score, 0.0)
            self.assertEqual(sim.game.events, [])
            self.assertLess(float(np.linalg.norm(sim.base_pose()[:2] - start_robot[:2])), 0.005)
            self.assertLess(abs(sim.bridge_angle_deg() - start_bridge), 0.25)
            for name, p0 in start_objs.items():
                drift = float(np.linalg.norm(sim.body_pos(name) - p0))
                self.assertLess(drift, 0.005, f"{name} drifted {drift:.4f} m while idle")
        finally:
            sim.close()


if __name__ == "__main__":
    unittest.main()
