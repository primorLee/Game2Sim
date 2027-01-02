import importlib.util
import os
import unittest

from env.bootstrap import DEFAULT
from env.layout import describe, layout


class Layouts(unittest.TestCase):
    def test_repeatable_and_separated(self):
        for i in range(160):
            self.assertEqual(layout(i), layout(i))
            self.assertFalse(describe(i)["problems"])
        self.assertEqual(len({str(layout(i)) for i in range(160)}), 160)


@unittest.skipUnless(
    (DEFAULT.exists() or os.getenv("PHYS_LADDER"))
    and importlib.util.find_spec("mujoco"),
    "needs R5 assets and MuJoCo",
)
class Physics(unittest.TestCase):
    def test_reset_and_idle(self):
        import numpy as np

        from env.physics import Bench
        from env.rules import Game

        L = layout(1)
        a, b = [
            Bench(L, Game(request=L["request"], colors=L["colors"])) for _ in range(2)
        ]
        self.assertEqual(a.start, b.start)
        before = a.d.xpos[a.cups].copy()
        a.stay(60.0)
        self.assertLess(np.max(np.abs(before - a.d.xpos[a.cups])), 0.0005)
        self.assertEqual(a.game.progress, 0)
        self.assertFalse(a.game.over)
