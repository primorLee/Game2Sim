"""Pure-Python unit tests for strictly player-visible agent interface (env/agent.py)."""

from __future__ import annotations

import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_distinct_physical_actions(self) -> None:
        names = {t["name"] for t in TOOL_SCHEMAS}
        for req in ("observe", "drive_to", "extract_aquarq", "deposit_aquarq", "press_launch_button", "wait_seconds"):
            self.assertIn(req, names)

    def test_public_observation_contains_no_hidden_cheat_fields(self) -> None:
        g = Game()
        g.happen("aquarq_extracted", aquarq="aquarq_0")
        obs = format_public_observation(
            g,
            robot_xy=(0.1, -4.1),
            robot_yaw=1.57,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.204,
            glyphid_state={"xy": (0.2, 2.0), "yaw": 3.14, "speed_mps": 0.70, "patrol_active": True},
            hand_q=[0.0] * 16,
        )
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertIn("visible_glyphid", obs)
        self.assertEqual(obs["hud"]["aquarqs_extracted"], 1)
        self.assertEqual(obs["hud"]["aquarqs_deposited"], 0)
        self.assertFalse(obs["hud"]["launch_button_armed"])
        self.assertEqual(len(obs["robot"]["arm_q"]), 6)
        self.assertEqual(len(obs["robot"]["hand_q"]), 16)
        # Verify zero hidden seed or internal contact flags leak into top-level or nested keys
        flat_keys = set(obs.keys()) | set(obs["hud"].keys()) | set(obs["robot"].keys()) | set(obs["visible_glyphid"].keys())
        for forbidden in ("seed", "held_aquarq", "grasp_contact", "aquarq_positions", "occluders", "layout"):
            self.assertNotIn(forbidden, flat_keys)


if __name__ == "__main__":
    unittest.main()
