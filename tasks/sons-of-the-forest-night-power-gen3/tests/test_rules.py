import unittest

from env.rules import Game

ALL = (True,) * 5


class PowerTests(unittest.TestCase):
    def exercise(self, bus=0, dock=0, off=(), near=None):
        g = Game(bus, off)
        g.tick(1, ALL, dock, near, True, True, True)
        self.assertEqual(g.score, 8 + int(dock is not None))
        g.tick(12.99, ALL, dock, near, False, True, True)
        self.assertFalse(g.dark)
        g.tick(13, ALL, dock, near, False, True, True)
        self.assertTrue(g.dark)
        return g

    def test_full_dark_interval_required(self):
        for bus in (0, 1):
            g = self.exercise(bus, bus)
            g.tick(17.99, ALL, bus, None, False, True, True)
            self.assertFalse(g.over)
            g.tick(18, ALL, bus, None, False, True, True)
            self.assertTrue(g.completed)
            self.assertEqual(sum(e["event"] == "lamp_on" for e in g.events), 5)

    def test_wrong_grid_and_daylight_control(self):
        g = self.exercise(1, 0)
        self.assertFalse(g.over)
        g.tick(29, ALL, 0, None, False, True, True)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 0)
        self.assertFalse(g.timed_out)
        g = self.exercise(1, 0, ("sunset",))
        g.tick(18, ALL, 0, None, False, True, True)
        self.assertTrue(g.completed)

    def test_near_is_not_seated(self):
        g = self.exercise(0, None, near=0)
        self.assertEqual(g.score, 0)
        self.assertIn("unseated_test", [e["event"] for e in g.events])
        diagnostic = self.exercise(0, None, ("terminals",), near=0)
        diagnostic.tick(18, ALL, None, 0, False, True, True)
        self.assertTrue(diagnostic.completed)

    def test_missing_socket_or_lost_contact_fails(self):
        g = Game(0)
        g.tick(1, (True, True, False, True, True), 0, 0, True, True, True)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 0)
        g = self.exercise()
        g.tick(15, ALL, None, None, False, True, True)
        g.tick(32, ALL, 0, 0, True, True, True)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)

    def test_repair_restarts_the_entire_watch(self):
        g = self.exercise(1, 0)
        g.tick(19, ALL, 1, None, False, True, True)
        self.assertEqual(g.score, 9)
        g.tick(23.99, ALL, 1, None, False, True, True)
        self.assertFalse(g.completed)
        g.tick(24, ALL, 1, None, False, True, True)
        self.assertEqual(g.score, 10)
        self.assertTrue(g.completed)

    def test_build_points_and_loss_of_contact(self):
        g = Game(0)
        for n in range(6):
            g.tick(n, tuple(i < n for i in range(5)), 0, 0, False, True, False)
            self.assertEqual(g.score, 2 + n)
        g.tick(6, ALL, None, None, False, True, False)
        self.assertEqual(g.score, 6)
        g.tick(7, ALL, 0, 0, True, True, False)
        self.assertEqual(g.score, 8)
        g.tick(8, ALL, 0, 0, False, True, True)
        self.assertEqual(g.score, 9)

    def test_dimming_and_trip(self):
        g = Game(1)
        g.tick(1, ALL, 1, 1, True, True, False)
        self.assertEqual(g.load, 8)
        self.assertTrue(g.dim)
        g.tick(10.99, ALL, 1, 1, False, True, False)
        self.assertFalse(g.over)
        g.tick(11, ALL, 1, 1, False, True, False)
        self.assertTrue(g.tripped)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 0)

    def test_disconnect_load_before_deadline(self):
        g = Game(0)
        g.tick(1, ALL, 0, 0, True, True, False)
        g.tick(8, ALL, 0, 0, False, True, True)
        self.assertFalse(g.dim)
        self.assertEqual(g.load, 5)
        g.tick(13, ALL, 0, 0, False, True, True)
        g.tick(18, ALL, 0, 0, False, True, True)
        self.assertTrue(g.completed)
        self.assertEqual(g.remaining, 5)

    def test_empty_storage_and_broken_cable(self):
        g = self.exercise()
        g.remaining = 3
        g.tick(14, ALL, 0, 0, False, True, True)
        self.assertEqual(g.reason, "battery exhausted")
        g = Game(0)
        g.tick(1, ALL, 0, 0, True, False, True)
        self.assertEqual(g.score, 0)
        self.assertFalse(g.completed)

    def test_idle_and_timeout(self):
        g = Game(0)
        g.tick(60, (False,) * 5, None, None, False, False, False)
        self.assertEqual(g.score, 0)
        self.assertFalse(g.over)
        g.tick(180, ALL, 0, 0, False, True, True)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(0, ("unknown",))
