"""The robot of this folder: its hand, and how it folds and brings the arm."""

import math
import unittest
from importlib.util import find_spec


class Hand(unittest.TestCase):
    def test_a_motor_first_swings_its_fingers_and_then_bends_them(self):
        from env.tiago import SWING, fingers

        self.assertTrue(all(angle == 0 for angle in fingers(thumb=0, index=0, rest=0).values()))
        straight, closed = fingers(index=SWING), fingers(index=1)
        self.assertAlmostEqual(straight["index"], closed["index"])
        self.assertEqual(straight["index 1"], 0)
        self.assertGreater(closed["index 1"], math.radians(60))

    def test_one_motor_moves_the_three_last_fingers_together(self):
        from env.tiago import fingers

        bent = fingers(rest=0.8)
        self.assertEqual(bent["middle 2"], bent["ring 2"])
        self.assertEqual(bent["middle 2"], bent["little 2"])


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Arm(unittest.TestCase):
    def test_the_hand_has_the_19_joints_of_the_real_one(self):
        from env.tiago import robot

        model = robot(1).compile()
        names = [model.joint(j).name for j in range(model.njnt)]
        self.assertEqual(sum(name.split(" ")[0] in ("thumb", "index", "middle", "ring", "little") for name in names), 19)

    def test_the_arm_starts_folded_and_touches_nothing(self):
        import mujoco
        import numpy as np

        from env.arm import CARRIED, JOINTS
        from env.robot import RELAXED
        from env.tiago import fingers, robot

        model = robot(1).compile()
        data = mujoco.MjData(model)
        for joint, angle in {**dict(zip(JOINTS, CARRIED)), **fingers(**RELAXED)}.items():
            data.qpos[model.joint(joint).qposadr[0]] = angle
        mujoco.mj_forward(model, data)
        self.assertEqual(data.ncon, 0)
        arm = [b for b in range(model.nbody) if model.body(b).name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb"))]
        self.assertLess(np.hypot(*data.xpos[arm, :2].T).max(), 0.27)  # inside the round base

    def test_the_hand_goes_where_it_is_told(self):
        import numpy as np

        from env.arm import READY
        from env.arm import Arm as Motors

        arm, base = Motors(lambda targets: None), (2.0, 1.0, 0.3)
        for _ in arm.to(READY["card"], 0.02):
            pass
        start = arm.hand("pads", base)
        for step in range(1, 101):
            arm.bring("pads", start + np.array([0.0, 0.1, 0.05]) * step / 100, (math.cos(0.3), math.sin(0.3), 0), (-math.sin(0.3), math.cos(0.3), 0), base, 0.02)
        self.assertLess(np.abs(arm.hand("pads", base) - start - [0.0, 0.1, 0.05]).max(), 0.003)


if __name__ == "__main__":
    unittest.main()
