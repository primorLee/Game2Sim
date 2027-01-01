"""Pure detector tests. No simulator or third-party package is needed."""
import unittest

from env.detect import Dwell, Impact, Latch, clear_of_hand, inside_disk, resting, upright


class Detectors(unittest.TestCase):
    def test_latch_fires_once_and_rearms(self):
        latch = Latch(0.085, 0.070, "locked")
        values = [0.02, 0.08, 0.085, 0.09, 0.10, 0.075, 0.069, 0.09]
        self.assertEqual([latch.update(v) for v in values], [None, None, "locked", None, None, None, None, "locked"])

    def test_dwell_needs_continuous_time(self):
        dwell = Dwell(0.3, 100)
        found = [dwell.update(i < 25) for i in range(60)]
        self.assertFalse(any(found))  # 25 ticks = 0.25 s, then the streak resets
        found = [dwell.update(True) for _ in range(30)]
        self.assertEqual(sum(found), 1)
        self.assertTrue(found[-1])

    def test_impact_is_one_new_touch_after_a_quiet_interval(self):
        impact = Impact(least=0.45, forget_s=0.12, hz=100)
        self.assertEqual(impact.update(True, 1.0), 1.0)
        self.assertIsNone(impact.update(True, 1.4), "still the same contact")
        for _ in range(12):
            self.assertIsNone(impact.update(False))
        self.assertEqual(impact.update(True, .8), .8)
        self.assertIsNone(impact.update(True, 0.2), "too slow for a new impact")

    def test_short_bounce_does_not_create_a_new_impact(self):
        impact = Impact(least=0.45, forget_s=0.12, hz=100)
        self.assertEqual(impact.update(True, 1.0), 1.0)
        for _ in range(5):
            impact.update(False)
        self.assertIsNone(impact.update(True, 1.1))

    def test_disk_boundary_is_inclusive(self):
        self.assertTrue(inside_disk((3, 4), (0, 0), 5))
        self.assertFalse(inside_disk((3, 4), (0, 0), 4.99))

    def test_upright_and_resting(self):
        self.assertTrue(upright((0, 0, 1)))
        self.assertFalse(upright((.8, 0, .6)))
        self.assertTrue(resting((.01, 0, -.02), (.05, 0, .1)))
        self.assertFalse(resting((.05, 0, 0), (0, 0, 0)))
        self.assertFalse(resting((0, 0, 0), (0, 0, .5)))

    def test_clear_of_hand(self):
        self.assertTrue(clear_of_hand([]))
        self.assertTrue(clear_of_hand([1, 2], minimum=3))
        self.assertFalse(clear_of_hand([1, 2, 3], minimum=3))


if __name__ == "__main__":
    unittest.main()
