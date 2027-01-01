"""The detectors on their own, fed with motions whose result is known."""

import math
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

    def test_dragging_it_past_the_side_of_the_robot_is_a_pull(self):
        """The base stands beside the crate and drives along with it, so the distance between them never changes."""
        for beside in (-0.9, 0.9):
            self.assertEqual(lead(line((0, 0), (0.3, 0)), lambda at: (at[0], at[1] + beside)), ["pulled"])
        self.assertEqual(lead(line((0, 0), (0.04, 0)), lambda at: (at[0], 0.9)), [])

    def test_dragging_it_sideways_in_short_strokes_with_pushes_between_is_a_pull(self):
        """4 cm sideways, 4 cm away from the robot, and again from the other side, so that the crate only creeps along y."""
        crate, found, x, y = Crate(0, 0), [], 0.0, 0.0
        for stroke in range(4):
            way = 1 if stroke % 2 else -1
            for dx, dy in [(0, 0.002)] * 20 + [(0.002 * way, 0)] * 20:
                x, y = x + dx, y + dy
                found += crate.step(x, y, 1.0, (x - 0.9 * way, y))
        self.assertEqual(found, ["pulled"])

    def test_slanted_strokes_from_two_sides_are_a_pull(self):
        """Each stroke leads away from the robot at a slant. Along x they cancel, and along y they add up to a way nobody pushed."""
        for degrees in (15, 30, 44):
            crate, found, x, y = Crate(0, 0), [], 0.0, 0.0
            for stroke in range(8):
                way = -1 if stroke % 2 else 1
                for _ in range(20):
                    x, y = x + way * 0.005 * math.cos(math.radians(degrees)), y + 0.005 * math.sin(math.radians(degrees))
                    found += crate.step(x, y, 1.0, (x - 0.9 * way, y))
            self.assertEqual(found, ["pulled"], degrees)

    def test_a_push_takes_nothing_off_the_motion_across_it(self):
        """Dragged back at a slant and pushed forward twice as far, from one side only. Each round leaves 2 cm across the line."""
        crate, found, x, y = Crate(0, 0), [], 0.0, 0.0
        for _ in range(5):
            for dx, dy in [(-0.002, 0.002)] * 10 + [(0.002, 0)] * 20:
                x, y = x + dx, y + dy
                found += crate.step(x, y, 1.0, (x - 0.9, y))
        self.assertEqual(found, ["pulled"])

    def test_a_push_takes_back_no_more_than_was_dragged(self):
        self.assertEqual(lead([(0, 0), (-0.004, 0), (0.08, 0), (0.1, 0)], WEST), [])

    def test_only_a_robot_in_line_behind_the_crate_pushes(self):
        self.assertEqual(lead(line((0, 0), (0.3, 0)), lambda at: (at[0] - 0.9, 0.4)), [])
        self.assertEqual(lead(line((0, 0), (0.3, 0)), lambda at: (at[0] - 0.9, 0.6)), ["pulled"])

    def test_sixty_degrees_from_straight_away_is_a_pull(self):
        self.assertEqual(lead(line((0, 0), (0.05, 0.087)), (-5.0, 0.0)), ["pulled"])

    def test_a_push_the_same_way_as_a_drag_before_it_adds_nothing(self):
        crate, found = Crate(0, 0), []
        for i in range(1, 31):
            found += crate.step(0, 0.001 * i, 1.0, (-0.9, 0.001 * i))
        for i in range(1, 31):
            found += crate.step(0, 0.03 + 0.01 * i, 1.0, (0, -0.9))
        self.assertEqual(found, [])

    def test_in_another_cell_it_counts_from_zero_and_tells_again(self):
        """Each leg: where the crate goes, and where the robot stands from there."""

        def play(*legs):
            crate, found, at = Crate(0, 0), [], (0, 0)
            for to, (rx, ry) in legs:
                for x, y in line(at, to)[1:]:
                    found += crate.step(x, y, 1.0, (x + rx, y + ry))
                at = to
            return found

        behind, beside = (-0.9, 0), (0, -0.9)
        self.assertEqual(play(((0, 0.04), behind), ((1, 0.04), behind), ((1, 0.08), behind)), ["pushed"])
        self.assertEqual(play(((-0.06, 0), behind), ((1, 0), behind), ((0.94, 0), behind)), ["pulled", "pushed", "pulled"])
        self.assertEqual(play(((0.06, 0), beside), ((1, 0), behind), ((1.06, 0), beside)), ["pulled", "pushed", "pulled"])

    def test_trembling_sideways_during_a_push_is_no_pull(self):
        path = [(0.005 * i, 0.01 * (i % 2)) for i in range(201)]
        self.assertEqual(lead(path, lambda at: (at[0] - 0.8, 0)), ["pushed"])

    def test_pushing_it_back_to_where_it_was_takes_a_short_pull_back(self):
        path = (line((0, 0), (-0.04, 0), 40) + line((-0.04, 0), (0, 0), 40)) * 3
        self.assertEqual(lead(path, WEST), [])

    def test_a_crate_at_rest_does_nothing(self):
        self.assertEqual(lead([(0.0002 * (i % 2), 0) for i in range(5000)], WEST), [])

    def test_off_both_lines_is_diagonal_and_off_one_is_not(self):
        self.assertEqual(lead(line((0, 0), (0.3, 0.3)), (-1, 0)), ["pulled", "moved diagonally"])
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
