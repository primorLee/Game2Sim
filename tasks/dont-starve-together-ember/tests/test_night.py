import importlib.util
import unittest

from env.layout import scene
from policies.plans import choose


class LayoutAndPlan(unittest.TestCase):
    def test_reset(self):
        self.assertEqual(scene(3), scene(3))
        self.assertNotEqual(scene(0)["wood"], scene(1)["wood"])

    def test_logs(self):
        for seed in range(4):
            self.assertEqual(len(set(scene(seed)["wood"])), 6)

    def test_first_choice(self):
        for seed in range(4):
            state = (1, -0.51, scene(seed), [40, 72, 98], [0, 0, 0], 212)
            self.assertEqual(choose("guard", *state), 0)
            self.assertEqual(choose("nearest", *state), 1)
            self.assertIsNone(choose("nothing", *state))

    def test_another_round(self):
        state = (80, 1.37, scene(0), [145, 177, 203], [1, 1, 1], 212)
        self.assertIsNone(choose("one_round", *state))
        self.assertIn(choose("guard", *state), range(3))

    def test_sufficient_fuel(self):
        self.assertIsNone(choose("guard", 150, 0, scene(0), [250, 282, 308], [2]*3, 212))


@unittest.skipUnless(importlib.util.find_spec("mujoco") and importlib.util.find_spec("numpy"),
                     "requires MuJoCo and NumPy")
class Physics(unittest.TestCase):
    def test_no_action(self):
        from env.trial import run
        result = run("nothing", 0)
        self.assertFalse(result["completed"])
        self.assertAlmostEqual(result["seconds"], 40, delta=0.003)
        self.assertEqual(result["source_score"], 4)
        self.assertEqual([e["event"] for e in result["events"]], ["fire_out"])

    def test_rule_names(self):
        from env.trial import run
        with self.assertRaises(ValueError):
            run("nearest", 0, ("unknown",))
