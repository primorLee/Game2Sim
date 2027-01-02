"""The rules, without a simulator: things and the robot are put somewhere, and the game is asked what it thinks of that."""

import math
import types
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401  the shapes of the house need it
except ImportError:
    raise unittest.SkipTest("needs numpy and scipy")

import env as _  # noqa: F401  it tells Python where haul is
from haul.game import Game, State
from haul.house import PLATFORM
from haul.house import solids
from haul.perils import Noise, Pits, Sight
from haul.places import can_be_off, house_of
from haul.places.mine import BRONCO_AT, CHASM_X, KICKS, LANE, NICHE, NICHES, Bronco
from haul.rules import DELICATE, GLASS, NORMAL, loss, strength
from haul.turns import Pose

HOUSE = house_of(0)
RULE = next(iter(can_be_off()))
AWAY = Pose(np.array([*HOUSE.truck, 0.0]), np.eye(3))  # the cart, in the truck
OUT_OF_REACH = np.array([500.0, 500.0])


def places(house):
    return [(thing.kind.name, *np.round(thing.at, 6), round(float(thing.yaw), 6)) for thing in house.valuables]


class Seeds(unittest.TestCase):
    def test_the_same_seed_gives_the_same_house(self):
        self.assertEqual(places(house_of(3)), places(house_of(3)))

    def test_other_seeds_lay_the_ore_differently(self):
        self.assertNotEqual(places(house_of(1)), places(HOUSE))

    def test_rooms_goods_and_goals_are_the_same_for_every_seed(self):
        for seed in (1, 2, 7, 100):
            other = house_of(seed)
            self.assertEqual((list(other.rooms), other.exits, other.goal), (list(HOUSE.rooms), HOUSE.exits, HOUSE.goal))
            self.assertEqual([(v.kind.name, v.worth) for v in other.valuables], [(v.kind.name, v.worth) for v in HOUSE.valuables])

    def test_every_seed_has_the_horse_elsewhere_in_the_tunnel(self):
        starts = [Bronco.starts_at(seed) for seed in range(16)]
        self.assertEqual(starts[0], (BRONCO_AT[0], 0.0, "watches"))
        self.assertEqual(len({x for x, *_ in starts}), 16)
        self.assertEqual({does for *_, does in starts[1:]}, {"trots"})


class Bumps(unittest.TestCase):
    def test_how_hard_a_bump_is(self):
        self.assertEqual([strength(jolt, NORMAL) for jolt in (0.74, 0.76, 1.01, 1.26)], [None, "light", "medium", "heavy"])

    def test_fragile_things_feel_more(self):
        self.assertEqual([strength(0.40, tough) for tough in (NORMAL, DELICATE, GLASS)], [None, None, "light"])
        self.assertEqual(strength(0.65, GLASS), "heavy")

    def test_what_a_bump_costs(self):
        self.assertAlmostEqual(loss(1000, "medium", NORMAL), 50)
        self.assertAlmostEqual(loss(1000, "medium", GLASS), 500)
        self.assertAlmostEqual(loss(1000, "heavy", GLASS), 1000)


class Case(unittest.TestCase):
    """A game in which nothing moves by itself."""

    def setUp(self):
        self.begin()

    def begin(self, off=()):
        self.game = Game(HOUSE, off=off)
        self.poses = np.array([[*v.at, 1.0, 0.0, 0.0, 0.0] for v in HOUSE.valuables], dtype=float)
        self.pressed = np.zeros(len(HOUSE.buttons), dtype=bool)

    def wait(self, seconds, robot=OUT_OF_REACH):
        count = len(self.poses)
        for _ in range(round(seconds / 0.01)):
            self.game.tick(0.01, State(self.poses, np.zeros(count), np.zeros(count, dtype=bool), AWAY, self.pressed, robot))

    def put_on(self, dock, rows):
        """Into the middle of a platform, all in one place. Without a simulator nothing is in the way."""
        middle = HOUSE.rooms[HOUSE.exits[dock]].middle
        for row in rows:
            corners = np.concatenate([part.mesh[0] for part in HOUSE.valuables[row].kind.model])[:, :2]
            self.poses[row, :3] = [*(middle - (corners.min(axis=0) + corners.max(axis=0)) / 2), 0.10]

    def press(self, button, robot=OUT_OF_REACH):
        self.pressed[button] = True
        self.wait(0.05, robot)
        self.pressed[button] = False
        self.wait(0.05, robot)

    def rows_worth(self, dollars, leave_out=()):
        rows = []
        for row in np.argsort([-v.worth for v in HOUSE.valuables]):
            if row not in leave_out and sum(HOUSE.valuables[r].worth for r in rows) < dollars:
                rows.append(int(row))
        return rows


