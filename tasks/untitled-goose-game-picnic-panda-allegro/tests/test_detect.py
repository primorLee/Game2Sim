"""Pure-Python detector tests for Untitled Goose Game picnic."""

import unittest

from env.detect import CrossingTracker, Held, seen
from env.gardener import GardenerFSM


class Detectors(unittest.TestCase):
    def test_seen_respects_range_fov_and_occlusion(self):
        self.assertTrue(seen((0, 0, 0.5), (1, 0, 0), (1.5, 0, 0.5), 2.8, 58.0, blocked=False))
        self.assertFalse(seen((0, 0, 0.5), (1, 0, 0), (1.5, 0, 0.5), 2.8, 58.0, blocked=True))
        self.assertFalse(seen((0, 0, 0.5), (1, 0, 0), (-1.0, 0, 0.5), 2.8, 58.0, blocked=False))
        self.assertFalse(seen((0, 0, 0.5), (1, 0, 0), (3.5, 0, 0.5), 2.8, 58.0, blocked=False))

    def test_crossing_tracker_separates_gate_and_hedge(self):
        tr = CrossingTracker(divider_x=0.40, gate_half_y=0.46)
        self.assertIsNone(tr.step(0.20, 0.0, True))
        self.assertEqual(tr.step(0.55, 0.0, True), "gate_pass")

        tr2 = CrossingTracker(divider_x=0.40, gate_half_y=0.46)
        self.assertIsNone(tr2.step(0.20, 0.85, True))
        self.assertEqual(tr2.step(0.55, 0.85, True), "over_hedge_pass")

        tr3 = CrossingTracker(divider_x=0.40, gate_half_y=0.46)
        self.assertIsNone(tr3.step(0.20, 0.0, False))
        self.assertEqual(tr3.step(0.55, 0.0, False), "over_hedge_pass")

    def test_gardener_fsm_lure_turns_away_and_expires(self):
        fsm = GardenerFSM(-1.02, 0.60, (-1.58, -1.12), distract_s=10.0)
        fsm.lure()
        self.assertEqual(fsm.state, "distracted")
        for _ in range(80):
            fsm.step(0.1)
        self.assertLess(fsm.y, -0.8)
        self.assertLess(fsm.yaw, -1.5)
        for _ in range(30):
            fsm.step(0.1)
        self.assertEqual(fsm.state, "patrol")

    def test_held_debounce(self):
        h = Held(start_s=0.2)
        self.assertIsNone(h.step(0.1, True))
        self.assertEqual(h.step(0.1, True), "began")


if __name__ == "__main__":
    unittest.main()
