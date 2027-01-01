"""Geometric layout contract for every scanned seed (no rollout is run here)."""
import math
import unittest
from importlib.util import find_spec

from env.rules import DONORS, FAILED, ORGANS, SOCKETS, TRAY, WASTE, WASTE_RADIUS

RADII = {"failed_liver": 0.028, "failed_kidney": 0.024,
         "donor_liver": 0.028, "donor_kidney": 0.024}


@unittest.skipUnless(find_spec("mujoco"), "needs the task simulator environment")
class LayoutContract(unittest.TestCase):
    def test_160_declared_scan_seeds_have_no_problem(self):
        from env.trial import describe
        rows = [describe(seed) for seed in range(160)]
        self.assertEqual(len(rows), 160)
        self.assertEqual([seed for seed, row in enumerate(rows) if row["problems"]], [])

    def test_160_layouts_are_distinct(self):
        from env.trial import layout
        drawn = {repr(layout(seed)) for seed in range(160)}
        self.assertEqual(len(drawn), 160)

    def test_clearance_is_above_the_generator_design_floor(self):
        from env.trial import describe
        clearances = [describe(seed)["min_clearance_m"] for seed in range(160)]
        self.assertGreaterEqual(min(clearances), 0.025)
        self.assertLessEqual(max(clearances), 0.20, "a layout has drifted away from its cradle")

    def test_independent_pairwise_distance_reproduces_describe(self):
        from env.trial import describe, layout
        for seed in (0, 7, 15, 63, 159):
            pos = layout(seed)
            pairs = [math.dist(pos[a][:2], pos[b][:2]) - RADII[a] - RADII[b]
                     for i, a in enumerate(ORGANS) for b in ORGANS[i + 1:]]
            self.assertAlmostEqual(describe(seed)["min_clearance_m"], round(min(pairs), 4), places=4)

    def test_failed_organs_stay_inside_the_four_millimetre_cradle_draw(self):
        from env.trial import layout
        for seed in range(160):
            pos = layout(seed)
            for name in FAILED:
                anatomy = "liver" if name.endswith("liver") else "kidney"
                self.assertLessEqual(math.dist(pos[name][:2], SOCKETS[anatomy]), 0.00401)
                self.assertGreaterEqual(math.dist(pos[name][:2], SOCKETS[anatomy]), 0.0)

    def test_donors_stay_inside_the_eleven_millimetre_tray_draw(self):
        from env.trial import layout
        for seed in range(160):
            pos = layout(seed)
            for name in DONORS:
                self.assertLessEqual(math.dist(pos[name][:2], TRAY[name]), 0.01101)

    def test_same_seed_is_stable_and_neighbouring_seeds_differ(self):
        from env.trial import layout
        for seed in (0, 1, 7, 15, 159):
            self.assertEqual(layout(seed), layout(seed))
            self.assertNotEqual(layout(seed), layout(seed + 1))

    def test_fixed_supports_leave_clear_operating_margins(self):
        socket_distance = math.dist(SOCKETS["liver"], SOCKETS["kidney"])
        tray_distance = math.dist(TRAY["donor_liver"], TRAY["donor_kidney"])
        waste_distance = math.dist(WASTE, SOCKETS["liver"])
        self.assertGreater(socket_distance, RADII["failed_liver"] + RADII["failed_kidney"])
        self.assertGreater(tray_distance, RADII["donor_liver"] + RADII["donor_kidney"])
        self.assertGreater(waste_distance, WASTE_RADIUS + RADII["failed_liver"])
        self.assertNotIn(WASTE, SOCKETS.values())
        self.assertNotIn(WASTE, TRAY.values())


if __name__ == "__main__":
    unittest.main()
