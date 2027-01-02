"""Simulator reset, determinism, idle stability, and shortcut rule-off tests.

Automatically skipped on bare Python installations without MuJoCo (GitHub's stdlib
check step) while executing fully inside the MuJoCo 4.2.0 test environment.
"""

from __future__ import annotations

import unittest

try:
    import mujoco  # noqa: F401

    HAS_MUJOCO = True
except ImportError:
    HAS_MUJOCO = False


@unittest.skipUnless(HAS_MUJOCO, "MuJoCo is not installed in this Python environment")
class TestSimulatorReset(unittest.TestCase):
    def test_reset_determinism_and_distinct_seeds(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import DayZScavengeEnv

        env_a1 = DayZScavengeEnv(make_layout(100), Game())
        s_a1 = dict(env_a1.start_state)
        env_a1.close()

        env_a2 = DayZScavengeEnv(make_layout(100), Game())
        s_a2 = dict(env_a2.start_state)
        env_a2.close()

        env_b = DayZScavengeEnv(make_layout(101), Game())
        s_b = dict(env_b.start_state)
        env_b.close()

        self.assertEqual(s_a1, s_a2)
        self.assertNotEqual(s_a1, s_b)

    def test_idle_stability_at_start_no_drift_or_spontaneous_events(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import DayZScavengeEnv

        g = Game()
        env = DayZScavengeEnv(make_layout(100), g)
        try:
            init_sup = {k: env.supply_pos(k).copy() for k in env.supply_info}
            env.wait_seconds(5.0, label="stability_check")
            self.assertEqual(g.trace, [])
            self.assertEqual(g.score, 0.0)
            self.assertFalse(g.over)
            for k, p0 in init_sup.items():
                p1 = env.supply_pos(k)
                drift = float(((p1 - p0) ** 2).sum() ** 0.5)
                self.assertLess(drift, 0.015, f"{k} drifted {drift:.4f} m while idle")
            for dname in env.door_info:
                self.assertLess(abs(env.door_angle(dname)), 0.03)
        finally:
            env.close()

    def test_public_observation_with_cameras(self):
        from env.agent import DayZScavengeAgentInterface

        iface = DayZScavengeAgentInterface(seed=100, render_images=False)
        try:
            obs = iface.observe()
            self.assertEqual(obs["hud"]["health"], 100)
            self.assertEqual(obs["hud"]["supplies_packed"], 0)
            self.assertEqual(len(obs["robot"]["arm_q"]), 6)
            self.assertEqual(len(obs["robot"]["hand_q"]), 16)
        finally:
            iface.close()

    def test_shortcut_blocked_by_stash_packing_and_succeeds_when_off(self):
        from env.trial import run

        r_on = run(plan="shortcut", seed=0)
        self.assertFalse(r_on["completed"])
        self.assertEqual(r_on["source_score"], 0.0)
        self.assertTrue(any(e["event"] == "unpacked_stash_drop" for e in r_on["events"]))

        r_off = run(plan="shortcut", seed=0, rules_off=("stash_packing_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertEqual(r_off["source_score"], 120.0)
        self.assertFalse(any(e["event"] == "unpacked_stash_drop" for e in r_off["events"]))


if __name__ == "__main__":
    unittest.main()
