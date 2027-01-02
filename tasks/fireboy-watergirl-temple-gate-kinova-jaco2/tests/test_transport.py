"""Exercise the actual per-substep possession and release detector without Kit."""

import unittest

from analysis.audit import passage_clearance
from env.detectors import Detectors
from env.fixtures import BASIN_Z, INDEX, PLINTH_Z
from env.layout import build
from env.robot import BASE_START, BED_START, pads
from env.rules import BASINS, GEMS, Game
from policies import plans


class Contacts(list):
    def __getitem__(self, key):
        if isinstance(key, tuple):
            i, column = key
            return super().__getitem__(i)[column]
        return super().__getitem__(key)


class Transport(unittest.TestCase):
    def setUp(self):
        self.layout = build(0)
        self.stations = self.layout["stations"]
        self.game = Game()
        self.sensor = Detectors(self.layout, self.game)
        self.dt = 0.005
        self.poses = [[*self.stations[g], PLINTH_Z, 1, 0, 0, 0] for g in GEMS]
        self.vel = Contacts([[0.0] * 6 for _ in GEMS])
        self.forces = Contacts([[0.0] * (BED_START + len(BASINS)) for _ in GEMS])

    def sample(self, n=1):
        for _ in range(n):
            self.game.tick(self.dt)
            self.sensor._hands(self)

    def lift(self, i=0):
        self.poses[i][2] = PLINTH_Z + 0.12
        self.forces[i][pads(i % 2)] = (9, 4, 5)
        self.sample(60)
        self.assertIn(GEMS[i], self.game.lifted)
        self.assertNotIn(GEMS[i], self.game.gems)

    def set_down(self, i=0, tray=0, height=0):
        self.poses[i][:3] = [*self.stations[BASINS[tray]], BASIN_Z + height]
        self.forces[i][:BASE_START] = [0] * BASE_START
        self.forces[i][BED_START + tray] = 3.4335
        self.sample()

    def test_each_bed_has_a_separate_filter_and_settle_clock(self):
        for i in range(6):
            self.lift(i)
            self.set_down(i, i)
            self.sample(48)
            self.assertEqual(self.game.source_score, i)
            self.sample()
            self.assertEqual(self.game.source_score, i + 1)
        self.assertEqual(self.game.gems, set(GEMS))
        self.assertFalse(self.game.completed)
        self.forces[5][BED_START + 5] = 0
        self.sample()
        self.assertEqual(self.game.gems, set(GEMS[:-1]))
        self.assertEqual(self.game.events[-1]["event"], "gem_removed")

    def test_pose_and_support_alone_never_qualify(self):
        self.set_down()
        self.sample(100)
        self.assertFalse(self.game.gems)

    def test_contact_on_the_wrong_bed_rejected(self):
        self.lift()
        self.set_down(tray=2)
        self.sample(100)
        self.assertFalse(self.game.gems)
        self.assertFalse(self.sensor.delivered)

    def test_support_from_another_bed_cannot_be_substituted(self):
        self.lift()
        self.set_down()
        self.forces[0][BED_START : BED_START + 2] = (0, 3.4335)
        self.sample(60)
        self.assertFalse(self.game.gems)

    def test_throw_or_early_release_then_land_is_not_a_carry(self):
        self.lift()
        self.set_down(height=0.041)
        self.set_down()
        self.sample(100)
        self.assertFalse(self.game.gems)
        self.assertFalse(self.sensor.delivered)

    def test_regripping_after_pad_loss_needs_a_fresh_continuous_lift(self):
        self.lift()
        self.forces[0][1] = 0.0
        self.sample()
        self.forces[0][1] = 30.0
        self.sample(59)
        self.set_down()
        self.sample(100)
        self.assertFalse(self.game.gems)

    def test_new_touch_or_motion_restarts_dwell_from_zero(self):
        self.lift()
        self.set_down()
        self.sample(42)
        self.forces[0][3] = 0.3
        self.sample()
        self.forces[0][3] = 0.0
        self.sample(31)
        self.vel[0][1] = 0.03
        self.sample()
        self.vel[0][1] = 0.0
        self.sample(49)
        self.assertFalse(self.game.gems)
        self.sample()
        self.assertEqual(self.game.gems, {GEMS[0]})

    def test_two_of_three_pads_cannot_earn_a_lift(self):
        self.poses[0][2] += 0.12
        for missing in range(3):
            self.forces[0][pads(0)] = (9, 4, 5)
            self.forces[0][missing] = 0.0
            self.sample(80)
            self.assertFalse(self.game.lifted)
            self.assertIsNone(self.sensor.carriers[0])

    def test_wrong_lift_is_fatal_on_the_first_high_step(self):
        self.poses[4][2] += 0.1
        self.forces[4][pads(1)] = (9, 4, 5)
        self.sample()
        self.assertEqual(self.game.loss_reason, "wrong_element_gem")


class Passage(unittest.TestCase):
    def test_crystal_clears_side_and_top_for_the_whole_crossing(self):
        layout = build(0)
        x, y, width = layout["doors"]["gate_a"]

        def at(dx=0, dy=0, height=1.82):
            # Only the crystal foot and gate bottom enter the conservative bound.
            return {
                "bodies": {0: (x + dx, y + dy, 1.03), INDEX["gate_a"]: (x, y, height)}
            }

        def test_path(*samples):
            return passage_clearance(layout, 0, samples, "win")

        self.assertGreater(test_path(at(-0.1), at(), at(0.1)), 0.50)
        for path in [
            (at(-0.3), at(0.3)),
            (at(-0.17, width / 2 - 0.05), at()),
            (at(), at(0.1, height=1.10)),
        ]:
            with self.assertRaises(ValueError):
                test_path(*path)

    def test_guarded_throat_and_sump_have_different_axes(self):
        layout = build(2)
        x, y, _ = layout["wings"][0]
        self.assertGreater(
            passage_clearance(layout, 2, [{"bodies": {2: (x, y, 1)}}], "win"), 0
        )
        x, y, _ = layout["doors"]["bypass"]
        frames = [{"bodies": {0: (x, y, 1)}}]
        self.assertGreater(passage_clearance(layout, 0, frames, "bypass"), 0)


class Route:
    """Expand the two real policy functions into ordered per-robot motion requests."""

    def __init__(self, layout, i):
        self.index = i
        self.layout = layout
        self.stations = layout["stations"]
        self.q = [*layout["robots"][i], 0]
        self.orders = []

    def __getattr__(self, method):
        def order(*args):
            if method == "drive_to" or method == "carry_to":
                self.q[:2] = args[:2]
            self.orders.append((method, args))
            yield method

        return order


class Routes(unittest.TestCase):
    over = False

    def run_pair(self, *routes):
        for route in routes:
            list(route)

    def expand(self, plan, seed):
        from types import SimpleNamespace

        layout = build(seed)
        arms = [Route(layout, i) for i in range(2)]
        plan(SimpleNamespace(survey=layout, arms=arms, run=self.run_pair, over=False))
        return [[cmd for cmd in jaco.orders if cmd[0] != "wait"] for jaco in arms]

    def test_rush_changes_no_motor_goal_on_either_robot(self):
        for seed in range(160):
            win = self.expand(plans.cooperate_and_hold, seed)
            rush = self.expand(plans.rush_without_holding, seed)
            self.assertEqual(win, rush, seed)
            for route in win:
                self.assertEqual(sum(k == "deposit" for k, _ in route), 3)
                self.assertEqual(sum(k == "grasp" for k, _ in route), 3)
