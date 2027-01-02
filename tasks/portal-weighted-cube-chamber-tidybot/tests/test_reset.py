"""MuJoCo 4.2.0 physics integration tests for Portal: Weighted Cube & Aperture Chamberlock.

Skipped automatically when MuJoCo is not installed (pure-Python CI check.yml),
and executed in full whenever MuJoCo is available.
"""

from importlib.util import find_spec
import math
import unittest

HAS_MUJOCO = find_spec("mujoco") is not None


@unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
class TestPortalChamberPhysics(unittest.TestCase):
    def test_reset_determinism_and_seed_diversity(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import PortalChamberEnv

        e1 = PortalChamberEnv(make_layout(100), Game())
        e2 = PortalChamberEnv(make_layout(100), Game())
        e3 = PortalChamberEnv(make_layout(101), Game())
        try:
            self.assertEqual(e1.start_state, e2.start_state)
            self.assertNotEqual(e1.start_state, e3.start_state)
            self.assertAlmostEqual(float(e1.data.qpos[e1.btn_qadr["button_1"]]), 0.0, places=4)
            self.assertAlmostEqual(float(e1.data.qpos[e1.btn_qadr["button_2"]]), 0.0, places=4)
        finally:
            e1.close()
            e2.close()
            e3.close()

    def test_idle_stability_60s_zero_drift(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import PortalChamberEnv

        env = PortalChamberEnv(make_layout(100), Game())
        try:
            p_a0 = env.cube_pos("cube_a").copy()
            p_b0 = env.cube_pos("cube_b").copy()
            b1_0 = float(env.data.qpos[env.btn_qadr["button_1"]])
            b2_0 = float(env.data.qpos[env.btn_qadr["button_2"]])
            lv_0 = float(env.data.qpos[env.lever_qadr])
            env.wait_seconds(60.0, label="idle_stability")
            self.assertFalse(env.game.over)
            self.assertEqual(env.game.source_score, 0.0)
            self.assertLess(float(math.dist(p_a0, env.cube_pos("cube_a"))), 0.005)
            self.assertLess(float(math.dist(p_b0, env.cube_pos("cube_b"))), 0.005)
            self.assertLess(abs(float(env.data.qpos[env.btn_qadr["button_1"]]) - b1_0), 0.002)
            self.assertLess(abs(float(env.data.qpos[env.btn_qadr["button_2"]]) - b2_0), 0.002)
            self.assertLess(abs(float(env.data.qpos[env.lever_qadr]) - lv_0), 0.02)
        finally:
            env.close()

    def test_super_button_mass_threshold_physics_light_vs_heavy(self):
        """Real 860 N/m spring physics: 0.8 kg light object compresses < 18 mm (stays OFF),
        whereas 2.2 kg Weighted Storage Cube compresses >= 18 mm (~24.7 mm) and opens gate."""
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import PortalChamberEnv

        layout = make_layout(100)
        # 1) Light 0.8 kg cube on Button 1 must NOT reach 18 mm threshold or open glass gate
        env_light = PortalChamberEnv(layout, Game())
        try:
            bid = mujoco.mj_name2id(env_light.model, mujoco.mjtObj.mjOBJ_BODY, "cube_a")
            env_light.model.body_mass[bid] = 0.80
            bx, by = layout["button_1"]["pos"]
            adr = env_light.cube_info["cube_a"]["qadr"]
            env_light.data.qpos[adr : adr + 3] = [bx, by, 0.14]
            env_light.data.qpos[adr + 3 : adr + 7] = [1.0, 0.0, 0.0, 0.0]
            env_light.data.qvel[:] = 0.0
            mujoco.mj_forward(env_light.model, env_light.data)
            env_light.wait_seconds(1.5, label="light_mass_check")
            dep_light = float(env_light.data.qpos[env_light.btn_qadr["button_1"]])
            self.assertGreater(dep_light, 0.005)
            self.assertLess(dep_light, 0.015)
            self.assertFalse(env_light.game.button_1_pressed)
            self.assertFalse(env_light.game.security_gate_open)
        finally:
            env_light.close()

        # 2) Real 2.2 kg Weighted Cube placed by TidyBot (Kinova Gen3 + Robotiq 2F-85) compresses >= 18 mm & opens gate,
        #    and lifting it back off releases Button 1 & physically closes the glass gate!
        env = PortalChamberEnv(layout, Game())
        try:
            self.assertTrue(env.grasp_cube("cube_a"))
            self.assertTrue(env.place_on_button("button_1"))
            self.assertTrue(env.wait_for_gate_open(3.0))
            dep_heavy = float(env.data.qpos[env.btn_qadr["button_1"]])
            self.assertGreaterEqual(dep_heavy, 0.020)
            self.assertTrue(env.game.button_1_pressed)
            self.assertTrue(env.game.security_gate_open)
            self.assertGreater(float(env.data.qpos[env.gate_n_qadr]), 0.72)

            # Lifting Cube A off Button 1 physically springs pad up and closes Glass Security Gate
            self.assertTrue(env.grasp_cube("cube_a"))
            env.wait_seconds(2.0, label="gate_reclose_check")
            self.assertFalse(env.game.button_1_pressed)
            self.assertFalse(env.game.security_gate_open)
            self.assertLess(float(env.data.qpos[env.btn_qadr["button_1"]]), 0.005)
            self.assertLess(float(env.data.qpos[env.gate_n_qadr]), 0.15)
        finally:
            env.close()

    def test_release_lever_stays_tilted_and_drops_companion_cube_by_gravity(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import PortalChamberEnv

        env = PortalChamberEnv(make_layout(100), Game())
        try:
            z_before = float(env.cube_pos("cube_b")[2])
            self.assertGreater(z_before, 0.85)
            self.assertTrue(env.grasp_cube("cube_a"))
            self.assertTrue(env.place_on_button("button_1"))
            self.assertTrue(env.wait_for_gate_open(3.0))
            self.assertTrue(env.cross_hazard_corridor("east", wait_for_hazard=True))
            self.assertTrue(env.pull_release_lever())
            self.assertTrue(env.wait_for_companion_drop(3.5))
            # Lever physically stays tilted past 45 deg after gripper retracts
            lever_ang = float(env.data.qpos[env.lever_qadr])
            self.assertGreater(lever_ang, 0.7854)
            # Companion Cube B dropped > 0.65 m by gravity onto lower pickup tray (~0.20 m)
            z_after = float(env.cube_pos("cube_b")[2])
            self.assertLess(z_after, 0.24)
            self.assertGreater(z_before - z_after, 0.65)
            self.assertTrue(env.game.release_lever_latched)
            self.assertTrue(env.game.companion_cube_dropped)
        finally:
            env.close()

    def test_shortcut_fails_with_rules_on_and_beats_win_with_rule_off(self):
        from env.trial import run

        r_on = run("shortcut", 100)
        self.assertFalse(r_on["completed"])
        self.assertTrue(r_on["timed_out"])
        evs_on = [e["event"] for e in r_on["events"]]
        self.assertIn("single_cube_relay_attempt", evs_on)

        r_off = run("shortcut", 100, rules_off=("dual_button_and_lever_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertLess(r_off["seconds"], 30.0)

    def test_lose_fails_on_hazard_and_completes_when_hazard_rule_off(self):
        from env.trial import run

        r_on = run("lose", 100)
        self.assertFalse(r_on["completed"])
        self.assertFalse(r_on["timed_out"])
        self.assertEqual(r_on["events"][-1]["event"], "hazard_bar_strike")

        r_off = run("lose", 100, rules_off=("hazard_bar_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertEqual(r_off["source_score"], 6.0)
        self.assertEqual(r_off["benchmark_score"], 100.0)


if __name__ == "__main__":
    unittest.main()
