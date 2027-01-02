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
            {"observe", "drive_to", "open_cottage_door", "grasp_supply", "pack_supply", "wait_seconds"},
        )

    def test_public_observation_contains_only_player_visible_state(self):
        g = Game()
        g.happen("cottage_door_opened", door="door_1", angle_rad=1.25)
        g.happen("supply_packed", supply="food_1")
        obs = format_public_observation(
            g,
            robot_xy=(-4.1, -3.2),
            robot_yaw=0.5,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.20,
            hand_q=[0.0] * 16,
        )
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)
        self.assertEqual(obs["hud"]["supplies_packed"], 1)
        self.assertEqual(obs["hud"]["doors_opened"], 1)
        self.assertEqual(obs["hud"]["survival_score"], 25.0)
        # Verify zero hidden ground-truth leaks
        flat = str(obs)
        for forbidden in ("patrol_phase", "waypoints", "seed", "held_supply", "occluder"):
            self.assertNotIn(forbidden, flat)

    def test_public_observation_attaches_optional_camera_pngs(self):
        g = Game()
        obs = format_public_observation(
            g,
            robot_xy=(-4.0, -3.3),
            robot_yaw=0.2,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.20,
            hand_q=[0.0] * 16,
            main_b64="MAIN_B64",
            wrist_b64="WRIST_B64",
        )
        self.assertEqual(obs["main_cam_png_base64"], "MAIN_B64")
        self.assertEqual(obs["wrist_cam_png_base64"], "WRIST_B64")
        self.assertIn("Extraction Stash Crate", obs["instruction"])


if __name__ == "__main__":
    unittest.main()
