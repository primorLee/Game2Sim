"""Contact regressions at the receiving station."""

import unittest

from env.layout import layout
from env.sim import Sim, Tools


class StationTest(unittest.TestCase):
    def test_physical_controls_and_markings(self):
        s = Sim(layout(1000))
        m = s.m
        self.assertEqual(Tools(s).labels(), layout(1000)["crops"])
        self.assertTrue(all(m.geom(f"order{i}").contype[0] for i in range(4)))
        self.assertTrue(all(m.geom(f"cell{i}").contype[0] for i in range(4)))
        shaft = m.body("switch").geomadr[0] + 1

        def touches(other):
            g = m.geom(other)
            return (g.contype[0] & m.geom_conaffinity[shaft]) or (
                g.conaffinity[0] & m.geom_contype[shaft]
            )

        self.assertFalse(touches("console"))
        self.assertTrue(touches("lot0"))
        for name in ("latch", "shutter"):
            self.assertAlmostEqual(m.joint(name).range[1], 0.144)
            self.assertGreater(m.body(name).mass[0], 0.2)
