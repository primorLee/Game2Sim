import unittest

from tests._market_import import pure_market

_market = pure_market()
BASE_TRANSLATION_ACCEL = _market.BASE_TRANSLATION_ACCEL
BASE_TRANSLATION_TARGET = _market.BASE_TRANSLATION_TARGET
drive_seconds = _market.drive_seconds
smooth_drive_fraction = _market.smooth_drive_fraction


class SmoothDrive(unittest.TestCase):
    def test_profile_monotonicity_endpoints_and_symmetric_easing(self):
        self.assertEqual(smooth_drive_fraction(0),0)
        self.assertEqual(smooth_drive_fraction(1),1)
        for n in range(500):
            x=n/500
            self.assertLess(smooth_drive_fraction(x),smooth_drive_fraction((n+1)/500))
            self.assertAlmostEqual(smooth_drive_fraction(x)+smooth_drive_fraction(1-x),1)

    def test_target_rates_bounded_over_near_and_far_targets(self):
        n=3000
        for dx in (.01,.25,1.0,3.2,4.28):
            t=drive_seconds(dx,BASE_TRANSLATION_TARGET,BASE_TRANSLATION_ACCEL)
            duration=t/n
            pos=[dx*smooth_drive_fraction(i/n) for i in range(n+1)]
            velocities=[(b-a)/duration for a,b in zip(pos,pos[1:])]
            accelerations=[abs(b-a)/duration for a,b in zip(velocities,velocities[1:])]
            self.assertLessEqual(max(velocities),BASE_TRANSLATION_TARGET+1e-7)
            self.assertLessEqual(max(accelerations),BASE_TRANSLATION_ACCEL+1e-7)
