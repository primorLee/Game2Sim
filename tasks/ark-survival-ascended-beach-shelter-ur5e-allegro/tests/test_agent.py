"""Pure-stdlib unit tests for public model/VLM agent interface (zero hidden leakage)."""

from __future__ import annotations

import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_all_physical_actions(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        self.assertEqual(
            names,
            {"observe", "drive_to", "grasp_material", "seat_panel", "ignite_campfire", "throw_shelter_latch", "wait_seconds"},
        )

    def test_public_observation_contains_hud_and_proprioception_only(self):
        g = Game()
        obs = format_public_observation(
            g,
            robot_xy=(1.2, -2.1),
            robot_yaw=1.57,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.20,
            main_b64="AAAA",
            wrist_b64="BBBB",
        )
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)
        self.assertEqual(obs["hud"]["max_score_xp"], 800.0)
        self.assertEqual(obs["hud"]["slots_total"], 5)
        self.assertFalse(obs["hud"]["campfire_ignited"])
        self.assertFalse(obs["hud"]["shelter_latched"])
        self.assertEqual(obs["main_cam_png_base64"], "AAAA")
        self.assertEqual(obs["wrist_cam_png_base64"], "BBBB")

        # Never leak hidden ground-truth coordinates, seeds, or patrol schedules
        text = str(obs).lower()
        for forbidden in ("dino_patrol", "patrol_x", "phase", "layout", "seed", "ridge_pos", "amp_x", "dino_xy"):
            self.assertNotIn(forbidden, text)


if __name__ == "__main__":
    unittest.main()
