"""The look must not change the physics. Skips itself where there is no simulator."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Look(unittest.TestCase):
    def setUp(self):
        from env.world import World
        self.plain, self.drawn = (World(3, look=look).m for look in (False, True))

    def test_what_is_only_seen_cannot_be_touched(self):
        m = self.drawn
        self.assertGreater(m.ngeom, self.plain.ngeom)
        seen = m.geom_group == 2
        self.assertFalse(m.geom_contype[seen].any() or m.geom_conaffinity[seen].any())
        self.assertEqual(sum(~seen), sum(self.plain.geom_group != 2))

    def test_masses_stay_the_same(self):
        self.assertEqual(self.plain.nbody, self.drawn.nbody)
        self.assertEqual(self.plain.body_mass.tolist(), self.drawn.body_mass.tolist())
        self.assertEqual(self.plain.body_inertia.tolist(), self.drawn.body_inertia.tolist())


if __name__ == "__main__":
    unittest.main()
