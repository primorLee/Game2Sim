"""The layouts and the detectors, without a simulator."""

import unittest

from env import detect as D
from env import layout as L
from env.trial import describe


class Layout(unittest.TestCase):
    def test_every_seed_is_sound(self):
        for seed in range(160):
            d = describe(seed)
            self.assertEqual(d["problems"], [], seed)

    def test_same_seed_same_shift(self):
        self.assertEqual(L.plan(7), L.plan(7))
        self.assertNotEqual(L.plan(7)["entrants"], L.plan(8)["entrants"])

    def test_no_country_of_the_game(self):
        game = {"arstotzka", "kolechia", "obristan", "antegria", "impor", "republia", "united federation"}
        self.assertFalse(game & {c.lower() for c in L.COUNTRIES})

    def test_detectors(self):
        h = D.Held(start_s=0.2, end_s=0.1)
        self.assertIsNone(h.step(0.1, True))
        self.assertEqual(h.step(0.1, True), "began")
        self.assertIsNone(h.step(0.05, False))
        self.assertEqual(h.step(0.05, False), "ended")
        z = L.COUNTER_Z + L.TRAY_T + L.PASSPORT[2]
        self.assertTrue(D.in_return_tray((L.OUT_TRAY[0], L.OUT_TRAY[1], z)))
        self.assertFalse(D.in_return_tray((L.OUT_TRAY[0], L.OUT_TRAY[1], z + 0.05)))
        self.assertFalse(D.in_return_tray((L.IN_TRAY[0], L.IN_TRAY[1], z)))
        self.assertTrue(D.on_pad((L.PAD[0], L.PAD[1], L.COUNTER_Z + L.PASSPORT[2])))
        self.assertTrue(D.on_floor((0, 0, 0.02)))


if __name__ == "__main__":
    unittest.main()
