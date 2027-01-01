"""MuJoCo environment reset determinism, idle stability, and timeout tests (`env/sim.py`).

Skipped cleanly when running pure-Python CI (`python -S`) without MuJoCo installed.
"""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class TestResetAndStability(unittest.TestCase):
    def test_same_seed_gives_identical_start_and_different_seeds_differ(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import EggScrambleEnv

        e1 = EggScrambleEnv(make_layout(100), Game())
        s1 = str(e1.start_state)
        e1.close()

        e2 = EggScrambleEnv(make_layout(100), Game())
        s2 = str(e2.start_state)
        e2.close()

        e3 = EggScrambleEnv(make_layout(101), Game())
        s3 = str(e3.start_state)
        e3.close()

        self.assertEqual(s1, s2)
        self.assertNotEqual(s1, s3)

    def test_idle_arena_stays_physically_still_for_60_seconds(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import EggScrambleEnv

        g = Game(off=["rival_raider"])
        env = EggScrambleEnv(make_layout(0), g)
        try:
            p0 = {name: env.egg_pos(name).copy() for name in env.egg_info}
            env.wait_seconds(60.0, label="stability_check")
            for name, pos0 in p0.items():
                pos1 = env.egg_pos(name)
                drift = float(((pos1 - pos0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.01, f"{name} drifted {drift:.4f} m while idle")
            self.assertEqual(g.score, 0.0)
            self.assertEqual(g.trace, [])
            self.assertFalse(g.over)
        finally:
            env.close()

    def test_nothing_plan_reaches_120s_match_timeout(self):
        from env.trial import run

        res = run("nothing", 0)
        self.assertFalse(res["completed"])
        self.assertTrue(res["timed_out"])
        self.assertEqual(res["source_score"], 0.0)
        self.assertAlmostEqual(res["seconds"], 120.0, delta=0.05)
        self.assertEqual(res["events"][-1]["event"], "match_time_expired")


if __name__ == "__main__":
    unittest.main()
