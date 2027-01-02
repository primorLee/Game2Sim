"""Pure-Python detector tests, including patty cooking and burger stack order."""

import unittest

from env.detect import Coverage, Held, Hits, PattyCookTracker, Strikes, check_tray_stack, inside, seen

G = 9.81


class Detectors(unittest.TestCase):
    def test_passing_through_is_not_placed(self):
        placed = Held(start_s=0.5)
        self.assertEqual([placed.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(placed.step(0.1, False))
        self.assertEqual([placed.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])

    def drop(self, height, step_s, **more):
        hits, speed, found = Hits(step_s, least=0.5, **more), 0.0, []
        while speed**2 / (2 * G) < height:
            found.append(hits.step((0, 0, -speed), False))
            speed += G * step_s
        for _ in range(round(0.2 / step_s)):
            found.append(hits.step((0, 0, 0), True))
        return [hit for hit in found if hit]

    def test_a_fall_is_one_hit_of_the_right_size(self):
        for step_s in (0.002, 0.005, 0.01):
            hits = self.drop(0.5, step_s)
            self.assertEqual(len(hits), 1)
            self.assertAlmostEqual(hits[0], (2 * G * 0.5) ** 0.5, delta=2 * G * step_s)

    def test_falling_and_lying_still_are_no_hits(self):
        hits = Hits(0.005, least=0.05)
        self.assertFalse(any(hits.step((0, 0, -G * 0.005 * i), False) for i in range(100)))
        hits = Hits(0.005, least=0.05)
        self.assertFalse(any(hits.step((0, 0, 0), True) for _ in range(100)))

    def test_coverage_and_helpers(self):
        cov = Coverage(["a", "b"], need_s=0.2)
        self.assertEqual(cov.step(0.1, ["a", "a"]), [])
        self.assertEqual(cov.step(0.1, ["a"]), ["a"])
        self.assertAlmostEqual(cov.share(), 0.5)
        self.assertTrue(seen((0, 0, 0), (1, 0, 0), (2, 0, 0), 5.0, 30.0))
        self.assertTrue(inside((0, 0, 0), (-1, -1, -1), (1, 1, 1)))
        strikes = Strikes(1.0, apart_s=0.1)
        self.assertTrue(strikes.step(0.05, True, 1.5))
        self.assertFalse(strikes.step(0.05, True, 1.5))

    def test_patty_requires_both_sides_and_flips_cleanly(self):
        tracker = PattyCookTracker(cook_min_s=8.0, burn_s=35.0)
        out = [tracker.step(1.0, True, 1.0) for _ in range(10)]
        self.assertTrue(all(x is None for x in out))
        self.assertFalse(tracker.cooked)
        # Off grill during flip does not cook.
        self.assertIsNone(tracker.step(2.0, False, 0.0))
        # Flip to other face: cooks once at 8 s on side A.
        out = [tracker.step(1.0, True, -1.0) for _ in range(8)]
        self.assertEqual(out, [None] * 7 + ["patty_cooked"])
        self.assertTrue(tracker.cooked)
        # Continuing past burn limit burns the patty.
        out = [tracker.step(1.0, True, -1.0) for _ in range(28)]
        self.assertIn("patty_burned", out)
        self.assertTrue(tracker.burned)
        self.assertFalse(tracker.cooked)

    def test_tray_stack_order(self):
        good = {
            "bbun_1": (1.40, -0.60, 0.379),
            "patty_1": (1.40, -0.60, 0.405),
            "cheese": (1.40, -0.60, 0.428),
            "tbun_1": (1.40, -0.60, 0.451),
        }
        self.assertEqual(check_tray_stack((1.40, -0.60), good, "cheese"), (True, "patty_1", "cheese"))
        self.assertFalse(check_tray_stack((1.40, -0.60), good, "tomato")[0])
        swapped = dict(good)
        swapped["patty_1"] = (1.40, -0.60, 0.428)
        swapped["cheese"] = (1.40, -0.60, 0.405)
        self.assertFalse(check_tray_stack((1.40, -0.60), swapped, "cheese")[0])


if __name__ == "__main__":
    unittest.main()
