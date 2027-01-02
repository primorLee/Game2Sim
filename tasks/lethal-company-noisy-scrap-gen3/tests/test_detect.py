import unittest

from env.detect import Held, resting


class Detections(unittest.TestCase):
    def test_sliding_gripped_or_unsupported_is_not_delivered(self):
        self.assertTrue(resting(True, False, 0, 0))
        for inputs in [
            (False, False, 0, 0),
            (True, True, 0, 0),
            (True, False, 0.03, 0),
            (True, False, 0, 0.2),
            (True, False, float("nan"), 0),
        ]:
            self.assertFalse(resting(*inputs))

    def test_dwell_and_removal(self):
        state = Held(0.25)
        # A single bad sample at 248 ms restarts the whole interval.
        for t in (0.0, 0.002, 0.246):
            self.assertIsNone(state.step(t, True))
        self.assertIsNone(state.step(0.248, False))
        for t in (0.250, 0.252, 0.498):
            self.assertIsNone(state.step(t, True))
        self.assertEqual(state.step(0.500, True), "began")
        self.assertIsNone(state.step(0.502, True))
        self.assertEqual(state.step(0.504, False), "ended")
        self.assertIsNone(state.step(0.506, False))

    def test_rattle_requires_40_ms_from_first_sample_in_both_directions(self):
        state = Held(0.04, 0.04)
        for start, value, event in [(1.0, True, "began"), (2.0, False, "ended")]:
            for j in range(20):
                self.assertIsNone(state.step(start + 0.002 * j, value))
            self.assertEqual(state.step(start + 0.040, value), event)
            self.assertEqual(state.on, value)

    def test_brief_release_does_not_cancel_or_shorten_next_dwell(self):
        state = Held(0.0, 0.04)
        self.assertEqual(state.step(0.0, True), "began")
        self.assertIsNone(state.step(0.002, False))
        self.assertIsNone(state.step(0.040, True))
        self.assertIsNone(state.step(0.042, False))
        self.assertIsNone(state.step(0.080, False))
        self.assertEqual(state.step(0.082, False), "ended")
