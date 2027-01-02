"""Pure game tests, independent of the motion planner, renderer and simulator."""

import json
import random
import unittest

from env.rules import COLORS, DIRECTIONS, NUMBERS, RATE, RULES, Game, setup


def slider(game, slot, correct=True, actor="A"):
    color = game.layout["colors"][slot]
    direction = game.layout["manual_color"][color]
    if not correct:
        direction = "up" if direction == "down" else "down"
    game.happen("color_detent", actor=actor, slot=slot, direction=direction)


def key(game, correct=True, actor="A"):
    cue, color = game.layout["clues"][game.direction]
    direction = game.layout["manual_dir"][str(cue)][color]
    if not correct:
        direction = next(other for other in DIRECTIONS if other != direction)
    game.happen("pad_press", actor=actor, direction=direction)


class LayoutTests(unittest.TestCase):
    def test_reproducible_independent_layouts(self):
        global_state = random.getstate()
        tasks = []
        for seed in range(16):
            layout = setup(seed)
            self.assertEqual(setup(seed), layout)
            self.assertCountEqual(layout["colors"], COLORS)
            self.assertCountEqual(layout["manual_color"].values(), ("up", "up", "down", "down"))
            self.assertEqual(len(set(map(tuple, layout["clues"]))), 4)
            for i in range(1, 10):
                row = layout["manual_dir"][str(i)]
                self.assertCountEqual(row, COLORS)
                self.assertCountEqual(row.values(), DIRECTIONS)
            # Vary actual work, not just an unused row in a private table.
            polarities = [layout["manual_color"][c] for c in layout["colors"]]
            directions = [layout["manual_dir"][str(n)][c] for n, c in layout["clues"]]
            tasks.append(tuple(polarities + directions))
        self.assertEqual(len(set(tasks)), len(tasks))
        self.assertEqual(random.getstate(), global_state)

    def test_fixed_reference_and_independent_transfer(self):
        expected = setup(0)
        for seed in range(1, 18):
            fixed = setup(seed)
            novel = setup(seed, manual_seed=seed)
            for field in fixed:
                if field in ("manual_color", "manual_dir"):
                    self.assertEqual(fixed[field], expected[field])
                else:
                    self.assertEqual(fixed[field], novel[field])
            self.assertNotEqual(fixed["manual_dir"], novel["manual_dir"])

    def test_fresh_setup_has_no_shared_mutable_state(self):
        a, b = Game(8), Game(8)
        a.layout["colors"].clear()
        a.layout["manual_dir"]["1"].clear()
        self.assertEqual(b.layout, setup(8))


