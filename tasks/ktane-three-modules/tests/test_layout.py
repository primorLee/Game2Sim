"""What a seed decides, and which draws never come up."""

import unittest

from env import layout as lay
from env.detect import Presses, Push
from env.manual import answers, key_of_the_digit, looks_back, right_key

SEEDS = range(300)


class Seeds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = [lay.layout_of(seed) for seed in SEEDS]

    def test_no_faults(self):
        self.assertEqual([plan["seed"] for plan in self.plans if lay.faults(plan)], [])

    def test_same_seed_same_bomb(self):
        self.assertEqual(lay.layout_of(7), self.plans[7])

    def test_later_stages_always_look_back(self):
        self.assertTrue(all(looks_back(view) for plan in self.plans for views in plan["bomb"]["memory"] for view in views[1:]))

    def test_digit_on_the_display_never_gets_through(self):
        for plan in self.plans:
            for views in plan["bomb"]["memory"]:
                right, pressed = answers(views), {}
                guess = [key_of_the_digit(v) if looks_back(v) else right_key(v, pressed) for v in views]
                self.assertNotEqual(guess, right)

    def test_seeds_differ(self):
        self.assertGreater(len({tuple(plan["cells"].items()) for plan in self.plans}), 40)
        self.assertEqual({len(plan["bomb"]["wires"]) for plan in self.plans}, {3, 4, 5, 6})
        self.assertEqual({plan["bomb"]["button"]["color"] for plan in self.plans}, {"blue", "white", "yellow", "red"})

    def test_one_serial_number_on_each_bomb(self):
        for plan in self.plans:
            self.assertEqual([what for *_, kind, what in plan["sides"] if kind == "serial"], [plan["bomb"]["serial"]])
            self.assertEqual(sum(what for *_, kind, what in plan["sides"] if kind == "batteries"), plan["bomb"]["batteries"])


class Detectors(unittest.TestCase):
    def test_keys_count_once_all_are_up(self):
        keys = Presses(0.0035, 0.001)
        self.assertIsNone(keys.step({1: 0.004, 2: 0.0}))
        self.assertIsNone(keys.step({1: 0.002, 2: 0.004}))
        self.assertIsNone(keys.step({1: 0.0, 2: 0.003}))
        self.assertEqual(keys.step({1: 0.0, 2: 0.0}), {1, 2})
        self.assertIsNone(keys.step({1: 0.003, 2: 0.0}))

    def test_button_goes_down_once_and_up_once(self):
        push = Push(0.004, 0.002)
        self.assertEqual([push.step(x) for x in (0.003, 0.0045, 0.003, 0.006, 0.0015, 0.0)], [None, "down", None, None, "up", None])


if __name__ == "__main__":
    unittest.main()
