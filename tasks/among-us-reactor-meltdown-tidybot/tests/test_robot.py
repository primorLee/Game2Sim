"""The robot of this folder: how it folds and brings the arm, and how its base drives."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Arm(unittest.TestCase):
    def test_the_arm_starts_folded_and_touches_nothing(self):
        import mujoco
        import numpy as np

        from env.arm import CARRIED
        from env.tidybot import ARM, robot

        model = robot(1).compile()
        data = mujoco.MjData(model)
        for joint, angle in zip(ARM, CARRIED):
            data.qpos[model.joint(joint).qposadr[0]] = angle
        mujoco.mj_forward(model, data)
        self.assertEqual(data.ncon, 0)
        self.assertLess(np.hypot(*data.xpos[1:, :2].T).max(), 0.24)  # inside the square base

    def test_the_gripper_goes_where_it_is_told(self):
        import numpy as np

        from env.arm import READY
        from env.arm import Arm as Motors

        arm, base = Motors(lambda targets: None), (2.0, 1.0, 0.3)
        for _ in arm.to(READY["buttons"], 0.02):
            pass
        start, along, left = arm.hand("tip", base), (np.cos(0.3), np.sin(0.3), 0), (-np.sin(0.3), np.cos(0.3), 0)
        for step in range(1, 101):
            arm.bring("tip", start + np.array([0.0, 0.1, 0.05]) * step / 100, along, left, base, 0.02)
        self.assertLess(np.abs(arm.hand("tip", base) - start - [0.0, 0.1, 0.05]).max(), 0.003)

    def test_the_base_holds_its_place_against_a_push(self):
        import mujoco

        from env.robot import Robot
        from env.rules import Game
        from env.scene import build, layout

        plan = layout(0)
        model = build(plan)
        data = mujoco.MjData(model)
        red = Robot("red", model, data, plan, Game())
        start = red.pose()
        data.qfrc_applied[model.joint("red joint_x").dofadr[0]] = 10  # N, more than the spring of a scanner
        for _ in range(250):
            red.stop()
            mujoco.mj_step(model, data, 10)
        self.assertLess(abs(red.pose()[0] - start[0]), 0.002)


if __name__ == "__main__":
    unittest.main()
