"""Editorial timing is testable without installing a renderer or fetching assets."""

import itertools
import unittest
from types import SimpleNamespace

from env.layout import HEIGHT, build, wall_segments
from env.rules import value
from env.shots import Edit


def release(win):
    return Edit(
        SimpleNamespace(
            seed=0,
            events=[{"off": []}],
            plan="cooperate_and_hold" if win else "rush_without_holding",
            report={"completed": win, "timed_out": not win},
            end=218.8 if win else value("time_limit"),
            times=[0.0, 3.5, 60.85, 158.85, 206.60],
            frames=[
                {"actions": motions}
                for motions in (
                    ["drive", "drive"],
                    ["grasp red_gem_1", "grasp blue_gem_1"],
                    ["idle", "pull temple_lever"],
                    ["grasp red_gem_3", "idle"],
                    ["deposit red_basin_3", "deposit blue_basin_3"],
                )
            ],
        )
    )


class Timeline(unittest.TestCase):
    def test_no_missing_intervals_or_jump_to_timeout(self):
        for win in (True, False):
            edit = release(win)
            times = list(edit.times(24))
            self.assertEqual((times[0][0], times[-1][0]), (0, edit.track.end))
            for (t, rate), (u, _) in itertools.pairwise(times):
                self.assertAlmostEqual(min(t + rate / 24, edit.track.end), u)
            elapsed = len(times) / 24 + 2
            if win:
                self.assertLessEqual(elapsed, 240)
                self.assertLessEqual(max(s for _, s in times), 4)
            else:
                self.assertTrue(20 <= elapsed <= 35)
            self.assertEqual(edit.starts, sorted(set(edit.starts)))
            for cut in edit.starts:
                edit.scene(cut)

    def test_every_movie_eye_stays_outside_the_partition_walls(self):
        walls = list(wall_segments(build(0)))
        for win in (True, False):
            edit = release(win)
            for t, _ in edit.times(24):
                _, ((x, y, z), _, _), _ = edit.scene(t)
                if z <= HEIGHT:
                    self.assertFalse(
                        any(
                            a - 0.04 < x < b + 0.04 and c - 0.04 < y < d + 0.04
                            for a, b, c, d in walls
                        ),
                        f"lens in masonry at {t:.2f} s",
                    )

    def test_shared_view_and_pacing_through_gate_decision(self):
        win, rush = release(True), release(False)
        for tick in range(2211):
            t = tick / 100
            self.assertEqual(win.scene(t), rush.scene(t))
            self.assertEqual(win.rate(t), rush.rate(t))

    def test_active_manipulation_selects_only_the_working_wrist(self):
        win = release(True)
        for t, pair in [(0, "hh"), (5, "ww"), (64, "hw"), (161, "wh"), (209, "ww")]:
            self.assertEqual(win.scene(t)[2], pair)
            self.assertEqual(win.rate(t), 1)
        for t in (13, 15, 17, 21, 28, 30, 39, 51, 64, 87, 109, 131, 134, 161, 209, 218):
            self.assertEqual(win.rate(t), 1)
