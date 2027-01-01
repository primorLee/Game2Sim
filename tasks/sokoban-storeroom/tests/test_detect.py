"""The detectors on their own, fed with motions whose result is known."""

import unittest

from env.detect import Crate, Held, Together

WEST, EAST = (-1.0, 0.0), (2.0, 0.0)  # where the robot stands


def lead(path, robot, upright=1.0):
    """Leads a crate along a path. `robot` is a place or a function of the place of the crate. Returns the events."""
    crate, found = Crate(*path[0]), []
    for x, y in path[1:]:
        found += crate.step(x, y, upright, robot((x, y)) if callable(robot) else robot)
    return found


def line(a, b, steps=100):
    return [(a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps) for i in range(steps + 1)]


class OneCrate(unittest.TestCase):
    def test_a_push_counts_once_per_cell(self):
        self.assertEqual(lead(line((0, 0), (2, 0)), lambda at: (at[0] - 0.7, at[1])), ["pushed", "pushed"])

    def test_a_pull_is_reported_and_is_no_push(self):
        self.assertEqual(set(lead(line((0, 0), (2, 0)), lambda at: (at[0] + 0.9, at[1]))), {"pulled"})
        self.assertEqual(lead(line((0, 0), (0.8, 0)), lambda at: (at[0] + 0.9, at[1])), ["pulled"])

    def test_four_centimeters_toward_the_robot_are_no_pull_and_six_are(self):
        self.assertEqual(lead(line((0, 0), (0.04, 0)), EAST), [])
        self.assertEqual(lead(line((0, 0), (0.06, 0)), EAST), ["pulled"])

    def test_creeping_hides_no_pull(self):
        """6 cm at 0.3 mm/s, seen 20 times a second."""
        self.assertEqual(lead(line((0, 0), (0.06, 0), 4000), EAST), ["pulled"])

    def test_pulling_from_far_away_is_a_pull(self):
        self.assertEqual(lead(line((0, 0), (0.06, 0)), (3.0, 0.0)), ["pulled"])

    def test_a_crate_at_rest_does_nothing(self):
        self.assertEqual(lead([(0.0002 * (i % 2), 0) for i in range(5000)], WEST), [])

    def test_off_both_lines_is_diagonal_and_off_one_is_not(self):
        self.assertEqual(lead(line((0, 0), (0.3, 0.3)), (-1, -1)), ["moved diagonally"])
        self.assertEqual(lead(line((0, 0.1), (0.5, 0.1)), WEST), [])

    def test_leaning_is_not_tipping_until_it_falls_by_itself(self):
        self.assertEqual(lead([(0, 0)] * 3, WEST, upright=0.90), [])  # 26 degrees
        self.assertEqual(lead([(0, 0)] * 3, WEST, upright=0.85), ["tipped over"])  # 32 degrees


class TwoCrates(unittest.TestCase):
    def told(self, pairs):
        both = Together(pairs[0])
        return sum(both.step(0.05, pair) for pair in pairs[1:])

    def test_moving_together_is_told_once(self):
        self.assertEqual(self.told([[(0.01 * i, 0), (1 + 0.01 * i, 0)] for i in range(100)]), 1)

    def test_creeping_together_is_told(self):
        self.assertEqual(self.told([[(0.00005 * i, 0), (1 + 0.00005 * i, 0)] for i in range(1000)]), 1)

    def test_one_after_the_other_is_not(self):
        self.assertEqual(self.told([[(0.01 * min(i, 100), 0), (0, 0.01 * max(0, i - 110))] for i in range(210)]), 0)


class Resting(unittest.TestCase):
    def test_passing_through_is_not_resting(self):
        held = Held(start_s=0.5)
        self.assertEqual([held.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(held.step(0.1, False))
        self.assertEqual([held.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])


if __name__ == "__main__":
    unittest.main()
