"""MuJoCo 4.2.0 physics integration tests for Outer Wilds: Ash Twin Project Warp Core Extraction.

Skipped automatically when MuJoCo is not installed (pure-stdlib python3 -S CI check),
and executed in full whenever MuJoCo is installed.
"""

from importlib.util import find_spec
import math
import unittest

HAS_MUJOCO = find_spec("mujoco") is not None


@unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
class TestAshTwinPhysics(unittest.TestCase):
    def test_reset_determinism_and_seed_diversity(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AshTwinVaultEnv

        e1 = AshTwinVaultEnv(make_layout(100), Game())
        e2 = AshTwinVaultEnv(make_layout(100), Game())
        e3 = AshTwinVaultEnv(make_layout(101), Game())
        try:
            self.assertEqual(e1.start_state, e2.start_state)
            self.assertNotEqual(e1.start_state, e3.start_state)
            self.assertAlmostEqual(e1.socket_depression_m("socket_1"), 0.0, places=4)
            self.assertAlmostEqual(e1.socket_depression_m("socket_2"), 0.0, places=4)
            self.assertAlmostEqual(e1.lever_angle_rad(), 0.0, places=3)
            self.assertGreater(e1.warp_core_up_z(), 0.99)
        finally:
            e1.close()
            e2.close()
            e3.close()

    def test_idle_stability_60s_zero_drift(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AshTwinVaultEnv

        env = AshTwinVaultEnv(make_layout(100), Game())
        try:
            pa0 = env.obj_pos("stone_a").copy()
            pb0 = env.obj_pos("stone_b").copy()
            wc0 = env.obj_pos("warp_core").copy()
            s1_0 = env.socket_depression_m("socket_1")
            s2_0 = env.socket_depression_m("socket_2")
            lv_0 = env.lever_angle_rad()
            env.wait_seconds(60.0, label="idle_stability")
            self.assertFalse(env.game.over)
            self.assertEqual(env.game.source_score, 0.0)
            self.assertLess(float(math.dist(pa0, env.obj_pos("stone_a"))), 0.005)
            self.assertLess(float(math.dist(pb0, env.obj_pos("stone_b"))), 0.005)
            self.assertLess(float(math.dist(wc0, env.obj_pos("warp_core"))), 0.005)
            self.assertLess(abs(env.socket_depression_m("socket_1") - s1_0), 0.002)
            self.assertLess(abs(env.socket_depression_m("socket_2") - s2_0), 0.002)
            self.assertLess(abs(env.lever_angle_rad() - lv_0), 0.02)
        finally:
            env.close()

    def test_pedestal_socket_mass_threshold_light_vs_heavy(self):
        """Real 760 N/m spring physics: 0.70 kg light load stays below 18 mm (OFF),
        while real 1.90 kg Nomai Projection Stone compresses >= 20 mm and latches ON."""
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AshTwinVaultEnv

        layout = make_layout(100)
        # 1) Light 0.70 kg stone placed on Socket 1 stays below 18 mm threshold
        env_light = AshTwinVaultEnv(layout, Game())
        try:
            bid = mujoco.mj_name2id(env_light.model, mujoco.mjtObj.mjOBJ_BODY, "stone_a")
            env_light.model.body_mass[bid] = 0.70
            sx, sy = layout["socket_1"]["pos"]
            adr = env_light.stone_info["stone_a"]["qadr"]
            env_light.data.qpos[adr : adr + 3] = [sx, sy, 0.12]
            env_light.data.qpos[adr + 3 : adr + 7] = [1.0, 0.0, 0.0, 0.0]
            env_light.data.qvel[:] = 0.0
            mujoco.mj_forward(env_light.model, env_light.data)
            env_light.wait_seconds(1.4, label="light_stone_check")
            dep_light = env_light.socket_depression_m("socket_1")
            self.assertGreater(dep_light, 0.004)
            self.assertLess(dep_light, 0.014)
            self.assertFalse(env_light.game.socket_1_seated)
        finally:
            env_light.close()

        # 2) Real 1.90 kg Stone A seated by TidyBot Robotiq 2F-85 gripper latches >= 20 mm, and lifting unlatches
        env = AshTwinVaultEnv(layout, Game())
        try:
            self.assertTrue(env.grasp_stone("stone_a"))
            self.assertTrue(env.place_on_socket("socket_1"))
            env.wait_seconds(0.4, label="settle_socket_1")
            dep_heavy = env.socket_depression_m("socket_1")
            self.assertGreaterEqual(dep_heavy, 0.020)
            self.assertTrue(env.game.socket_1_seated)

            self.assertTrue(env.grasp_stone("stone_a"))
            env.wait_seconds(0.5, label="lift_socket_1")
            self.assertFalse(env.game.socket_1_seated)
            self.assertLess(env.socket_depression_m("socket_1"), 0.005)
        finally:
            env.close()

    def test_orb_lever_requires_both_stones_and_opens_armored_shutter(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AshTwinVaultEnv

        layout = make_layout(100)
        # 1) Premature lever pull without stones: shutter stays physically shut
        env_pre = AshTwinVaultEnv(layout, Game())
        try:
            self.assertFalse(env_pre.pull_orb_lever())
            self.assertIn("premature_lever_bypass_attempt", env_pre.game.prohibited_events)
            self.assertFalse(env_pre.game.shutter_unlocked)
            sn, ss = env_pre.shutter_slides_m()
            self.assertLess(max(sn, ss), 0.02)
        finally:
            env_pre.close()

        # 2) Valid sequence: seat both stones -> pull lever -> lever stays tilted > 45 deg & shutter opens!
        env = AshTwinVaultEnv(layout, Game())
        try:
            self.assertTrue(env.grasp_stone("stone_a"))
            self.assertTrue(env.place_on_socket("socket_1"))
            self.assertTrue(env.grasp_stone("stone_b"))
            self.assertTrue(env.place_on_socket("socket_2"))
            self.assertTrue(env.pull_orb_lever())
            self.assertTrue(env.wait_for_shutter_open(3.0))
            self.assertGreater(env.lever_angle_rad(), 0.7854)
            sn, ss = env.shutter_slides_m()
            self.assertGreaterEqual(min(sn, ss), 0.22)
            self.assertTrue(env.game.containment_shutter_open)
        finally:
            env.close()

    def test_fragile_warp_core_shatters_on_real_gravity_drop(self):
        """Real MuJoCo gravity drop of the fragile Advanced Warp Core shatters it cleanly."""
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AshTwinVaultEnv

        env = AshTwinVaultEnv(make_layout(100), Game())
        try:
            adr = env.warp_core_info["qadr"]
            # Drop upright Warp Core from 0.72 m above clear floor in West chamber
            env.data.qpos[adr : adr + 3] = [-2.2, 0.0, 0.72]
            env.data.qpos[adr + 3 : adr + 7] = [1.0, 0.0, 0.0, 0.0]
            env.data.qvel[:] = 0.0
            mujoco.mj_forward(env.model, env.data)
            env.wait_seconds(1.2, label="fragility_gravity_drop")
            self.assertTrue(env.game.over)
            self.assertFalse(env.game.completed)
            self.assertFalse(env.game.timed_out)
            self.assertTrue(env.game.warp_core_shattered)
            self.assertEqual(env.game.trace[-1]["event"], "warp_core_shattered")
        finally:
            env.close()

    def test_shortcut_blocked_when_enforced_and_fast_when_interlock_rule_off(self):
        from env.trial import run

        r_on = run("shortcut", 100)
        self.assertFalse(r_on["completed"])
        self.assertTrue(r_on["timed_out"])
        evs = [e["event"] for e in r_on["events"]]
        self.assertIn("premature_lever_bypass_attempt", evs)
        self.assertIn("shutter_reach_through_attempt", evs)

        r_off = run("shortcut", 100, rules_off=("interlock_sequence_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertLess(r_off["seconds"], 35.0)

    def test_lose_struck_by_thermal_pulse_and_wins_when_rule_off(self):
        from env.trial import run

        r_on = run("lose", 100)
        self.assertFalse(r_on["completed"])
        self.assertFalse(r_on["timed_out"])
        self.assertEqual(r_on["events"][-1]["event"], "thermal_pulse_strike")

        r_off = run("lose", 100, rules_off=("thermal_pulse_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertEqual(r_off["source_score"], 6.0)
        self.assertEqual(r_off["benchmark_score"], 100.0)

    def test_nothing_baseline_expires_at_supernova_limit(self):
        from env.trial import run

        r = run("nothing", 100)
        self.assertFalse(r["completed"])
        self.assertTrue(r["timed_out"])
        self.assertEqual(r["source_score"], 0.0)
        self.assertEqual(r["events"][-1]["event"], "supernova_expired")


if __name__ == "__main__":
    unittest.main()
