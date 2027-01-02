"""Unit tests for env/agent.py public observation & tool schema (pure stdlib)."""

from __future__ import annotations

import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_all_physical_actions(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        self.assertEqual(
            names,
            {
                "observe",
                "drive_to",
                "grasp_timber",
                "insert_timber",
                "pull_craft_lever",
                "hang_door",
                "close_door",
                "wait_seconds",
            },
        )
        for schema in TOOL_SCHEMAS:
            self.assertIn("description", schema)
            self.assertIn("parameters", schema)

    def test_public_observation_hides_ground_truth_and_seed(self):
        g = Game()
        obs = format_public_observation(
            g,
            robot_xy=(-2.5, -2.6),
            robot_yaw=0.8,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.204,
            hand_q=[0.0] * 16,
            main_b64="AAAA",
            wrist_b64="BBBB",
        )
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)
        self.assertEqual(obs["hud"]["walls_total"], 4)
        self.assertEqual(obs["hud"]["logs_remaining_budget"], 6)
        self.assertFalse(obs["hud"]["door_crafted"])
        # Ensure zero leaked hidden state keys
        text = str(obs)
        self.assertNotIn("seed", text)
        self.assertNotIn("log_0", text)
        self.assertNotIn("reserve_0", text)


if __name__ == "__main__":
    unittest.main()
