"""Pure-stdlib unit tests for `env/agent.py` and `policies/plans.py`."""

from __future__ import annotations

import json
import sys
import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game
from policies import plans


class TestAgentAndPlans(unittest.TestCase):
    def test_tool_schemas_complete(self) -> None:
        names = [t["name"] for t in TOOL_SCHEMAS]
        expected = {
            "observe",
            "drive_to",
            "grasp_object",
            "load_cinderblock_bay",
            "insert_battery",
            "cross_manhack_walkway",
            "pull_sluice_lever",
            "deliver_supply_crate",
            "wait_seconds",
        }
        self.assertEqual(set(names), expected)
        for schema in TOOL_SCHEMAS:
            self.assertTrue(schema["description"])
            self.assertIsInstance(schema["parameters"], dict)

    def test_public_observation_hides_privileged_ground_truth(self) -> None:
        g = Game()
        obs = format_public_observation(
            g,
            robot_xy=(-4.1, -0.4),
            robot_yaw=0.1,
            robot_speed=0.0,
            arm_q=[3.142, -1.15, 1.85, -2.27, -1.57, 0.0],
            finger_gap=0.204,
            manhack_safe_lamp=False,
            hand_q=[0.0] * 16,
        )
        blob = json.dumps(obs)
        for forbidden in ("seed", "period_s", "init_guard_s", "layout", "block_1", "supply_crate", "qpos"):
            # `supply_crate` appears in `instruction` text as English only, never as JSON keys
            if forbidden in ("block_1", "supply_crate"):
                self.assertNotIn(f'"{forbidden}"', blob)
            else:
                self.assertNotIn(forbidden, blob)
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)
        self.assertNotIn("main_cam_png_base64", obs)

    def test_public_observation_optional_camera_images(self) -> None:
        g = Game()
        obs = format_public_observation(
            g,
            robot_xy=(0.0, 0.0),
            robot_yaw=0.0,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.04,
            manhack_safe_lamp=True,
            main_b64="AAAA",
            wrist_b64="BBBB",
            hand_q=[0.0] * 16,
        )
        self.assertEqual(obs["main_cam_png_base64"], "AAAA")
        self.assertEqual(obs["wrist_cam_png_base64"], "BBBB")
        self.assertTrue(obs["hud"]["manhack_transit_lamp_green"])

    def test_agent_import_stays_pure_stdlib(self) -> None:
        self.assertNotIn("env.sim", sys.modules)

    def test_plans_exports_required_policies(self) -> None:
        for fn_name in ("win", "lose", "shortcut", "nothing"):
            self.assertTrue(callable(getattr(plans, fn_name, None)), f"missing plans.{fn_name}")


if __name__ == "__main__":
    unittest.main()
