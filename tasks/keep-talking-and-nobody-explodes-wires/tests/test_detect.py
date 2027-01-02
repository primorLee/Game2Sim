"""The detectors on their own, and the layouts. No simulator."""

import math
import unittest

from env import detect as D
from env import layout as L
from env import rules as R
from env.trial import describe


class Detectors(unittest.TestCase):
    def test_held_needs_time(self):
        h = D.Held(start_s=0.1)
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.06, True), "began")

    def test_a_lead_is_cut_when_it_leaves_its_sockets(self):
        self.assertFalse(D.pulled(L.PULLED - 0.001))
        self.assertTrue(D.pulled(L.PULLED))

    def test_the_serial_is_read_only_at_the_plate(self):
        self.assertTrue(D.reads_serial(L.SERIAL_STAND, True))
        self.assertFalse(D.reads_serial(L.SERIAL_STAND, False))
        self.assertFalse(D.reads_serial(L.stand_at(0), True))
        x, y, yaw = L.SERIAL_STAND
        self.assertFalse(D.reads_serial((x, y, yaw + math.pi), True))


class Layouts(unittest.TestCase):
    def test_the_declared_seeds_make_the_serial_clause_matter(self):
        for seed in range(16):
            lay = L.plan(seed)
            self.assertTrue(R.serial_odd(lay["serial"]))
            self.assertGreaterEqual(sum(L.sensitive(m["colors"]) for m in lay["modules"]), 3)
            self.assertGreaterEqual(L.brute_strikes(lay["modules"], True), 3)
            self.assertEqual(describe(seed)["problems"], [])

    def test_held_out_seeds_have_both_kinds_of_serial(self):
        odd = {R.serial_odd(L.plan(seed)["serial"]) for seed in range(100, 116)}
        self.assertEqual(odd, {True, False})

    def test_the_same_seed_gives_the_same_layout(self):
        self.assertEqual(L.plan(7), L.plan(7))

    def test_the_serial_can_be_drawn(self):
        from env.world import GLYPHS
        for seed in list(range(16)) + list(range(100, 116)):
            self.assertTrue(all(ch in GLYPHS for ch in L.plan(seed)["serial"]))


if __name__ == "__main__":
    unittest.main()
