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
            {"observe", "drive_to", "throw_chute_lever", "grasp_candy", "deposit_candy", "wait_seconds"},
        )
        for tool in TOOL_SCHEMAS:
            self.assertIn("description", tool)
            self.assertIn("parameters", tool)

    def test_public_observation_contains_no_hidden_ground_truth(self):
        g = Game()
        g.happen("trapdoor_lever_pulled", angle_rad=1.0)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        obs = format_public_observation(
            g,
            robot_xy=(1.25, -2.10),
            robot_yaw=1.57,
            robot_speed=0.0,
            arm_q=[2.31, -2.18, 2.05, 3.26, -0.74, 1.571],
            finger_gap=0.2044,
            main_b64="AAAA",
            wrist_b64="BBBB",
            hand_q=[0.0, 0.05, 0.05, 0.05] * 3 + [1.25, 0.05, 0.05, 0.05],
        )
        self.assertEqual(len(obs["robot"]["arm_q"]), 6)
        self.assertEqual(len(obs["robot"]["hand_q"]), 16)
        self.assertEqual(obs["hud"]["score_pts"], 3.0)
        self.assertEqual(obs["hud"]["target_score_pts"], 7.0)
        self.assertTrue(obs["hud"]["trapdoor_open"])
        self.assertEqual(obs["main_cam_png_base64"], "AAAA")
        self.assertEqual(obs["wrist_cam_png_base64"], "BBBB")
        serialized = json.dumps(obs).lower()
        for forbidden in ("rival_patrol", "seed", "bypass_side", "drop_slots", "candy_info"):
            self.assertNotIn(forbidden, serialized)


if __name__ == "__main__":
    unittest.main()
