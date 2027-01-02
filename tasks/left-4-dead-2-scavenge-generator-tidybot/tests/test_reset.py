"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import math
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR.partition(".")[0]), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import run

        first = run("nothing", 100)
        second = run("nothing", 100)
        self.assertEqual(str(first["start"]), str(second["start"]))
        self.assertEqual(first["events"], second["events"])

    def test_nothing_stands_still_until_clock_expires_with_zero_score(self):
        from env.trial import run

        res = run("nothing", 100)
        self.assertFalse(res["completed"])
        self.assertTrue(res["timed_out"])
        self.assertEqual(res["source_score"], 0.0)
        self.assertEqual(res["benchmark_score"], 0.0)
        self.assertEqual([e["event"] for e in res["events"]], ["scavenge_clock_expired"])

    def test_objects_rest_without_drift_for_two_seconds(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import ScavengeEnv

        env = ScavengeEnv(make_layout(100), Game())
        try:
            init_cans = {name: env.can_pos(name) for name in env.can_info}
            init_rob = env.robot_xy()
            env.wait_seconds(2.0, label="rest_check")
            for name, p0 in init_cans.items():
                p1 = env.can_pos(name)
                drift = math.dist(p0, p1)
                self.assertLess(drift, 0.002, f"{name} drifted {drift:.4f} m at rest")
            self.assertLess(math.dist(init_rob, env.robot_xy()), 0.002)
            self.assertEqual(env.game.score, 0.0)
            self.assertEqual(env.game.events, [])
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()
