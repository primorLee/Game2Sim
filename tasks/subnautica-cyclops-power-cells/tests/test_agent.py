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
                "grasp_item",
                "seat_hull_patch",
                "deposit_depleted_cell",
                "seat_charged_cell",
                "flip_propulsion_breaker",
                "wait_seconds",
            },
        )
        for tool in TOOL_SCHEMAS:
            self.assertIn("description", tool)
            self.assertIn("parameters", tool)

    def test_public_observation_contains_no_hidden_ground_truth(self):
        g = Game()
        g.tick(10.0)
        g.happen("hull_breach_sealed", item="hull_patch")
        g.happen("depleted_cell_discharged", cell="depleted_0", origin_bay="bay_0")
        obs = format_public_observation(
            g,
            robot_xy=(2.60, -1.80),
            robot_yaw=-1.57,
            robot_speed=0.0,
            arm_q=[0.0, -0.24, 0.0, -1.96, 0.0, 1.72, -0.785],
            finger_gap=0.08,
            main_b64="AAAA",
            wrist_b64="BBBB",
        )
        self.assertEqual(obs["hud"]["score_pts"], 2.0)
        self.assertEqual(obs["hud"]["target_score_pts"], 8.0)
        self.assertTrue(obs["hud"]["hull_patched"])
        self.assertEqual(obs["hud"]["depleted_discharged"], 1)
        self.assertEqual(obs["hud"]["charged_bays_seated"], 0)
        self.assertFalse(obs["hud"]["breaker_engaged"])
        self.assertEqual(obs["main_cam_png_base64"], "AAAA")
        self.assertEqual(obs["wrist_cam_png_base64"], "BBBB")
        serialized = json.dumps(obs).lower()
        for forbidden in ("arc_patrol", "seed", "bypass_side", "pre_stand", "item_info"):
            self.assertNotIn(forbidden, serialized)


if __name__ == "__main__":
    unittest.main()
