"""Editorial timing is testable without installing a renderer or fetching assets."""

import itertools
import unittest
from types import SimpleNamespace

from analysis.film_parts import STARTS, parts
from env.shots import Edit


def release(win):
    return Edit(
        SimpleNamespace(
            seed=0,
            events=[{"off": []}],
            plan="cooperate_and_hold" if win else "rush_without_holding",
            report={"completed": win, "timed_out": not win},
            end=199.29 if win else 300.0,
            times=[0.0, 3.5, 55.1, 144.3, 190.1],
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

    def test_segment_boundaries_are_existing_cuts_on_one_timeline(self):
        edit = release(True)
        groups = parts(edit, 24)
        self.assertEqual(
            list(itertools.chain.from_iterable(groups)), list(edit.times(24))
        )
        self.assertEqual(
            [len(g) for g in groups], [341, 280, 336, 346, 285, 362, 288, 299, 313, 327]
        )
        for name, group in zip(STARTS, groups):
            cut = edit.scene(group[0][0])[0]
            self.assertEqual(edit.cuts[cut][1], name)
        self.assertEqual(sum(edit.track.end == g[-1][0] for g in groups), 1)
        with self.assertRaisesRegex(ValueError, "missing start shot"):
            parts(release(False), 24)

    def test_shared_view_and_pacing_through_gate_decision(self):
        win, rush = release(True), release(False)
        for tick in range(2000):
            t = tick / 100
            self.assertEqual(win.scene(t), rush.scene(t))
            self.assertEqual(win.rate(t), rush.rate(t))

    def test_active_manipulation_selects_only_the_working_wrist(self):
        win = release(True)
        for t, pair in [(0, "hh"), (5, "ww"), (56, "hw"), (146, "wh"), (191, "ww")]:
            self.assertEqual(win.scene(t)[2], pair)
            self.assertEqual(win.rate(t), 1)
        for t in (12, 15, 17, 19, 26, 28, 37, 47, 76, 96, 116, 118, 146, 191, 199):
            self.assertEqual(win.rate(t), 1)
