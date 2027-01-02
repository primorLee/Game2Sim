"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Reset(unittest.TestCase):
    def world(self, seed=3, **more):
        from env.world import World  # imported here, so that this file loads without the simulator
        return World(seed, **more)

    def events(self, w):
        return [e["event"] for e in w.game.events]

    def test_the_same_seed_gives_the_same_start(self):
        self.assertEqual(self.world(3).start, self.world(3).start)
        self.assertNotEqual(self.world(3).start, self.world(6).start)

    def test_nothing_happens_while_nobody_acts(self):
        from env.layout import props
        w = self.world()
        w.wait(30)
        self.assertEqual((w.game.events, w.game.score, w.bumps), ([], 0, 0))
        bodies = w.pot + [w.m.body(p[0]).id for p in props(w.lay)]
        for body, before in zip(bodies, w.start["pots"] + w.start["loose"]):
            for a, b in zip(w.d.xpos[body], before):
                self.assertAlmostEqual(a, b, delta=.01)

    def test_one_pot_from_the_table_to_the_window(self):
        w = self.world()
        w.load(0)
        self.assertEqual((self.events(w), w.on_stove[0], w.lamps()[0]), (["started"], 0, "raw"))
        w.wait(w.game.ready_at(0) - w.game.seconds + .1)
        self.assertEqual(w.lamps()[0], "warm")
        w.serve(0)
        w.wait(.5)
        self.assertEqual((self.events(w), w.game.score, w.bumps), (["started", "taken", "served"], w.game.gives(0, "warm"), 0))

    def test_only_friction_holds_the_pot(self):
        w = self.world()
        w.lift(w.lay["rack"][0])
        self.assertGreater(w.d.xpos[w.pot[0]][2], .9)
        self.assertGreater(w.d.xmat[w.pot[0]][8], .99)
        w.go(0, back=True)
        w.go(w.lay["rack"][0] + w.lay["side"] * .33)  # in front of the gap between the table and the first stove
        w.glide({"y": w.ref["y"] - .11}, .3, .6)  # back, until nothing is below the pot
        w.grip(False)
        w.wait(1)
        self.assertEqual(self.events(w), ["tipped"])
        self.assertLess(w.d.xpos[w.pot[0]][2], .5)

    def test_a_button_without_a_pot_starts_nothing(self):
        w = self.world()
        w.press(w.lay["stoves"][0])
        self.assertEqual((w.game.events, w.bumps), ([], 0))
        w.lift(w.lay["rack"][0])
        w.set_down(w.lay["stoves"][0])
        w.wait(1)
        self.assertEqual(w.game.events, [], "the press before does not count for the pot")

    def test_the_furniture_stops_the_robot_and_is_noticed(self):
        w = self.world()
        w.glide({"y": .6}, .3, .6)
        w.wait(1)
        self.assertGreater(w.bumps, 0)
        self.assertLess(w.d.body("base").xpos[1], -.2)

    def test_the_drives_have_their_limits(self):
        w = self.world()
        for name, most in (("x", 300), ("y", 300), ("yaw", 120)):
            self.assertEqual(w.m.actuator(name).forcerange[1], most)


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Look(unittest.TestCase):
    """The look must not change the physics."""

    def test_what_is_only_seen_weighs_nothing_and_cannot_be_touched(self):
        from env import look
        from env.world import World
        plain, drawn = World(3).m, World(3, look=look).m
        self.assertGreater(drawn.ngeom, plain.ngeom)
        seen = drawn.geom_group == 2
        self.assertFalse(drawn.geom_contype[seen].any() or drawn.geom_conaffinity[seen].any())
        self.assertEqual(plain.body_mass.tolist(), drawn.body_mass.tolist())
        self.assertEqual(plain.body_inertia.tolist(), drawn.body_inertia.tolist())


if __name__ == "__main__":
    unittest.main()
