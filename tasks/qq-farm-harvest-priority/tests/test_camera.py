import unittest
from importlib.util import find_spec
from unittest.mock import Mock

from policies.plans import CENTRES, camera, camera_order


@unittest.skipUnless(find_spec("numpy"), "needs NumPy")
class Camera(unittest.TestCase):
    def setUp(self):
        import numpy as np

        self.image = np.zeros((360, 640, 3), dtype=np.uint8)
        for i, (x, y) in enumerate(CENTRES):
            self.image[y - 4 : y + 4, x - 4 : x + 4] = (
                190,
                20 if i in (1, 4) else 120,
                10,
            )

    def test_no_price_sensor(self):
        robot = Mock(spec=["observe", "dock", "pick", "deposit"])
        robot.observe.return_value = {"rgb": self.image}
        camera(robot)
        robot.observe.assert_called_once_with()
        self.assertEqual(
            [c.args[0] for c in robot.dock.call_args_list], [1, 4, 0, 2, 3]
        )
        self.assertEqual(robot.deposit.call_count, 5)

    def test_occluded_crop_stops_before_motion(self):
        x, y = CENTRES[-1]
        self.image[y - 5 : y + 6, x - 6 : x + 7] = 0
        robot = Mock(spec=["observe", "dock"])
        robot.observe.return_value = {"rgb": self.image}
        camera(robot)
        robot.dock.assert_not_called()

    def test_bad_shape_conflicting_colour_and_impossible_count(self):
        self.assertIsNone(camera_order(self.image[::2]))
        x, y = CENTRES[0]
        self.image[y - 4 : y, x - 4 : x + 4] = (190, 20, 10)
        self.assertIsNone(camera_order(self.image))
        self.image[y : y + 4, x - 4 : x + 4] = (190, 20, 10)
        self.assertIsNone(camera_order(self.image))
