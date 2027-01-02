import unittest

from env.rules import LIMIT, Game
from policies.plans import choose


class Order(unittest.TestCase):
    def test_full_batch(self):
        for impulse, score, won in [(0, 6, True), (0.1, 6, True), (1.0, 5, False)]:
            g = Game()
            g.happen("impact", case=5, impulse_ns=impulse)
            g.happen("dock", station=0, in_bay=True)
            g.happen("press", station=0, in_bay=True)
            for i in range(6):
                self.assertFalse(g.over)
                g.happen("settled", station=i, case=5 - i)
            self.assertFalse(g.completed)
            g.happen("connect", in_bay=False)
            self.assertFalse(g.completed)
            g.happen("connect", in_bay=True)
            self.assertEqual(g.completed, won)
            self.assertEqual(g.score, score)
            self.assertEqual(g.likes, 600 - min(100, round(impulse * 120)))

    def test_exposure(self):
        for region in ("MULE", "BT"):
            for off in ([], ["interception"]):
                g = Game(off)
                g.happen("exposure", region=region)
                self.assertFalse(g.over)
                g.happen("capture", region=region)
                self.assertEqual(g.over, not off)
                self.assertEqual(g.events[0]["event"], "detected")
                self.assertEqual(g.score, 0)

    def test_wrong_stop_and_duplicate(self):
        g = Game(["terminal"])
        g.happen("dock", station=1, in_bay=True)
        g.happen("dock", station=0, in_bay=False)
        self.assertFalse(g.released)
        g.happen("dock", station=0, in_bay=True)
        self.assertTrue(g.released)
        g.happen("settled", station=0, case=3)
        self.assertEqual(g.score, 0)
        for _ in range(2):
            g.happen("settled", station=0, case=5)
        self.assertEqual(g.score, 1)
        self.assertEqual(g.likes, 100)

    def test_shortcut(self):
        g = Game()
        g.happen("dock", station=0, in_bay=True)
        g.happen("settled", station=0, case=5)
        self.assertFalse(g.released or g.score)

    def test_terminal_failures(self):
        for cause in ("fall", "off_trail", "abandoned", "unconfirmed", "missed_pad"):
            g = Game()
            g.happen(cause)
            g.happen("press", station=0, in_bay=True)
            self.assertTrue(g.over)
            self.assertFalse(g.completed or g.timed_out)
        g = Game()
        g.tick(LIMIT)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(["other"])

    def test_closed_trail(self):
        self.assertIsNone(choose([(1, 10)] * 3))

    def test_vibration_and_landing(self):
        g = Game(["terminal"])
        g.shake(5, 2.0)
        self.assertAlmostEqual(g.damage[5], 0.064)
        g.happen("dock", station=0, in_bay=True)
        g.happen("landing", case=5, speed_m_s=1.0, impulse_ns=0.4, mass_kg=0.4)
        self.assertAlmostEqual(g.damage[5], 0.064 + 12 * (1 - 0.075) ** 2)
        g.happen("settled", station=0, case=5)
        self.assertEqual(g.score, 1)
        self.assertLess(g.likes, 100)
        previous = g.damage[5]
        g.shake(5, 100)
        self.assertEqual(previous, g.damage[5])

    def test_damage_cap(self):
        g = Game()
        g.happen("impact", case=3, impulse_ns=1.5)
        self.assertEqual(g.damage[3], 100)

    def test_weather(self):
        g = Game()
        g.shake(1, 10)
        g.rain(10)
        self.assertEqual(g.damage[0], 0)
        g.shake(0, 10)
        self.assertGreater(g.damage[0], g.damage[1])
        g.rain(100)
        self.assertEqual(g.shell, 0)

    def test_network_early(self):
        g = Game()
        g.happen("connect", in_bay=True)
        self.assertFalse(g.over)
        g.happen("river_bypass")
        self.assertTrue(g.over)
