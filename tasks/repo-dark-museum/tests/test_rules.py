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
from haul.body import READY
from haul.game import Game, State
from haul.house import PLATFORM
from haul.house import solids
from haul.perils import Noise
from haul.places import can_be_off, house_of
from haul.places.museum import OFF, ON, Lasers, _furnished, lasers, start_of
from haul.places.museum_listener import Listener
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
        first = places(house_of(3))
        _furnished.cache_clear()  # so the museum is really built again
        self.assertEqual(first, places(house_of(3)))

    def test_rooms_goods_and_goals_are_the_same_for_every_seed(self):
        for seed in (1, 2, 7, 100):
            other = house_of(seed)
            self.assertEqual((list(other.rooms), other.exits, other.goal), (list(HOUSE.rooms), HOUSE.exits, HOUSE.goal))
            self.assertEqual([(v.kind.name, v.worth) for v in other.valuables], [(v.kind.name, v.worth) for v in HOUSE.valuables])

    def test_every_seed_begins_elsewhere_in_the_rhythm(self):
        self.assertEqual(start_of(0), (0.0, 0.0))
        self.assertEqual(len({start_of(seed) for seed in range(16)}), 16)

    def test_the_gaps_between_the_beams_stay_the_same(self):
        first = [laser.shift for laser in lasers(0) if laser.on]
        for seed in (1, 2, 7, 100):
            later = [laser.shift for laser in lasers(seed) if laser.on]
            for a, b in zip(first, later):
                self.assertAlmostEqual(math.remainder((b - a) - (later[0] - first[0]), ON + OFF), 0.0)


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


def standing(robot, off=(), noises=()):
    """Just enough of a world for the beams and the Listener: the robot stands somewhere with its arm folded."""
    game = Game(HOUSE, off=off)
    nobody = Pose(np.array([500.0, 500.0, 0.0]), np.eye(3))
    return types.SimpleNamespace(game=game, off=frozenset(off), house=HOUSE, robot=np.array([*robot, 0.0, 0.07, *READY[:7]]), cart=nobody, grips=False, held=None, noises=list(noises))


class TheTestedRule(unittest.TestCase):
    """And what changes when it is switched off."""

    def stand(self, name, state, off=()):
        """In the middle of some beams, for a moment in which they are on or off."""
        beams = Lasers(0)
        laser = next(laser for laser in beams.lasers if laser.name == name)
        world = standing(laser.middle, off)
        world.game.time = next(time for time in np.arange(0.5, 31, 0.5) if laser.state(time) == state)
        beams.begin(world)
        for _ in range(4):
            beams.judge(world, 0.01)
        return world

    def test_a_beam_costs_health_and_rings_an_alarm(self):
        world = self.stand("hall_door", "on")
        self.assertEqual(world.game.health, 100 - Lasers.COSTS)
        self.assertEqual([noise.what for noise in world.noises], ["alarm"])

    def test_it_costs_nothing_while_the_beam_is_off(self):
        self.assertEqual(self.stand("hall_door", "off").game.health, 100)
        self.assertEqual(self.stand("hall_door", "soon").game.health, 100)

    def test_some_beams_never_go_out(self):
        on = {laser.name for laser in lasers(0) if not laser.on}
        self.assertEqual(len(on), 6)
        self.assertEqual(self.stand("gallery_door", "on").game.health, 100 - Lasers.COSTS)

    def test_without_the_rule_they_are_only_light(self):
        world = self.stand("hall_door", "on", [RULE])
        self.assertEqual((world.game.health, world.noises), (100, []))


class TheListener(unittest.TestCase):
    def setUp(self):
        self.listener = Listener()
        self.listener.row, self.listener.dull = 0, -math.inf

    def hears(self, *noises, time=0.0):
        world = standing((500.0, 500.0), noises=noises)
        world.poses, world.game.time = np.array([[0.0, 5.4, 0.0, 1.0, 0.0, 0.0, 0.0]]), time
        return self.listener.hears(world)

    def test_it_hears_what_is_near_enough(self):
        near, far = (Noise(np.array([x, 5.4]), 8.0, "bump") for x in (7.0, 9.0))
        self.assertIs(self.hears(near), near)
        self.assertIsNone(self.hears(far))

    def test_it_hears_the_alarm_everywhere(self):
        alarm = Noise(np.array([-6.0, 8.8]), Lasers.HEARD, "alarm")
        self.assertIs(self.hears(alarm), alarm)

    def test_it_takes_no_notice_of_the_press(self):
        self.assertIsNone(self.hears(Noise(np.array([1.0, 5.4]), 15.0, "crushed")))

    def test_after_a_blow_it_hears_nothing_for_a_while(self):
        alarm = Noise(np.array([-6.0, 8.8]), Lasers.HEARD, "alarm")
        self.listener.dull = 20.0
        self.assertIsNone(self.hears(alarm, time=19.0))
        self.assertIs(self.hears(alarm, time=21.0), alarm)

    def test_every_seed_begins_elsewhere_on_its_round(self):
        starts = {tuple(np.round(Listener(start_of(seed)[1])._first[0], 3)) for seed in range(16)}
        self.assertEqual(len(starts), 16)


if __name__ == "__main__":
    unittest.main()
