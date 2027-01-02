import unittest

from env.rules import Game

ALL = (True,) * 5


class PowerTests(unittest.TestCase):
    def exercise(self, bus=0, dock=0, off=(), near=None):
        g = Game(bus, off)
        g.tick(1, ALL, dock, near, True, True, True)
        self.assertEqual(g.score, 5)
        g.tick(3.99, ALL, dock, near, False, True, True)
        self.assertFalse(g.dark)
        g.tick(4, ALL, dock, near, False, True, True)
        self.assertTrue(g.dark)
        return g

    def test_full_dark_interval_required(self):
        for bus in (0, 1):
            g = self.exercise(bus, bus)
            g.tick(8.99, ALL, bus, None, False, True, True)
            self.assertFalse(g.over)
            g.tick(9, ALL, bus, None, False, True, True)
            self.assertTrue(g.completed)
            self.assertEqual(sum(e["event"] == "lamp_on" for e in g.events), 5)

    def test_wrong_grid_and_daylight_control(self):
        g = self.exercise(1, 0)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 0)
        self.assertFalse(g.timed_out)
        g = self.exercise(1, 0, ("sunset",))
        g.tick(9, ALL, 0, None, False, True, True)
        self.assertTrue(g.completed)

    def test_near_is_not_seated(self):
        g = self.exercise(0, None, near=0)
        self.assertEqual(g.score, 0)
        self.assertIn("unseated_test", [e["event"] for e in g.events])
        diagnostic = self.exercise(0, None, ("terminals",), near=0)
        diagnostic.tick(9, ALL, None, 0, False, True, True)
        self.assertTrue(diagnostic.completed)

    def test_missing_socket_or_lost_contact_fails(self):
        g = Game(0)
        g.tick(1, (True, True, False, True, True), 0, 0, True, True, True)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 4)
        g = self.exercise()
        g.tick(6, ALL, None, None, False, True, True)
        g.tick(9, ALL, 0, 0, True, True, True)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)

    def test_either_break_in_series_keeps_lamps_dark(self):
        for controls in ((False, True), (True, False)):
            g = Game(0)
            g.tick(1, ALL, 0, 0, True, *controls)
            self.assertTrue(g.over)
            self.assertFalse(g.completed)
            self.assertEqual(g.score, 0)

    def test_idle_and_timeout(self):
        g = Game(0)
        g.tick(60, ALL, 0, 0, False, True, True)
        self.assertEqual(g.score, 0)
        self.assertFalse(g.over)
        g.tick(180, ALL, 0, 0, False, True, True)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(0, ("unknown",))
