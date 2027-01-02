"""Unit tests for the player-visible VLM / robot-use agent interface in env/agent.py."""

from importlib.util import find_spec
import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game

HAS_MUJOCO = find_spec("mujoco") is not None


class TestPublicAgentObservation(unittest.TestCase):
    def test_tool_schemas_cover_required_portal_actions(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        expected = {
            "observe",
            "drive_to",
            "grasp_cube",
            "place_on_button",
            "cross_hazard_corridor",
            "pull_release_lever",
            "wait_seconds",
        }
        self.assertTrue(expected.issubset(names))

    def test_public_observation_hides_secret_ground_truth_fields(self):
        g = Game()
        g.happen("button_1_pressed", cube="cube_a")
        obs = format_public_observation(
            game=g,
            robot_xy=(-3.5, 1.0),
            robot_yaw=0.12,
            robot_speed=0.0,
            arm_q=[0.0, -0.58, 0.0, -2.42, 0.0, 1.84, -0.785],
            finger_gap=0.08,
            hazard_safe_lamp=False,
        )
        self.assertEqual(obs["hud"]["source_score"], 1.0)
        self.assertTrue(obs["hud"]["button_1_lamp_cyan"])
        self.assertFalse(obs["hud"]["button_2_lamp_cyan"])
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)
        # Ensure zero leaked hidden layout/cube/seed/timetable keys
        flat = str(obs)
        for forbidden in ("cube_a", "cube_b", "init_closed_s", "period_s", "layout", "seed"):
            self.assertNotIn(forbidden, obs)
            self.assertNotIn(forbidden, obs["hud"])
            self.assertNotIn(forbidden, obs["robot"])
        self.assertNotIn("init_closed_s", flat)

    @unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
    def test_agent_interface_observe_and_wait_tool_roundtrip(self):
        from env.agent import PortalChamberAgentInterface

        iface = PortalChamberAgentInterface(seed=100, render_images=False)
        try:
            obs0 = iface.observe()
            self.assertEqual(obs0["hud"]["seconds"], 0.0)
            self.assertEqual(obs0["hud"]["source_score"], 0.0)
            res = iface.call_tool("wait_seconds", duration=0.25)
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["observation"]["hud"]["seconds"], 0.24)
        finally:
            iface.close()


if __name__ == "__main__":
    unittest.main()
