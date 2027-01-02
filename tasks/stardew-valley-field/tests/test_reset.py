"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Reset(unittest.TestCase):
    def start(self, seed):
        from env.world import World  # imported here, so that this file loads without the simulator
        return World(seed).start

    def test_the_same_seed_gives_the_same_start(self):
        self.assertEqual(self.start(0), self.start(0))
        self.assertNotEqual(self.start(0), self.start(1))

    def test_nothing_happens_while_nobody_acts(self):
        from env.world import World
        w = World(3)
        w.wait(60)
        self.assertEqual((w.game.events, w.game.score, w.bumps), ([], 0.0, 0))
        for i, body in w.crop.items():
            for now, before in zip(w.d.body(body).xpos, w.start[i]):
                self.assertAlmostEqual(now, before, delta=0.002)

    def test_a_ripe_root_has_to_be_pulled_out(self):
        from env.world import World
        for pull, comes in ((15, False), (45, True)):  # N upward on the stem, against a weight of 2.5 N
            w = World(3)
            crop = w.lay["ripe"][0]
            body = w.d.body(w.crop[crop])
            body.xfrc_applied[2] = pull
            w.wait(0.4)
            self.assertEqual(body.xpos[2] - w.start[crop][2] > .05, comes, pull)

    def test_a_parsnip_counts_as_harvested_only_out_of_the_soil(self):
        from env.world import GRIP, SET, STAND, World
        w = World(3)
        crop = w.lay["ripe"][0]
        x, y, yaw = w.lay["crops"][crop]
        px, py = w.lay["plots"][crop]
        w.go(px, py - STAND)
        w.glide({"far": w.face(x, y), "wrist": (yaw - w.ref["yaw"] + .785) % 1.571 - .785}, 0.3, 0.8)
        w.hand(SET + GRIP)
        w.grip(True)
        w.wait(0.5)
        self.assertEqual(w.game.events, [])
        w.hand(0.4)
        self.assertEqual([e["event"] for e in w.game.events], ["harvested"])

    def test_a_young_plant_bends_and_comes_up_again(self):
        from env.world import SOIL, World
        w = World(3)
        plot = w.lay["dry"][0]
        x, y = w.lay["plots"][plot]
        w.go(x, y - .65)
        w.ref["fingers"] = 0.0
        w.glide({"far": w.face(x, y) - .12}, .3, .8)
        plant, up = w.d.body(f"young{plot}"), []
        w.hand(SOIL + .06)
        for far in (.10, -.12):  # forward against the plant, and back
            w.glide({"far": w.ref["far"] + far}, .1, .5)
            up.append(plant.xmat[8])
        w.wait(1)
        self.assertLess(up[0], .97)  # cosine of the lean
        self.assertGreater(plant.xmat[8], .999)

    def test_the_can_goes_into_the_hand_and_back_onto_its_holder(self):
        from env.world import HOLDER, World
        w = World(3)
        w.take_can()
        self.assertGreater(w.d.body("can").xpos[2], .5)
        w.stow_can()
        self.assertAlmostEqual(w.d.body("can").xpos[2], HOLDER[2], delta=.01)
        self.assertGreater(w.d.body("can").xmat[8], .999)
        self.assertEqual(w.bumps, 0)

    def test_the_button_fills_nothing_while_the_can_stands_on_the_robot(self):
        from env.world import PRESS_TOP, STAND, World
        w = World(3)
        x, y = w.lay["pump"]
        w.go(x + STAND, y)
        far = w.face(x, y)
        w.ref["fingers"] = 0.0
        w.reach(far=far)
        w.reach(.4, high=PRESS_TOP - .01)
        w.wait(0.6)
        self.assertGreater(w.d.qpos[w.q["button"]], .025)
        self.assertEqual(w.game.events, [])

    def test_the_pump_fills_the_can_under_its_spout(self):
        from env.world import World
        w = World(3)
        w.take_can()
        w.refill()
        self.assertEqual(([e["event"] for e in w.game.events], w.game.can), (["refilled"], 3))

    def test_the_fence_and_the_pond_stop_the_robot(self):
        from env.world import World
        for goal in ((0.0, -4.0), (-3.5, -1.6)):
            w = World(3)
            if goal[0]:  # up the left side and into the pond
                w.drive(-4.0, -1.6)
                goal = (-4.0, 3.5)
            w.drive(*goal)
            x, y = w.d.body("base").xpos[:2]
            self.assertGreater(w.bumps, 0)
            self.assertGreater(abs(x - goal[0]) + abs(y - goal[1]), 0.5)


if __name__ == "__main__":
    unittest.main()
