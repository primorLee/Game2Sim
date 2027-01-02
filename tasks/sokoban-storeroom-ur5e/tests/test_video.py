"""When a video cuts to the end, and when it says that the storeroom is shut."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "needs numpy")
class Ending(unittest.TestCase):
    STOP, TIME = {"t": 10.0, "event": "the plan stops"}, {"t": 30.0, "event": "stopped"}
    FIRST = {"t": 5.0, "event": "stored", "crate": 0, "place": 0}

    def ending(self, events, moves_until=10.0):
        import numpy as np

        from tools.video import ending

        t = np.arange(0.05, 30.0, 0.05)
        return ending(np.c_[t, np.minimum(t, moves_until)], events)

    def test_a_plan_that_stops_with_a_crate_in_the_doorway(self):
        self.assertEqual(self.ending([self.FIRST, self.STOP, self.TIME]), (10.0, True))

    def test_a_plan_that_stops_with_a_free_doorway(self):
        self.assertEqual(self.ending([self.STOP, self.TIME]), (10.0, False))
        self.assertEqual(self.ending([{**self.FIRST, "place": 1}, self.STOP, self.TIME]), (10.0, False))
        self.assertEqual(self.ending([self.FIRST, {**self.FIRST, "t": 7.0, "event": "left its place"}, self.STOP, self.TIME]), (10.0, False))

    def test_a_model_that_goes_on_after_a_failed_call_is_shown_to_the_end(self):
        self.assertEqual(self.ending([self.STOP], moves_until=25.0), (None, False))
        self.assertEqual(self.ending([self.STOP, {"t": 20.0, "event": "pushed"}]), (None, False))

    def test_a_crate_that_comes_to_rest_just_after_the_stop_counts(self):
        self.assertEqual(self.ending([self.STOP, {**self.FIRST, "t": 10.4}, self.TIME]), (10.0, True))
        self.assertEqual(self.ending([self.STOP, {**self.FIRST, "t": 10.4}, {"t": 10.4, "event": "completed"}]), (None, False))

    def test_a_trial_without_a_stop(self):
        self.assertEqual(self.ending([self.FIRST, {"t": 30.0, "event": "completed"}]), (None, False))


if __name__ == "__main__":
    unittest.main()
