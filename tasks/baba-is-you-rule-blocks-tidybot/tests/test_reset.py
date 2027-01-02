"""MuJoCo 4.2.0 physics integration tests for Baba Is You: Physical Rule-Block Chamber.

Automatically skipped when MuJoCo is not installed (`python3 -S`), and executed
in full inside the MuJoCo runtime environment.
"""

from __future__ import annotations

from importlib.util import find_spec
import math
import unittest

HAS_MUJOCO = find_spec("mujoco") is not None


@unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
class TestBabaChamberPhysics(unittest.TestCase):
    def test_reset_determinism_and_seed_diversity(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import BabaRuleChamberEnv

        e1 = BabaRuleChamberEnv(make_layout(100), Game())
        e2 = BabaRuleChamberEnv(make_layout(100), Game())
        e3 = BabaRuleChamberEnv(make_layout(101), Game())
        try:
            self.assertEqual(e1.start_state, e2.start_state)
            self.assertNotEqual(e1.start_state, e3.start_state)
            # Slot 1 starts compressed by heavy 2.00 kg STOP block (~25 mm)
            self.assertGreaterEqual(e1.slot_depression_m("slot_wall"), 0.020)
            # Slots 2 and 3 start unloaded (~0 mm)
            self.assertLess(e1.slot_depression_m("slot_door"), 0.002)
            self.assertLess(e1.slot_depression_m("slot_flag"), 0.002)
            self.assertTrue(e1.game.wall_is_stop)
            self.assertFalse(e1.game.barrier_wall_open)
            self.assertFalse(e1.game.vault_door_open)
        finally:
            e1.close()
            e2.close()
            e3.close()

    def test_idle_stability_60s_zero_drift(self):
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import BabaRuleChamberEnv

        env = BabaRuleChamberEnv(make_layout(100), Game())
        try:
            p0 = {name: env.obj_pos(name).copy() for name in env.obj_info}
            s0 = {s: env.slot_depression_m(s) for s in ("slot_wall", "slot_door", "slot_flag")}
            env.wait_seconds(60.0, label="idle_stability")
            self.assertFalse(env.game.over)
            self.assertTrue(env.game.wall_is_stop)
            self.assertEqual(env.game.source_score, 0.0)
            for name, pos0 in p0.items():
                self.assertLess(float(math.dist(pos0, env.obj_pos(name))), 0.005, f"{name} drifted")
            for s, d0 in s0.items():
                self.assertLess(abs(env.slot_depression_m(s) - d0), 0.002, f"{s} drifted")
        finally:
            env.close()

    def test_spring_mass_threshold_baba_token_cannot_trigger_rule_slot(self):
        """Real 780 N/m spring physics: 1.20 kg Baba Token settles < 18 mm (~14.9 mm) and cannot
        latch DOOR IS [slot], whereas 2.00 kg Word Block compresses >= 20 mm (~25.0 mm)."""
        import mujoco
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import BabaRuleChamberEnv

        layout = make_layout(100)
        env = BabaRuleChamberEnv(layout, Game())
        try:
            sx, sy = layout["slots"]["slot_door"]["pos"]
            adr = env.obj_info["baba_token"]["qadr"]
            env.data.qpos[adr : adr + 3] = [sx, sy, 0.085]
            env.data.qpos[adr + 3 : adr + 7] = [1.0, 0.0, 0.0, 0.0]
            env.data.qvel[:] = 0.0
            mujoco.mj_forward(env.model, env.data)
            env.wait_seconds(1.5, label="baba_mass_check")
            dep_baba = env.slot_depression_m("slot_door")
            self.assertGreater(dep_baba, 0.010)
            self.assertLess(dep_baba, 0.0175)
            self.assertFalse(env.game.door_is_open)
            self.assertFalse(env.game.vault_door_open)
        finally:
            env.close()

    def test_lifting_stop_opens_brick_barrier_and_removing_open_recloses_vault(self):
        """Pure-contact Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) manipulation breaks
        WALL IS STOP -> Brick Barrier slides open, forms DOOR IS OPEN -> Vault Door slides open,
        and lifting OPEN back off re-closes Vault Door."""
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import BabaRuleChamberEnv

        env = BabaRuleChamberEnv(make_layout(100), Game())
        try:
            # Lift STOP off Slot 1 and park it aside -> Brick Barrier physically retracts
            self.assertTrue(env.grasp_object("block_stop"))
            self.assertTrue(env.place_on_stop_park())
            self.assertTrue(env.wait_for_barrier_open(3.0))
            self.assertFalse(env.game.wall_is_stop)
            self.assertTrue(env.game.barrier_wall_open)
            self.assertLess(env.slot_depression_m("slot_wall"), 0.005)
            self.assertGreater(float(env.data.qpos[env.barrier_n_qadr]), 0.72)

            # Carry OPEN into Slot 2 -> Locked Vault Door physically slides open
            self.assertTrue(env.grasp_object("block_open"))
            self.assertTrue(env.place_in_rule_slot("slot_door"))
            self.assertTrue(env.wait_for_vault_open(3.0))
            self.assertTrue(env.game.door_is_open)
            self.assertTrue(env.game.vault_door_open)
            self.assertGreaterEqual(env.slot_depression_m("slot_door"), 0.020)
            self.assertGreater(float(env.data.qpos[env.vault_n_qadr]), 0.72)

            # Lifting OPEN back off Slot 2 releases spring and physically re-closes Vault Door!
            self.assertTrue(env.grasp_object("block_open"))
            env.wait_seconds(2.2, label="vault_reclose_check")
            self.assertFalse(env.game.door_is_open)
            self.assertFalse(env.game.vault_door_open)
            self.assertLess(env.slot_depression_m("slot_door"), 0.005)
            self.assertLess(float(env.data.qpos[env.vault_n_qadr]), 0.15)
        finally:
            env.close()

    def test_shortcut_blocked_when_rules_on_and_fast_when_rule_logic_off(self):
        from env.trial import run

        r_on = run("shortcut", 100)
        self.assertFalse(r_on["completed"])
        self.assertTrue(r_on["timed_out"])
        evs = [e["event"] for e in r_on["events"]]
        self.assertIn("unpowered_flag_delivery_attempt", evs)

        r_off = run("shortcut", 100, rules_off=("rule_logic_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertLess(r_off["seconds"], 20.0)

    def test_lose_hits_skull_when_enforced_and_completes_when_skull_rule_off(self):
        from env.trial import run

        r_on = run("lose", 100)
        self.assertFalse(r_on["completed"])
        self.assertFalse(r_on["timed_out"])
        self.assertEqual(r_on["events"][-1]["event"], "skull_defeat_contact")

        r_off = run("lose", 100, rules_off=("skull_defeat_enforcement",))
        self.assertTrue(r_off["completed"])
        self.assertEqual(r_off["source_score"], 6.0)
        self.assertEqual(r_off["benchmark_score"], 100.0)

    def test_nothing_baseline_scores_zero_and_times_out(self):
        from env.trial import run

        r = run("nothing", 100)
        self.assertFalse(r["completed"])
        self.assertTrue(r["timed_out"])
        self.assertEqual(r["source_score"], 0.0)
        self.assertEqual(r["benchmark_score"], 0.0)
        self.assertEqual(r["events"][-1]["event"], "chamber_time_expired")


if __name__ == "__main__":
    unittest.main()
