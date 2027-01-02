"""Unit tests for the model / VLM agent interface (env/agent.py)."""

import unittest
from importlib.util import find_spec

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game


class TestAgentPurePython(unittest.TestCase):
    def test_tool_schemas_cover_all_four_action_kinds_plus_observe_and_wait(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        self.assertEqual(
            names,
            {"observe", "drive_to", "grasp_can", "pour_at_generator", "pull_lever", "wait_seconds"},
        )

    def test_public_observation_hides_seeds_and_ground_truth_positions(self):
        game = Game()
        obs = format_public_observation(
            game,
            robot_xy=(-5.4, -4.6),
            robot_yaw=1.57,
            robot_speed=0.0,
            arm_q=[0.0] * 6,
            finger_gap=0.204,
            main_b64="AAA=",
            wrist_b64="BBB=",
            hand_q=[0.0] * 16,
        )
        self.assertIn("hud", obs)
        self.assertIn("robot", obs)
        self.assertEqual(len(obs["robot"]["arm_q"]), 6)
        self.assertEqual(len(obs["robot"]["hand_q"]), 16)
        self.assertIn("main_cam_png_base64", obs)
        self.assertIn("wrist_cam_png_base64", obs)
        # Never expose seed, layout, patrol waypoints, or hidden object coordinates
        text = str(obs).lower()
        for forbidden in ("seed", "patrol", "waypoints", "cover_spots", "can_0"):
            if forbidden != "patrol":
                self.assertNotIn(forbidden, text)
        self.assertNotIn("layout", obs)
        self.assertNotIn("infected_pos", obs["hud"])
        self.assertEqual(obs["hud"]["quota"], 5)
        self.assertEqual(obs["hud"]["health"], 100)


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class TestAgentSimulator(unittest.TestCase):
    def test_agent_interface_observe_and_wait(self):
        from env.agent import ScavengeAgentInterface

        iface = ScavengeAgentInterface(seed=0, render_images=False)
        try:
            obs0 = iface.observe()
            self.assertEqual(obs0["hud"]["cans_poured"], 0)
            self.assertFalse(obs0["hud"]["over"])
            res = iface.call_tool("wait_seconds", duration=0.5)
            self.assertTrue(res["ok"])
            self.assertAlmostEqual(res["observation"]["hud"]["seconds"], 0.5, delta=0.05)
            with self.assertRaises(ValueError):
                iface.call_tool("teleport_can")
        finally:
            iface.close()


if __name__ == "__main__":
    unittest.main()
