import unittest

from env.detection import Detector
from env.rules import Game


class InputTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.game.latch("feed", 0.05, 0.05)
        self.game.latch("power", 0.05, 0.05)
        self.game.events.clear()
        self.inputs = Detector()

    def drop(self, z, x=0.48, gap=0.08, pinched=(), tip=(0.48, 0.14, 0.1)):
        self.inputs.observe(self.game, [(x, 0.14, z)], tip, gap, {}, pinched, [])

    def test_throat(self):
        self.drop(0.04)
        self.drop(-0.033, x=0.54)
        self.assertEqual(self.game.loaded, 0)
        self.drop(-0.035)
        self.drop(-0.04)
        self.assertEqual(self.game.loaded, 1)

    def test_held(self):
        for z in [-0.004, -0.007, -0.045]:
            self.drop(z, pinched=[0])
        self.assertEqual(self.game.loaded, 0)
        self.assertEqual([e["event"] for e in self.game.events], ["held_rejected"])
        self.drop(-0.045, gap=0.042, tip=(0.48, 0.14, -0.045))
        self.assertEqual(self.game.loaded, 0)
        self.drop(-0.054)
        self.assertEqual(self.game.loaded, 1)

    def test_shortcut_requires_contact(self):
        self.game = Game("release_required")
        self.game.latch("feed", 0.05, 0.05)
        self.game.latch("power", 0.05, 0.05)
        self.game.events.clear()
        self.drop(-0.004, gap=0.042, tip=(0.48, 0.14, -0.004))
        self.assertEqual(self.game.loaded, 0)
        self.drop(0.04, pinched=[0])
        self.assertEqual(self.game.loaded, 0)
        self.drop(-0.004, pinched=[0])
        self.assertEqual(self.game.events[-1]["event"], "held_credited")

    def test_button_needs_travel_and_touch(self):
        def press(z, touch):
            self.inputs.observe(self.game, [], (0, 0, 0), 0, {"smelter": z}, [], touch)

        press(0.045, ["smelter"])
        press(0.036, [])
        self.assertFalse(self.game.smelter)
        press(0.037, ["smelter"])
        press(0.037, ["smelter"])
        self.assertTrue(self.game.smelter)
        self.assertEqual(len(self.game.events), 1)


class EvidenceTests(unittest.TestCase):
    def test_repeat_crossings_cannot_replace_a_missing_piece(self):
        from tests.pilot import rejected

        events = [{"event": "held_rejected", "ore_id": i} for i in [0, 0, 1, 2, 3, 4]]
        events.extend([{"event": "button_pressed"}] * 2)
        names = [e["event"] for e in events]
        r = {
            "events": events,
            "source_score": 0,
            "completed": False,
            "timed_out": False,
        }
        self.assertFalse(rejected(r, names))
        events[1]["ore_id"] = 5
        self.assertTrue(rejected(r, names))
        self.assertFalse(rejected(r, names + ["ore_deposited"]))


class Interlocks(unittest.TestCase):
    def test_unpowered_or_unfed(self):
        g = Game()
        self.assertFalse(g.press("smelter"))
        self.assertFalse(g.deposit(0))
        g.latch("feed", 0.05, 0.05)
        self.assertTrue(g.deposit(0))
        self.assertFalse(g.press("smelter"))
        g.latch("power", 0.05, 0.05)
        self.assertTrue(g.press("smelter"))
        self.assertEqual(g.score, 0)

    def test_motion_requires_coupled_contact_and_full_stroke(self):
        for name, fingers in (("feed", 2), ("power", 1)):
            d, g = Detector(), Game()
            for i in range(1, 43):
                self.assertFalse(d.stroke(g, name, i / 1000, fingers - 1, 0.04))
            self.assertFalse(d.stroke(g, name, 0.044, fingers, 0.04))
            self.assertFalse(d.stroke(g, name, 0, 0, 0.04))
            for i in range(1, 40):
                self.assertFalse(d.stroke(g, name, i / 1000, fingers, 0.04))
            self.assertTrue(d.stroke(g, name, 0.041, fingers, 0.04))
            self.assertFalse(d.stroke(g, name, 0.047, fingers, 0.04))
            self.assertEqual(len(g.events), 1)
            self.assertFalse(Game().connected)
            self.assertFalse(Game().feed_open)
