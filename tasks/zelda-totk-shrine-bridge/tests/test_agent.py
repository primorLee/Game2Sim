"""Unit tests for env/agent.py (pure-stdlib schema tests + MuJoCo live observation/tool tests)."""

import base64
import unittest
from importlib.util import find_spec

from env import agent


class AgentSchema(unittest.TestCase):
    def test_instruction_does_not_leak_mechanism_solution(self):
        lower = agent.INSTRUCTION.lower()
        self.assertNotIn("counterweight", lower)
        self.assertNotIn("locking bolt", lower)
        self.assertNotIn("anchor tray", lower)

    def test_tool_schema_contains_core_physical_tools(self):
        names = {t["name"] for t in agent.TOOL_SCHEMA}
        self.assertEqual(names, {"observe", "drive_to", "grasp_at", "place_at", "push_sweep", "wait"})


@unittest.skipUnless(find_spec("mujoco") and find_spec("PIL"), "needs mujoco and pillow")
class AgentLive(unittest.TestCase):
    def test_observe_and_physical_actions_return_images_and_public_hud_only(self):
        env = agent.ShrineAgentEnv(seed=100, main_size=(160, 120), wrist_size=(160, 120))
        try:
            obs = env.observe()
            self.assertIn("hud", obs)
            self.assertIn("main_cam_png_b64", obs)
            self.assertIn("wrist_cam_png_b64", obs)
            # Verify genuine PNG headers whenever an offscreen OpenGL context is available
            if obs["main_cam_png_b64"] is not None:
                self.assertTrue(base64.b64decode(obs["main_cam_png_b64"]).startswith(b"\x89PNG"))
                self.assertTrue(base64.b64decode(obs["wrist_cam_png_b64"]).startswith(b"\x89PNG"))
            # Verify no privileged hidden object coordinates or grip flags are leaked
            hud = obs["hud"]
            for forbidden in ("counterweights", "orbs", "sockets", "held", "seed"):
                self.assertNotIn(forbidden, hud)
            # Execute a real physical wait and small drive step
            res = env.act("wait", seconds=0.5)
            self.assertTrue(res["ok"])
            self.assertGreaterEqual(res["observation"]["hud"]["seconds"], 0.49)
            cur_x, cur_y, cur_yaw = res["observation"]["hud"]["robot_base_pose"]
            res2 = env.act("drive_to", x=cur_x + 0.12, y=cur_y, yaw=cur_yaw)
            self.assertTrue(res2["ok"])
            new_x = res2["observation"]["hud"]["robot_base_pose"][0]
            self.assertGreater(new_x, cur_x + 0.05)
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()
