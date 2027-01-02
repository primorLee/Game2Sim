"""Unit tests for the player-visible VLM / tool-calling agent interface (`env/agent.py`)."""

import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_all_physical_actions(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        self.assertEqual(
            names,
            {"observe", "drive_to", "grasp_egg", "deposit_egg", "press_nest_buzzer", "wait_seconds"},
        )

    def test_public_observation_exposes_only_player_visible_fields(self):
        g = Game()
        g.happen("egg_scored_blue", egg="gold_0", kind="gold")
        obs = format_public_observation(
            g,
            robot_xy=(-2.1, 0.1),
            robot_yaw=0.05,
            robot_speed=0.0,
            arm_q=[3.14, -1.15, 1.85, -2.27, -1.57, 0.0],
            finger_gap=0.204,
            rival_xy=(2.1, -0.2),
            rival_yaw=3.14,
            hand_q=[0.0] * 16,
            main_b64="ZmFrZQ==",
            wrist_b64="d3Jpc3Q=",
        )
        self.assertEqual(obs["hud"]["blue_score"], 5.0)
        self.assertEqual(obs["hud"]["red_score"], 0.0)
        self.assertEqual(obs["hud"]["eggs_remaining"], 8)
        self.assertEqual(len(obs["robot"]["arm_q"]), 6)
        self.assertEqual(len(obs["robot"]["hand_q"]), 16)
        self.assertEqual(obs["visible_rival"]["xy"], [2.1, -0.2])
        self.assertIn("main_cam_png_base64", obs)
        self.assertIn("wrist_cam_png_base64", obs)
        for forbidden in ("seed", "layout", "held_egg", "disqualified_eggs"):
            self.assertNotIn(forbidden, obs)
            self.assertNotIn(forbidden, obs["hud"])
            self.assertNotIn(forbidden, obs["robot"])


if __name__ == "__main__":
    unittest.main()
