"""The same wrist alignment and public actions serve all three policies."""

import unittest
from importlib.util import find_spec
from unittest.mock import Mock, call

from policies import plans


@unittest.skipUnless(find_spec("numpy"), "needs NumPy")
class VisualPlans(unittest.TestCase):
    def setUp(self):
        import numpy as np

        self.frame = np.zeros((360, 640, 3), dtype=np.uint8)
        self.frame[220:260, 296:376] = (0, 200, 200)

    def test_wrist_calibration(self):
        for i in range(1, 5):
            self.assertAlmostEqual(plans._wrist_offset(self.frame, i), -0.01)
            self.assertAlmostEqual(plans._wrist_offset(self.frame[:, ::-1], i), 0.01)
        self.frame.fill(0)
        for i in (1, 2):
            with self.assertRaises(ValueError):
                plans._wrist_offset(self.frame, i)

    def test_paired_route_choice_with_public_observations(self):
        import numpy as np

        def actions(plan, audible):
            robot = Mock(spec=["observe", "grasp", "drive", "place", "press", "push"])
            observation = dict(wrist_rgb=self.frame, done=False)
            if audible is not None:
                observation["audio"] = np.array([audible], dtype=float)
            robot.observe.return_value = observation
            plan(robot)
            self.assertEqual(robot.place.call_count, 5)
            self.assertEqual(robot.grasp.call_count, 5)
            self.assertEqual(
                robot.method_calls[-4:],
                [call.drive(0, 4.22), call.press(), call.drive(0, 4.40), call.push()],
            )
            return robot.drive.call_args_list

        for audible, fixed, slot in [
            (True, plans.fixed4, 3.82),
            (False, plans.fixed5, 4.04),
        ]:
            path = actions(plans.vision_baseline, audible)
            self.assertEqual(path, actions(fixed, None))
            self.assertEqual([c for c in path if c.args[0] != 0], [call(-4.6, slot)])
