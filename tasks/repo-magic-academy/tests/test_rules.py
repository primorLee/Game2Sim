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
from haul.places import can_be_off, house_of
from haul.places.academy_alive import BALL, BESOM, BOOK, FLASK, HIGH, RESTS_S, Besoms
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

    def test_rooms_goods_and_goals_are_the_same_for_every_seed(self):
        for seed in (1, 2, 7, 100):
            other = house_of(seed)
            self.assertEqual((list(other.rooms), other.exits, other.goal), (list(HOUSE.rooms), HOUSE.exits, HOUSE.goal))
            self.assertEqual([(v.kind.name, v.worth) for v in other.valuables], [(v.kind.name, v.worth) for v in HOUSE.valuables])

    def test_every_seed_begins_elsewhere_in_their_rhythm(self):
        self.assertEqual(len({tuple(begins(seed)) for seed in range(16)}), 16)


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


class Air:
    """Just enough of a world for the besoms: what they pull at is there at once."""

    def __init__(self, seed=0, off=()):
        self.house, self.off, self.start = house_of(seed), frozenset(off), {}
        self.game = Game(self.house, off=off)
        self.poses = np.array([[*v.at, math.cos(v.yaw / 2), 0.0, 0.0, math.sin(v.yaw / 2)] for v in self.house.valuables], dtype=float)
        self.speeds = np.zeros((len(self.poses), 6))
        self.held, self.fingers_apart = None, 0.08
        self.robot, self.cart = np.array([500.0, 500.0, 0.0]), Pose(np.array([500.0, 500.0, 0.0]), np.eye(3))
        self.body = types.SimpleNamespace(fingers=0.04)
        robot = types.SimpleNamespace(grip=lambda: Pose(np.array([500.0, 500.0, 1.0]), np.eye(3)))
        self.world = types.SimpleNamespace(sim=types.SimpleNamespace(robot=robot, push=lambda *_: None))
        self.besoms = Besoms(self.house)
        self.besoms.hover = self._hover
        self.besoms.begin(self)

    def thing(self, row):
        return Pose.of(self.poses[row])

    def _hover(self, _, row, at, turn):
        yaw = math.atan2(turn[1, 0], turn[0, 0])
        self.poses[row] = [*(at - turn @ self.besoms.inert[row].middle), math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]

    def watch(self, seconds, row):
        """Where the middle of a besom is, every tenth of a second."""
        found = []
        for _ in range(round(10 * seconds)):
            self.besoms.act(self, 0.1)
            found.append(self.thing(row).points_out(self.besoms.inert[row].middle))
        return np.array(found)


def begins(seed):
    """After how many seconds each besom leaves its perch, and where that is."""
    air = Air(seed)
    return [*air.start["besom moves after"], *(round(float(x), 2) for row in air.besoms.rows for x in air.thing(row).at[:2])]


class TheTestedRule(unittest.TestCase):
    """And what changes when it is switched off."""

    def test_a_besom_flies_to_the_other_perch_and_rests_there(self):
        air = Air()
        row = air.besoms.rows[0]
        at = air.watch(70, row)
        first, rests = at[0], np.linalg.norm(np.diff(at[:, :2], axis=0), axis=1) < 1e-3
        self.assertTrue(rests[: round(10 * RESTS_S) - 5].all())
        self.assertGreater(np.linalg.norm(at - first, axis=1).max(), 1.5)
        self.assertLess(abs(at[:, 2] - HIGH).max(), 0.02)
        self.assertGreater(rests.sum(), 10 * 1.5 * RESTS_S)  # a second rest has begun, somewhere else

    def test_it_tells_how_long_it_will_rest(self):
        air = Air()
        row = air.besoms.rows[0]
        self.assertAlmostEqual(air.besoms.rest(row), RESTS_S)
        air.watch(5, row)
        self.assertAlmostEqual(air.besoms.rest(row), RESTS_S - 5, places=5)

    def test_without_the_rule_it_stays_where_it_is(self):
        air = Air(off=[RULE])
        row = air.besoms.rows[0]
        at = air.watch(70, row)
        self.assertLess(np.linalg.norm(at - at[0], axis=1).max(), 1e-6)

    def test_what_stands_still_is_not_enough_for_both_docks(self):
        still = sum(thing.worth for thing in HOUSE.valuables if thing.kind.name not in (BESOM, BOOK, BALL, FLASK))
        self.assertLess(still, 2 * HOUSE.goal)


if __name__ == "__main__":
    unittest.main()
