"""The head camera may be off centre after a long drive."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "requires the image array library")
class MobileCamera(unittest.TestCase):
    def test_partial_blue_lamp_does_not_flicker_into_a_valid_report(self):
        import numpy as np
        from env.read_panel import ObscuredPanel, read_light

        for count in (39, 40, 41, 42, 43):
            image = np.zeros((480, 480, 3), np.uint8)
            patch = np.zeros((169, 3), np.uint8)
            patch[:count, 2] = 200
            image[257:270, 323:336] = patch.reshape(13, 13, 3)
            with self.assertRaises(ObscuredPanel):
                read_light(image, True)
            patch[:120, 2] = 200
            image[257:270, 323:336] = patch.reshape(13, 13, 3)
            self.assertEqual(read_light(image, True), "blue")


@unittest.skipUnless(
    all(find_spec(x) for x in ("numpy", "mujoco", "PIL")), "install pinned simulator"
)
class HumanoidDwell(unittest.TestCase):
    def test_reject_flash_keep_stable_sweep(self):
        import numpy as np
        from env.relay import decode_track, SignalError

        path = np.array(
            [
                [0, 0],
                [0, -3],
                [3, -28],
                [17, -63],
                [19, -49],
                [19, -48],
                [19, -49],
                [19, -48],
                [20, -49],
                [19, -50],
                [18, -57],
                [7, -42],
                [1, -12],
                [0, 0],
            ],
            float,
        )
        rng = np.random.default_rng(233)
        for _ in range(30):
            self.assertEqual(decode_track(path + rng.uniform(-1, 1, path.shape)), "down")
        with self.assertRaises(SignalError):
            decode_track(np.array([[0, 0]] * 4 + [[0, 68]] + [[0, 0]] * 5))

@unittest.skipUnless(find_spec("numpy"), "requires the image array library")
class PanelReference(unittest.TestCase):
    def test_wheel_slip_can_be_estimated_without_the_lamp(self):
        import numpy as np
        from env.read_panel import bearing
        image = np.zeros((480, 480, 3), np.uint8)
        self.assertIsNone(bearing(image))
        for y, x in [(200,122), (214,124), (228,126), (244,128)]:
            image[y-2:y+2, x-3:x+4] = (22,205,135)
        self.assertEqual(bearing(image), 75)
        image[240:250] = 0
        self.assertIsNone(bearing(image))

    def test_rim_can_be_found_if_only_the_rim_is_visible(self):
        import numpy as np
        from pathlib import Path
        from PIL import Image
        from env.read_panel import bearing
        image = np.zeros((480,480,3),np.uint8)
        with Image.open(Path(__file__).parents[1]/"env/decor/bezel.png") as tile:
            image[213:282,332:378] = np.asarray(tile)
        self.assertLessEqual(abs(bearing(image) - 70), 2)
