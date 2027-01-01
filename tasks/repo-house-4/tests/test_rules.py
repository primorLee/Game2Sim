"""The rules, without a simulator: things and the robot are put somewhere, and the game is asked what it thinks of that."""

import unittest

try:
    import numpy as np
    import scipy  # noqa: F401  the shapes of the house need it
except ImportError:
    raise unittest.SkipTest("needs numpy and scipy")

import env as _  # noqa: F401  it tells Python where haul is
from haul.game import Game, State
from haul.house import PLATFORM
from haul.places import can_be_off, docks, house_of
from haul.rules import DELICATE, GLASS, NORMAL, loss, strength
from haul.tours import share_out
from haul.turns import Pose

HOUSE = house_of(0)
DOCKS = range(len(HOUSE.exits))
RULE = next(iter(can_be_off()))
AWAY = Pose(np.array([*HOUSE.truck, 0.0]), np.eye(3))  # the cart, in the truck
OUT_OF_REACH = np.array([500.0, 500.0])


def goods(house):
    return [(thing.kind.name, thing.worth, *np.round(thing.at, 6)) for thing in house.valuables]


class Seeds(unittest.TestCase):
    def test_the_same_seed_gives_the_same_house(self):
        self.assertEqual(goods(house_of(0)), goods(HOUSE))

    def test_another_seed_gives_another_house(self):
        other = house_of(1)
        self.assertNotEqual(goods(other), goods(HOUSE))
        self.assertEqual(len(other.exits), len(HOUSE.exits))

    def test_every_dock_has_a_name(self):
        self.assertEqual(len(docks()), len(HOUSE.exits))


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

    def wait(self, seconds, robot=OUT_OF_REACH, jolts=None):
        count = len(self.poses)
        for _ in range(round(seconds / 0.01)):
            felt, jolts = np.zeros(count) if jolts is None else jolts, None
            self.game.tick(0.01, State(self.poses, felt, np.zeros(count, dtype=bool), AWAY, self.pressed, robot))

    def put_on(self, dock, rows, aside=0.0):
        """Into the middle of a platform, or so far beside it, all in one place. Without a simulator nothing is in the way."""
        middle = HOUSE.rooms[HOUSE.exits[dock]].middle
        for row in rows:
            self.poses[row, :3] = [middle[0] + aside, middle[1], 0.10]

    def press(self, button, robot=OUT_OF_REACH):
        self.pressed[button] = True
        self.wait(0.05, robot)
        self.pressed[button] = False
        self.wait(0.05, robot)

    def shares(self, share=1.0):
        """Things for every dock, worth what it wants."""
        worth = {row: float(thing.worth) for row, thing in enumerate(HOUSE.valuables)}
        rooms = {row: HOUSE.room_at(thing.at) for row, thing in enumerate(HOUSE.valuables)}
        return share_out(worth, rooms, {dock: share * HOUSE.quota for dock in DOCKS}, HOUSE.exits, lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]))


class TheDocks(Case):
    def test_a_dock_waits_for_its_goal(self):
        cheap = int(np.argmin([thing.worth for thing in HOUSE.valuables]))
        self.put_on(0, [cheap])
        self.press(0)
        self.wait(6.0)
        self.assertEqual((self.game.stages[0], self.game.delivered), ("active", 0.0))

    def test_the_press_comes_down_after_four_and_a_half_seconds(self):
        self.put_on(0, self.shares()[0])
        self.press(0)
        self.wait(4.2)
        self.assertEqual(self.game.stages[0], "closing")
        self.wait(0.4)
        self.assertEqual(self.game.stages[0], "done")

    def test_all_docks_and_the_truck_win(self):
        for dock, rows in self.shares().items():
            self.put_on(dock, rows)
            self.press(dock)
            self.wait(5.0)
        self.press(-1)  # somebody else than the robot in the truck presses it
        self.assertIsNone(self.game.outcome)
        self.press(-1, np.array(HOUSE.truck))
        self.assertEqual((self.game.outcome, self.game.score()), ("won", 100.0))

    def test_the_truck_does_not_leave_before_all_docks_are_done(self):
        """This is what the shortcut tries."""
        self.put_on(0, self.shares()[0])
        self.press(0)
        self.wait(5.0)
        self.press(-1, np.array(HOUSE.truck))
        self.assertIsNone(self.game.outcome)
        self.assertLess(self.game.score(), 100.0)

    def test_what_is_pressed_through_a_wall_is_broken(self):
        self.poses[0, :2] = 500.0, 500.0
        self.wait(0.01)
        last = self.game.events[-1]
        self.assertEqual((last.what, last.note), ("broken", "through a wall"))  # env.trial looks for this note


class TheTestedRule(Case):
    """And what changes when it is switched off."""

    def fill_the_first(self):
        """With everything that is worth most, far more than it wants. Returns what that is too much."""
        rows = np.argsort([-thing.worth for thing in HOUSE.valuables])[:6]
        self.put_on(0, rows)
        self.press(0)
        self.wait(5.0)
        return sum(HOUSE.valuables[row].worth for row in rows) - HOUSE.quota

    def test_the_next_dock_wants_as_much_as_before(self):
        self.assertGreater(self.fill_the_first(), HOUSE.quota)
        self.assertEqual(self.game.wants(1), HOUSE.quota)

    def test_without_the_rule_the_rest_counts_for_the_next_docks(self):
        self.begin([RULE])
        rest = self.fill_the_first()
        self.assertEqual(self.game.wants(1), 0.0)
        self.press(1)
        self.wait(5.0)
        self.assertEqual(self.game.stages[1], "done")
        self.assertAlmostEqual(self.game.wants(2), max(2 * HOUSE.quota - rest, 0.0))


if __name__ == "__main__":
    unittest.main()
