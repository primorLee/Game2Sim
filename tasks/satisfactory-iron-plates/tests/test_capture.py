import unittest

from env.capture import select
from env.kit import HEIGHT, QUALITY, SPP, TOTAL, WIDTH


class CaptureTests(unittest.TestCase):
    def test_quality(self):
        self.assertEqual(QUALITY["rendermode"], "PathTracing")
        self.assertEqual((WIDTH, HEIGHT), (3840, 2160))
        self.assertEqual((SPP, TOTAL), (32, 4096))

    def test_require_real_lift(self):
        rock = "/World/Rock0"
        f = {
            "action": "carry 0",
            "bodies": {rock: [0.35, -0.08, 0.14]},
            "held": [],
            "panel": {"plates": 4},
        }
        with self.assertRaises(ValueError):
            select([f])
        f["held"] = [rock]
        f["bodies"][rock][2] = 0.025
        with self.assertRaises(ValueError):
            select([f])
        f["bodies"][rock][2] = 0.14
        f["panel"]["plates"] = 0
        with self.assertRaises(ValueError):
            select([f])
        frames = [
            dict(f, action="settle"),
            f,
            dict(f, action="idle", panel={"plates": 4}),
        ]
        choices = select(frames)
        self.assertEqual({choices[k] for k in ("work", "sensor", "wrist")}, {1})
        self.assertEqual(choices["output"], 2)
