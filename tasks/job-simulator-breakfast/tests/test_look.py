"""The look of env/look.py is only drawn: it touches nothing, weighs nothing, and the same moves give the same
motion with it and without it. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec
from unittest import mock


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Look(unittest.TestCase):
    def test_what_is_drawn_touches_nothing_and_what_touches_is_not_drawn(self):
        from env.kitchen import Kitchen
        m = Kitchen(0).m
        for g in range(m.ngeom):  # group 3 and up is left out of every camera
            if m.geom_contype[g] or m.geom_conaffinity[g]:
                self.assertGreaterEqual(m.geom_group[g], 3, f"geom {g} {m.geom(g).name!r} touches and is drawn")

    def test_the_same_moves_give_the_same_motion_without_the_look(self):
        import numpy as np

        from env.kitchen import DRAWER_FLOOR, Kitchen

        def moves(k):
            yield from k.pull_ticket()
            yield from k.open_drawer()
            yield from k.pick("egg", DRAWER_FLOOR, np.pi / 2, opening=0.06)

        dressed = Kitchen(5)
        with mock.patch("env.look.dress"):
            bare = Kitchen(5)
        for name in ("body_mass", "body_inertia", "body_ipos", "body_iquat"):
            np.testing.assert_array_equal(getattr(dressed.m, name), getattr(bare.m, name), name)
        for k in (dressed, bare):
            k.play(moves(k))
        self.assertEqual(dressed.d.time, bare.d.time)
        np.testing.assert_array_equal(dressed.d.qpos, bare.d.qpos)


if __name__ == "__main__":
    unittest.main()
