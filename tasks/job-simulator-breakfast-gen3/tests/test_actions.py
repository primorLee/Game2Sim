"""Each physical action in the kitchen, with the detectors of env/trial.py: every event comes once when it should,
and never when it should not. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec


def watch(seed, plan, then_s=1.0):
    """Plays a plan like those of policies/plans.py, one move per control tick, with the detectors and the rules,
    then lets then_s pass. Returns the game, the kitchen, and the start."""
    from env.kitchen import SUBSTEPS, TICK_S, Kitchen
    from env.rules import Game
    from env.trial import Detectors

    game, k = Game(), Kitchen(seed)
    k.game = game
    start, look = k.start(), Detectors(k, game)

    def tick():
        for _ in range(SUBSTEPS):
            k.step()
            look.every_step()
        look.every_tick(TICK_S)
        game.tick(TICK_S)

    for _ in plan(k):
        tick()
    for _ in range(round(then_s / TICK_S)):
        tick()
    return game, k, start


def names(game):
    return [e["event"] for e in game.events]


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Actions(unittest.TestCase):
    def test_the_ticket_and_the_dial_come_once(self):
        def moves(k):
            yield from k.pull_ticket()
            yield from k.turn_dial()
        game, k, _ = watch(3, moves)
        self.assertEqual(names(game), ["ticket pulled", "board", "dial on", "board"])
        self.assertEqual(game.done, ["ticket", "grill on"])

    def test_a_dropped_egg_cracks_once_on_the_grill(self):
        from policies.plans import EGG_ON_GRILL, SIDE
        from env.kitchen import DRAWER_FLOOR, GRILL_TOP

        def moves(k):
            yield from k.open_drawer()
            yield from k.pick("egg", DRAWER_FLOOR, SIDE, opening=0.06)
            yield from k.drop(EGG_ON_GRILL, GRILL_TOP, SIDE)
        game, k, _ = watch(4, moves)
        self.assertEqual(names(game).count("egg hit"), 1)
        self.assertEqual(names(game).count("egg cracked"), 1)
        hit = next(e for e in game.events if e["event"] == "egg hit")
        self.assertAlmostEqual(hit["at"][2], GRILL_TOP, delta=0.01, msg="it cracks where it lands")
        self.assertEqual([e.get("item") for e in game.events if e["event"] == "on grill"], ["egg"])
        self.assertLess(k.pos("egg")[0], -1, "the whole egg is gone")

    def test_an_egg_set_down_gently_stays_whole(self):
        from policies.plans import EGG_ON_GRILL, SIDE
        from env.kitchen import DRAWER_FLOOR, GRILL_TOP

        def moves(k):
            yield from k.open_drawer()
            yield from k.pick("egg", DRAWER_FLOOR, SIDE, opening=0.06)
            yield from k.put(EGG_ON_GRILL, GRILL_TOP, SIDE)
        game, _, _ = watch(5, moves, then_s=3.0)
        self.assertNotIn("egg cracked", names(game))
        self.assertEqual(game.doneness("egg"), "whole", "a whole egg does not cook")

    def test_carrying_food_over_the_plate_is_not_plating_it(self):
        from policies.plans import SIDE
        from env.kitchen import DRAWER_FLOOR, PLATE_TOP

        def moves(k):
            yield from k.open_drawer()
            yield from k.pick("bacon", DRAWER_FLOOR, SIDE, opening=0.035, away=(0.0, -0.03))  # as in the plans
            over = list(k.plate) + [PLATE_TOP + 0.04]
            yield from k.go(over, SIDE, 0.1)  # the bacon hangs 2 cm over the plate
            yield from k.wait(2.0)
            yield from k.put(k.plate, PLATE_TOP, SIDE)
            yield from k.pick("bacon", PLATE_TOP, SIDE)
        game, _, _ = watch(6, moves)
        plate = [(e["event"], e["item"]) for e in game.events if e["event"] in ("on plate", "off plate")]
        self.assertEqual(plate, [("on plate", "bacon"), ("off plate", "bacon")])

    def test_a_hidden_bell_cannot_be_rung(self):
        def moves(k):
            yield from k.press_bell()
        game, _, _ = watch(7, moves)
        self.assertEqual(names(game), [])

    def test_a_bell_that_is_up_rings_once(self):
        def moves(k):
            k.apply({"do": "bell up"})
            yield from k.wait(1.0)
            yield from k.press_bell()
            yield from k.press_bell()
        game, _, _ = watch(8, moves)
        self.assertEqual(names(game).count("bell pressed"), 2, "two presses are two events. The rules serve only once")
        self.assertFalse(game.completed, "the order has not started")


if __name__ == "__main__":
    unittest.main()
