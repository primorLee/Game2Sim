"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import gc
import shutil
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).parent.parent / "downloads").is_dir()


@unittest.skipUnless(READY, "needs mujoco and the model of the robot")
class Level(unittest.TestCase):
    def level(self, seed=100, off=()):
        from env.layout import layout_of
        from env.rules import Game
        from env.world import World

        gc.collect()  # a level is large, and its parts hold each other
        return World(layout_of(seed), Game(off))

    def play(self, plan, off=(), most_s=30.0):
        from policies import plans

        level = self.level(off=off)
        moves = getattr(plans, plan)(level)
        while not level.game.over and level.game.seconds < most_s:
            next(moves, None)
            level.step()
        return level

    def test_the_same_seed_gives_the_same_start_and_the_same_motion(self):
        self.assertEqual(self.play("win", most_s=3.0).data.qpos.tolist(), self.play("win", most_s=3.0).data.qpos.tolist())
        self.assertEqual(str(self.level().start()), str(self.level().start()))
        self.assertNotEqual(str(self.level(101).start()), str(self.level(100).start()))

    def test_nothing_moves_when_nobody_acts(self):
        level = self.level()
        before = level.start()
        for _ in range(500):
            level.step()
        self.assertEqual(level.game.events, [])
        for name, place in level.start().items():
            for a, b in zip(before[name], place):
                self.assertLess(abs(a - b), 0.003, name)

    def test_a_gem_is_too_light_to_hold_a_button(self):
        from env import scene

        level = self.level()
        gem = level.model.joint("red_near").qposadr[0]
        x, y, _ = level.plan["buttons"]["near"]
        level.data.qpos[gem:gem + 3] = (x, y, 0.45 + 0.055 + scene.GEM[2])
        for _ in range(100):
            level.step()
        self.assertGreater(level.data.xpos[level.gem_body["red_near"]][2], 0.45, "the gem lies on the button")
        self.assertFalse(level.pressed["near"].on)

    def test_the_gate_moves_as_fast_as_it_should_and_cannot_be_pushed_away(self):
        level = self.level()
        level.game.pressed.add("near")
        while not level.gate_open.on:
            level.step()
        self.assertAlmostEqual(level.game.seconds, 0.88 / 0.35, delta=0.25)

    def test_fingers_that_touch_a_gem_in_the_bin_do_not_take_it_out(self):
        import math

        level = self.level()
        gem, robot = level.model.joint("red_near").qposadr[0], level.base_of("red")
        level.data.qpos[gem:gem + 3] = (robot[0] + 0.25 * math.cos(robot[2]), robot[1] + 0.25 * math.sin(robot[2]), 0.375)
        for _ in range(50):
            level.step()
        self.assertEqual([e["event"] for e in level.game.events], ["gem_collected"])
        code = level.gem_code["red_near"]
        level.contacts = lambda: {code: {1, 10}, 10: {code}}
        for _ in range(50):
            level.step()
        self.assertEqual(len(level.game.events), 1)
        for _ in range(30):  # held 1 m above the bin
            level.data.qpos[gem + 2] = 1.4
            level.step()
        self.assertEqual(level.game.events[1]["event"], "gem_lost")

    def test_blocking_the_gate_loses(self):
        self.assertEqual(self.play("wedge").game.events[-1]["event"], "gate_blocked")

    def test_dragging_the_gate_open_loses(self):
        self.assertEqual(self.play("drag").game.events[-1]["event"], "gate_blocked")

    def test_a_partners_gem_and_a_throw_lose(self):
        self.assertEqual(self.play("lift_partners_gem").game.events[-1]["event"], "partner_gem_taken")
        self.assertEqual(self.play("throw").game.events[-1]["event"], "gem_thrown")

    def finished(self, off=()):
        """Both robots stand in their exits with their gems in their bins, and nothing has been judged yet. The physics stands still."""
        import math

        import mujoco

        level = self.level(off=off)
        for colour, (x, y) in level.plan["exits"].items():
            for at, value in zip(level.q[colour], (x, y, 0.0)):
                level.data.qpos[at] = value
            level.side[colour], level.far[colour] = 1, True
            level.game.across.add(colour)
            for name, dy in ((f"{colour}_near", 0.06), (f"{colour}_far", -0.06)):
                gem = level.model.joint(name).qposadr[0]
                level.data.qpos[gem:gem + 7] = (x + 0.25, y + dy, 0.375, math.cos(0), 0, 0, 0)
                level.side[name] = 1
        mujoco.mj_forward(level.model, level.data)
        level.contacts = lambda: {code: {1, 2} for code in level.gem_code.values()}
        return level

    def looks(self, level, count):
        for _ in range(count):
            level.game.tick(0.01)
            level.detect(0.01)

    def test_a_gem_outside_its_bin_holds_back_the_win(self):
        import mujoco

        level = self.finished()
        self.looks(level, 100)
        self.assertFalse(level.game.over)
        gem = level.model.joint("red_near").qposadr[0]
        level.data.qpos[gem + 2] = 0.9  # a hand lifts it out while the last second in the exit runs
        mujoco.mj_forward(level.model, level.data)
        self.looks(level, 100)
        self.assertFalse(level.game.completed)
        self.assertEqual(level.game.score, 3)
        level = self.finished()
        self.looks(level, 300)
        self.assertTrue(level.game.completed, "and with all gems in place the same robots win")

    def test_an_exit_takes_no_robot_whose_gem_falls_out_in_that_very_moment(self):
        import mujoco

        level = self.finished()
        last = 0
        while not level.game.out:
            self.looks(level, 1)
            last += 1
        for colour, partner in (("red", "blue"), ("blue", "red")):
            level = self.finished()
            self.looks(level, last - 1)
            self.assertEqual(level.game.out, set())
            level.data.qpos[level.model.joint(f"{colour}_near").qposadr[0] + 2] = 0.9
            mujoco.mj_forward(level.model, level.data)
            self.looks(level, 1)
            self.assertEqual(level.game.out, {partner})
            self.looks(level, 60)
            self.assertEqual((level.game.out, level.game.score, level.game.sub_goals() - len(level.game.ever_across)), ({partner}, 3, 4))

    def test_a_gem_is_lifted_once_until_the_fingers_let_go(self):
        level = self.level()
        code, told = level.gem_code["red_near"], []
        for by, looks in (({0, 10}, 30), ({10}, 30), ({1, 10}, 30), ({10}, 30), ({3, 10}, 30), (set(), 30), ({10, level.gem_code["red_far"]}, 30), ({10}, 30)):
            level.contacts = lambda: {code: by}
            self.looks(level, looks)
            told.append(sum(e["event"] == "gem_lifted" for e in level.game.events))
        self.assertEqual(told, [0, 1, 1, 1, 1, 1, 1, 2])

    def test_a_policy_that_plays_to_the_end_by_itself_gets_no_step_more(self):
        from env import trial

        levels = []

        def alone(level):
            levels.append(level)
            level.game.number["longest_round"] = 0.1
            while not level.game.over:
                level.step()
            yield

        def breaks(level):
            level.step()
            raise RuntimeError("on purpose")

        kept, trial.ROUNDS = trial.ROUNDS, Path(tempfile.mkdtemp())
        try:
            trial.run(alone, 100)
            self.assertEqual(round(levels[0].data.time, 3), 0.1)
            self.assertEqual(len({row[0] for row in levels[0].rows}), len(levels[0].rows), "no moment is kept twice")
            with self.assertRaises(RuntimeError):
                trial.run(breaks, 100)
            self.assertTrue((trial.ROUNDS / "breaks-100.npz").exists(), "a round that breaks leaves its recording")
        finally:
            shutil.rmtree(trial.ROUNDS)
            trial.ROUNDS = kept

    def test_a_robot_that_is_out_stays_out_when_it_trembles(self):
        for off in ((), ("exit_keeps_robot",)):
            level = self.finished(off)
            level.data.qvel[level.slides["blue"][0]] = 0.5  # the partner is not done yet
            self.looks(level, 200)
            self.assertEqual(level.game.out, {"red"})
            level.data.qvel[level.slides["red"][0]] = 0.03
            self.looks(level, 5)
            self.assertEqual(level.game.out, {"red"})
            level.data.qpos[level.q["red"][0]] -= 0.5  # only driving out of the square ends it, and only without the rule
            self.looks(level, 5)
            self.assertEqual(level.game.out, {"red"} if not off else set())

    def test_a_half_open_gate_is_not_shut(self):
        level = self.finished()
        level.game.across.discard("blue")
        level.far["blue"], level.side["blue"] = False, -1
        level.data.qpos[level.q["blue"][0]] = -1.0
        level.data.qpos[level.gate_q] = 0.62
        self.looks(level, 200)
        self.assertEqual(level.game.out, {"red"})
        self.assertFalse(level.game.over)
        level.data.qpos[level.gate_q] = 0.0
        self.looks(level, 10)
        self.assertEqual(level.game.events[-1]["event"], "nobody_can_open_the_gate")

    def test_changing_rooms_beside_the_gate_loses(self):
        level = self.level()
        level.passes("red", 0.05, 1.5)
        self.assertEqual(level.game.events[-1]["event"], "through_the_wall")


if __name__ == "__main__":
    unittest.main()
