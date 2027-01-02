"""Pure-stdlib unit tests for the model/VLM public agent interface."""

from __future__ import annotations

import json
import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentInterface(unittest.TestCase):
    def test_tool_schemas_well_formed(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        self.assertEqual(
            names,
            {
                "observe",
                "drive_to",
                "fell_sapling",
                "grasp_log",
                "seat_log",
                "throw_gate_latch",
                "wait_seconds",
            },
        )
        for tool in TOOL_SCHEMAS:
            self.assertIn("description", tool)
            self.assertIn("parameters", tool)

    def test_public_observation_contains_no_hidden_ground_truth(self):
        g = Game()
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.35)
        g.happen("log_seated", bay="bay_0", log="log_0", requires_sapling="sapling_0")
        obs = format_public_observation(
            g,
            robot_xy=(1.85, -2.05),
            robot_yaw=1.57,
            robot_speed=0.0,
            arm_q=[0.0, -0.24, 0.0, -1.96, 0.0, 1.72, -0.785],
            finger_gap=0.08,
            main_b64="AAAA",
            wrist_b64="BBBB",
        )
        self.assertEqual(obs["hud"]["score_pts"], 2.0)
        self.assertEqual(obs["hud"]["target_score_pts"], 8.0)
        self.assertEqual(obs["hud"]["saplings_felled"], 1)
        self.assertEqual(obs["hud"]["logs_seated"], 1)
        self.assertFalse(obs["hud"]["gate_latched"])
        self.assertEqual(obs["main_cam_png_base64"], "AAAA")
        self.assertEqual(obs["wrist_cam_png_base64"], "BBBB")
        serialized = json.dumps(obs).lower()
        for forbidden in ("raider_patrol", "seed", "stealth_side", "pre_stand", "log_info"):
            self.assertNotIn(forbidden, serialized)


if __name__ == "__main__":
    unittest.main()
