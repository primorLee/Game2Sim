"""The detectors on their own, fed with motions whose result is known."""

import unittest

from env.detect import Held, Pot

DT, TOP = 0.01, 0.8
STOVES, WINDOW = [(0.0, 0.0), (0.7, 0.0)], (-.9, .9, -1.36, -1.12)


class Detectors(unittest.TestCase):
    def feed(self, pot, place, seconds, up=1.0, still=True, touched=False):
        return [e for _ in range(round(seconds / DT)) for e in pot.step(DT, place, up, still, touched)]

    def test_a_condition_has_to_last(self):
        held = Held(0.5)
        self.assertFalse(any(held.step(0.1, True) for _ in range(4)))
        self.assertFalse(held.step(0.1, False))
        self.assertEqual([held.step(0.1, True) for _ in range(7)].count(True), 1)

    def test_a_pot_stands_on_a_stove_once_it_is_let_go_of(self):
        pot = Pot(STOVES, WINDOW, TOP)
        self.feed(pot, (.01, 0, TOP), 1, touched=True)
        self.assertIsNone(pot.stove)
        self.feed(pot, (.01, 0, TOP), .1)
        self.assertIsNone(pot.stove)
        self.feed(pot, (.01, 0, TOP), .3)
        self.assertEqual(pot.stove, 0)

    def test_any_stove_counts(self):
        pot = Pot(STOVES, WINDOW, TOP)
        self.feed(pot, (.69, .01, TOP), .5)
        self.assertEqual(pot.stove, 1)

    def test_beside_the_rack_is_not_on_the_stove(self):
        pot = Pot(STOVES, WINDOW, TOP)
        self.feed(pot, (.04, 0, TOP), 1)
        self.assertIsNone(pot.stove)

    def test_lifted_or_pushed_off_the_stove(self):
        for place in ((0, 0, TOP + .03), (.06, 0, TOP)):
            pot = Pot(STOVES, WINDOW, TOP)
            self.feed(pot, (0, 0, TOP), .5)
            self.assertEqual(self.feed(pot, (.02, 0, TOP), .5), [], "a small push is nothing")
            self.assertEqual(self.feed(pot, place, .5), ["taken"])
            self.assertIsNone(pot.stove)

    def test_served_only_at_rest_and_let_go_of(self):
        place = (.3, -1.24, TOP)
        for wrong in (dict(touched=True), dict(still=False), dict(up=.9)):
            self.assertEqual(self.feed(Pot(STOVES, WINDOW, TOP), place, 2, **wrong), [], wrong)
        self.assertEqual(self.feed(Pot(STOVES, WINDOW, TOP), (.3, -1.24, TOP + .05), 2), [], "it hangs above the shelf")
        self.assertEqual(self.feed(Pot(STOVES, WINDOW, TOP), (.3, -.9, TOP), 2), [], "it is not in the window")
        self.assertEqual(self.feed(Pot(STOVES, WINDOW, TOP), place, 2), ["served"])

    def test_tipped(self):
        self.assertIn("tipped", Pot(STOVES, WINDOW, TOP).step(DT, (0, 0, TOP), .6, True, False))
        self.assertIn("tipped", Pot(STOVES, WINDOW, TOP).step(DT, (0, -.6, .01), 1, True, False))


if __name__ == "__main__":
    unittest.main()