class TheDocks(Case):
    def test_a_dock_waits_for_its_goal(self):
        self.put_on(0, [int(np.argmin([thing.worth for thing in HOUSE.valuables]))])
        self.press(0)
        self.wait(6.0)
        self.assertEqual((self.game.stages[0], self.game.delivered), ("active", 0.0))

    def test_the_press_comes_down_after_four_and_a_half_seconds(self):
        self.put_on(0, self.rows_worth(HOUSE.goal))
        self.press(0)
        self.wait(4.2)
        self.assertEqual(self.game.stages[0], "closing")
        self.wait(0.4)
        self.assertEqual(self.game.stages[0], "done")

    def test_what_is_too_much_for_one_dock_does_not_count_for_the_other(self):
        self.put_on(0, self.rows_worth(2 * HOUSE.goal))
        self.press(0)
        self.wait(5.0)
        self.assertGreaterEqual(self.game.delivered, 2 * HOUSE.goal)
        self.press(-1, np.array(HOUSE.truck))
        self.assertIsNone(self.game.outcome)
        self.assertLessEqual(self.game.score(), 50.0)

    def test_both_docks_and_the_truck_win(self):
        first = self.rows_worth(HOUSE.goal)
        for dock, rows in enumerate((first, self.rows_worth(HOUSE.goal, first))):
            self.put_on(dock, rows)
            self.press(dock)
            self.wait(5.0)
        self.press(-1)  # somebody else than the robot in the truck presses it
        self.assertIsNone(self.game.outcome)
        self.press(-1, np.array(HOUSE.truck))
        self.assertEqual((self.game.outcome, self.game.score()), ("won", 100.0))

    def test_without_their_rule_the_truck_leaves_before_the_docks_are_done(self):
        self.press(-1, np.array(HOUSE.truck))
        self.assertIsNone(self.game.outcome)
        self.begin(off=["docks_come_first"])
        self.press(-1, np.array(HOUSE.truck))
        self.assertEqual(self.game.outcome, "won")

    def test_what_is_pressed_through_a_wall_is_broken(self):
        self.poses[0, :2] = 500.0, 500.0
        self.wait(0.01)
        last = self.game.events[-1]
        self.assertEqual((last.what, last.note), ("broken", "through a wall"))  # env.trial looks for this note


class TheTestedRule(unittest.TestCase):
    """And what changes when it is switched off."""

    SIGHT = Sight(solids(HOUSE))

    def world(self, *robot, off=(), noises=()):
        """The horse at its end of the tunnel, and the robot somewhere."""
        return types.SimpleNamespace(poses=np.array([[*BRONCO_AT, 0.0, 1.0, 0.0, 0.0, 0.0]]), robot=np.array([*robot, 0.0]), sight=self.SIGHT, noises=list(noises), off=frozenset(off))

    def notices(self, *robot, **more):
        horse = Bronco()
        horse.row, horse._noticed_s = 0, 0.0
        return horse.notices(self.world(*robot, **more))

    def test_it_sees_the_robot_in_the_tunnel(self):
        for x in (6.0, 12.0, 18.0):
            self.assertTrue(self.notices(x, BRONCO_AT[1]))

    def test_it_does_not_see_the_robot_in_a_niche(self):
        for x, side in NICHES:
            way = {"n": 1, "s": -1}[side]
            self.assertFalse(self.notices(x, BRONCO_AT[1] + way * (LANE + NICHE / 2)))

    def test_it_hears_what_falls_in_the_tunnel(self):
        self.assertTrue(self.notices(500.0, 500.0, noises=[Noise(np.array([12.0, 12.0]), 8.0, "bump")]))
        self.assertFalse(self.notices(500.0, 500.0, noises=[Noise(np.array([12.0, 6.0]), 8.0, "bump")]))

    def test_without_the_rule_it_notices_nothing(self):
        self.assertFalse(self.notices(12.0, BRONCO_AT[1], off=[RULE], noises=[Noise(np.array([12.0, 12.0]), 8.0, "bump")]))

    def test_two_hits_are_the_end(self):
        game = Game(HOUSE)
        game.hurt(KICKS, "bronco")
        self.assertIsNone(game.outcome)
        game.hurt(KICKS, "bronco")
        self.assertEqual(game.outcome, "dead")


class TheChasm(unittest.TestCase):
    def ends(self, x, y):
        pits, game = Pits(), Game(HOUSE)
        pits.begin(types.SimpleNamespace(house=HOUSE))
        pits.judge(types.SimpleNamespace(robot=np.array([x, y, 0.0]), game=game), 0.01)
        return game.outcome

    def test_whoever_drives_over_it_falls(self):
        self.assertEqual(self.ends(sum(CHASM_X) / 2, 6.0), "fell")
        self.assertIsNone(self.ends(CHASM_X[0] - 0.05, 6.0))


if __name__ == "__main__":
    unittest.main()