class RuleTests(unittest.TestCase):
    def test_unknown_rule_or_physical_event(self):
        for rule in RULES:
            self.assertIn(rule, Game(off=(rule,)).off)
        with self.assertRaises(ValueError):
            Game(off=("unsupported",))
        game = Game()
        for forged in ("cleared", "reward", "goal", "finish"):
            with self.assertRaises(ValueError):
                game.happen(forged)
        self.assertFalse(game.over)

    def test_closed_case_and_idle(self):
        game = Game()
        game.tick(60 / RATE)
        self.assertEqual(game.clock, 120)
        game.happen("drift_limit")
        slider(game, 0)
        key(game)
        self.assertEqual((game.score, game.benchmark_score, game.strikes), (0, 0, 0))
        self.assertFalse(game.opened)
        game.happen("lid_open")
        game.happen("lid_open")
        self.assertEqual(sum(e["event"] == "lid_open" for e in game.events), 1)

    def test_deadline_preserves_terminal_state(self):
        game = Game()
        game.happen("lid_open")
        for slot in range(4):
            slider(game, slot)
        for _ in range(3):
            key(game)
        game.tick(180 / RATE - 0.001)
        self.assertFalse(game.over)
        game.tick(0.001)
        key(game)
        game.happen("drift_limit")
        game.tell("post_run")
        game.tick(10)
        self.assertTrue(game.timed_out and game.over)
        self.assertFalse(game.completed)
        self.assertEqual(game.clock, 0)
        self.assertAlmostEqual(game.seconds, 180 / RATE)
        self.assertEqual(game.events[-1]["event"], "game_timeout")
        self.assertEqual((game.score, game.benchmark_score), (0, 87.5))

    def test_time_cannot_rewind_or_become_invalid(self):
        game = Game()
        for dt in (-0.1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                game.tick(dt)
        game.tick(999)
        self.assertEqual(game.status, "timeout")
        self.assertAlmostEqual(game.seconds, 180 / RATE)

    def test_duplicate_detents_and_messages_cannot_farm_progress(self):
        game = Game(2)
        game.happen("lid_open")
        for _ in range(20):
            slider(game, 2)
            game.tell("direction_hint", role="B")
            game.tell("maintenance")
        self.assertEqual(game.accepted, {2})
        self.assertEqual((game.state()["score"], game.benchmark_score), (1, 12.5))

    def test_wrong_color_or_direction_resets_only_that_streak(self):
        game = Game()
        game.happen("lid_open")
        key(game)
        slider(game, 3)
        slider(game, 0, correct=False)
        self.assertEqual((game.color, game.direction, game.strikes), (0, 1, 1))
        slider(game, 3)
        key(game, correct=False)
        self.assertEqual((game.color, game.direction, game.strikes), (1, 0, 2))
        self.assertEqual(game.benchmark_score, 12.5)
        key(game, correct=False)
        self.assertEqual(game.status, "failed")
        self.assertFalse(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "wrong_direction")

    def test_solved_modules_are_latched(self):
        game = Game(2)
        game.happen("lid_open")
        for slot in range(4):
            slider(game, slot)
        slider(game, 0, correct=False)
        self.assertEqual((game.strikes, game.color), (0, 4))
        self.assertEqual(game.score, 0)
        self.assertFalse(game.completed)
        other = Game(2)
        other.happen("lid_open")
        for _ in range(4):
            key(other)
        other.happen("pad_press", actor="A", direction="left")
        self.assertEqual((other.strikes, other.direction), (0, 4))
        self.assertFalse(other.completed)

    def test_invalid_controls(self):
        game = Game()
        game.happen("lid_open")
        for slot, direction in [(-1, "up"), (4, "down"), (0, "left")]:
            with self.assertRaises(ValueError):
                game.happen("color_detent", actor="A", slot=slot, direction=direction)
        with self.assertRaises(ValueError):
            game.happen("pad_press", actor="A", direction="not a key")
        with self.assertRaises(ValueError):
            game.happen("pad_press", direction="right")
        self.assertEqual(game.state()["score"], 0)

    def test_rule_off_does_not_bypass_other_checks(self):
        game = Game(4, ("slider_drift",))
        game.happen("lid_open")
        game.happen("drift_limit")
        self.assertFalse(game.over)
        key(game, actor="B")
        self.assertEqual((game.direction, game.strikes), (0, 1))
        game.tick(180 / RATE)
        self.assertEqual(game.status, "timeout")
        game = Game(4, ("operator_only",))
        game.happen("lid_open")
        game.happen("drift_limit")
        self.assertEqual(game.strikes, NUMBERS["strikes"][1])
        self.assertTrue(game.over)
        self.assertFalse(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "drift_limit")

    def test_actor_check_and_its_positive_control(self):
        for off in [(), ("operator_only",)]:
            game = Game(10, off)
            game.happen("lid_open")
            for slot in range(4):
                slider(game, slot)
            for _ in range(4):
                key(game, actor="B")
            self.assertEqual(game.completed, bool(off))
            if not off:
                self.assertEqual(game.events[-1]["event"], "unlicensed_input")
                self.assertEqual((game.strikes, game.direction), (3, 0))
            else:
                self.assertEqual(game.benchmark_score, 100)

    def test_all_seeds_clear_on_eight_distinct_accepted_steps(self):
        for seed in range(32):
            with self.subTest(seed=seed):
                game = Game(seed)
                game.happen("lid_open")
                for slot in (3, 0, 2, 1):
                    game.tick(0.2)
                    slider(game, slot)
                    game.tick(0.2)
                    self.assertFalse(game.completed)
                    key(game)
                self.assertTrue(game.over and game.completed)
                self.assertFalse(game.timed_out)
                self.assertEqual((game.score, game.benchmark_score), (1, 100.0))
                accepted = [e for e in game.events if e["event"] in ("color_detent", "pad_press")]
                self.assertEqual([e["score"] for e in accepted], list(range(1, 9)))
                self.assertEqual(game.events[-1]["event"], "cleared")
                self.assertEqual(game.events[-1]["source_score"], 1)
                json.dumps(game.events, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
