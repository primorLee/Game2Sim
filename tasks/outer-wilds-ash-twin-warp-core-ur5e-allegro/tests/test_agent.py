"""Unit tests for the player-visible VLM / embodied agent interface in env/agent.py."""

from importlib.util import find_spec
import unittest

from env.agent import TOOL_SCHEMAS, format_public_observation
from env.rules import Game

HAS_MUJOCO = find_spec("mujoco") is not None


class TestAshTwinAgentInterface(unittest.TestCase):
    def test_tool_schemas_cover_required_ash_twin_actions(self):
        names = {t["name"] for t in TOOL_SCHEMAS}
        expected = {
            "observe",
            "drive_to",
            "grasp_stone",
            "place_on_socket",
            "pull_orb_lever",
            "grasp_warp_core",
            "cross_thermal_corridor",
            "seat_warp_core",
            "wait_seconds",
        }
        self.assertTrue(expected.issubset(names))

    def test_public_observation_hides_secret_ground_truth_fields(self):
        g = Game()
        g.happen("projection_stone_1_seated", stone="stone_a")
        obs = format_public_observation(
            game=g,
            robot_xy=(-3.5, 0.2),
            robot_yaw=0.05,
            robot_speed=0.0,
            arm_q=[2.381, -2.116, 2.023, 0.093, 0.811, -1.571],
            hand_q=[0.0, 0.05, 0.05, 0.05] * 3 + [1.25, 0.05, 0.05, 0.05],
            thermal_safe_beacon=False,
        )
        self.assertEqual(obs["hud"]["source_score"], 1.0)
        self.assertTrue(obs["hud"]["socket_1_crystal_cyan"])
        self.assertFalse(obs["hud"]["socket_2_crystal_cyan"])
        self.assertFalse(obs["hud"]["thermal_corridor_beacon_safe"])
        self.assertIn("robot", obs)
        self.assertIn("instruction", obs)

        flat = str(obs)
        for forbidden in ("stone_a", "stone_b", "init_closed_s", "period_s", "layout", "seed"):
            self.assertNotIn(forbidden, obs)
            self.assertNotIn(forbidden, obs["hud"])
            self.assertNotIn(forbidden, obs["robot"])
        self.assertNotIn("init_closed_s", flat)
        self.assertNotIn("period_s", flat)

    @unittest.skipUnless(HAS_MUJOCO, "MuJoCo not installed")
    def test_agent_interface_observe_and_wait_tool_roundtrip(self):
        from env.agent import AshTwinAgentInterface

        iface = AshTwinAgentInterface(seed=100, render_images=False)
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
