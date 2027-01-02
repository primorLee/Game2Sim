"""Unit tests for the player-visible agent interface in `env/agent.py`."""

from __future__ import annotations

from importlib.util import find_spec
import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game

HAS_MUJOCO = find_spec("mujoco") is not None


class TestBabaAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_all_baba_chamber_skills(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        expected = {
            "observe",
            "drive_to",
            "grasp_object",
            "place_in_rule_slot",
            "place_on_stop_park",
            "place_on_flag_pad",
            "cross_skull_aisle",
            "wait_seconds",
        }
        self.assertTrue(expected.issubset(names))

    def test_public_observation_hides_secret_ground_truth_state(self):
        g = Game()
        g.happen("slot_wall_released", block="block_stop")
        obs = format_public_observation(
            game=g,
            robot_xy=(-0.6, -0.45),
            robot_yaw=0.05,
            robot_speed=0.0,
            arm_q=[3.142, -1.15, 1.85, -2.27, -1.57, 0.0],
            finger_gap=0.20,
            skull_safe_lamp=False,
            hand_q=[0.0] * 16,
        )
        self.assertEqual(obs["hud"]["source_score"], 1.0)
        self.assertFalse(obs["hud"]["wall_is_stop_active"])
        self.assertFalse(obs["hud"]["door_is_open_active"])
        self.assertFalse(obs["hud"]["flag_is_win_active"])
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)

        flat = str(obs)
        for forbidden in ("init_block_s", "period_s", "layout", "seed", "block_win_pos", "skull_target_y"):
            self.assertNotIn(forbidden, obs)
            self.assertNotIn(forbidden, obs["hud"])
            self.assertNotIn(forbidden, obs["robot"])
            self.assertNotIn(forbidden, flat)

    @unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
    def test_agent_interface_observe_and_wait_roundtrip(self):
        from env.agent import BabaChamberAgentInterface

        iface = BabaChamberAgentInterface(seed=100, render_images=False)
        try:
            obs0 = iface.observe()
            self.assertEqual(obs0["hud"]["seconds"], 0.0)
            self.assertTrue(obs0["hud"]["wall_is_stop_active"])
            res = iface.call_tool("wait_seconds", duration=0.25)
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["observation"]["hud"]["seconds"], 0.24)
        finally:
            iface.close()


if __name__ == "__main__":
    unittest.main()
