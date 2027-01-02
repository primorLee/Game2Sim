"""Simulator-free positive and negative unit tests for every physical event detector."""

import unittest

from env.detect import AngularSweep, Coverage, Held, Hits, PlungeCounter, PourDetector, Strikes, inside, seen


class DetectorTests(unittest.TestCase):
    def test_held_fires_after_hold_and_ignores_transient_pass_through(self):
        det = Held(start_s=0.10, end_s=0.06)
        self.assertIsNone(det.step(0.05, True))
        self.assertIsNone(det.step(0.02, False))  # object passed through without stopping
        self.assertIsNone(det.step(0.06, True))
        self.assertEqual(det.step(0.05, True), "began")
        self.assertIsNone(det.step(0.03, False))
        self.assertEqual(det.step(0.04, False), "ended")

    def test_plunge_counter_counts_once_per_hysteretic_cycle_and_checks_validity(self):
        pc = PlungeCounter(press_at=0.28, release_at=0.09)
        self.assertFalse(pc.step(0.35, valid=False))  # unheld bump does not count
        self.assertTrue(pc.step(0.30, valid=True))
        self.assertFalse(pc.step(0.34, valid=True))   # contact bounce while still depressed does not double-count
        self.assertFalse(pc.step(0.15, valid=True))   # not yet released below release_at
        self.assertFalse(pc.step(0.05, valid=True))   # rearmed
        self.assertTrue(pc.step(0.29, valid=True))    # second stroke counts

    def test_angular_sweep_counts_only_while_gripped(self):
        sw = AngularSweep(deadband_rad=0.01)
        self.assertEqual(sw.step(0.0, gripped=False), 0.0)
        self.assertEqual(sw.step(0.25, gripped=False), 0.0)  # accidental unheld bump ignored
        self.assertAlmostEqual(sw.step(0.255, gripped=True), 0.0)  # below deadband
        self.assertAlmostEqual(sw.step(0.45, gripped=True), 0.20, places=5)

    def test_pour_detector_requires_grip_tilt_and_mouth_alignment(self):
        pd = PourDetector(min_tilt_rad=0.85, mouth_radius_m=0.12, rim_z_m=0.84, max_z_m=1.12)
        caul = (-0.03, -0.56)
        self.assertTrue(pd.pouring((-0.01, -0.55, 0.94), caul, tilt_rad=1.05, gripped=True))
        self.assertFalse(pd.pouring((-0.01, -0.55, 0.94), caul, tilt_rad=0.40, gripped=True))   # upright
        self.assertFalse(pd.pouring((-0.01, -0.55, 0.94), caul, tilt_rad=1.05, gripped=False))  # dropped
        self.assertFalse(pd.pouring((-0.35, -0.55, 0.94), caul, tilt_rad=1.05, gripped=True))   # beside cauldron
        self.assertFalse(pd.pouring((-0.01, -0.55, 0.79), caul, tilt_rad=1.05, gripped=True))   # below rim

    def test_template_helpers_hits_strikes_coverage_seen_inside(self):
        hits = Hits(step_s=0.01, least=0.5)
        self.assertEqual(hits.step((0.0, 0.0, 0.0), True), 0.0)
        st = Strikes(least_speed=0.4, apart_s=0.1)
        self.assertTrue(st.step(0.02, True, 0.6))
        self.assertFalse(st.step(0.02, True, 0.6))
        cov = Coverage(cells=[0, 1], need_s=0.05)
        self.assertEqual(cov.step(0.06, [0]), [0])
        self.assertAlmostEqual(cov.share(), 0.5)
        self.assertTrue(seen((0, 0, 0), (1, 0, 0), (2, 0, 0), 5.0, 45.0))
        self.assertTrue(inside((0.1, 0.2, 0.3), (0, 0, 0), (1, 1, 1)))


if __name__ == "__main__":
    unittest.main()
