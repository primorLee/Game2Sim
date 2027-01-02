"""Whole rounds with the robot of this folder. Each one takes 15 to 50 s."""

import unittest
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
READY = find_spec("mujoco") and (HERE / "downloads").is_dir()
SEED = 100


@unittest.skipUnless(READY, "needs MuJoCo and the robot")
class Rounds(unittest.TestCase):
    def test_nobody_reads_the_sides_from_the_start(self):
        from env import layout as lay
        from env.rules import Game
        from env.world import World

        plan = lay.layout_of(SEED)
        level = World(plan, Game(plan["bomb"]))
        seen = level.look()
        self.assertEqual(seen["sides"], {})
        self.assertEqual({"clock", "wires", "button", "memory"} - set(seen), set())
        self.assertNotIn("pressed", str(seen))

    def test_the_winning_plan(self):
        from env.recording import load
        from env.trial import run

        told = run("win", SEED)
        names = [event["event"] for event in told["events"]]
        self.assertTrue(told["completed"])
        self.assertEqual(names, ["wires_solved", "button_solved", *(f"memory_stage_{k}" for k in range(1, 6)), "bomb_defused"])
        film = load(HERE / "recordings" / f"win-{SEED}.npz")
        self.assertEqual(film["shown"][-1][3:7].tolist(), [0, 1, 1, 1])
        self.assertEqual(film["shown"][-1][13], 5)
        self.assertEqual(len(film["events"]), len(names))

    def test_the_losing_plan_solves_all_but_memory(self):
        from env.trial import run

        told = run("lose", SEED)
        self.assertEqual((told["completed"], told["timed_out"], told["source_score"]), (False, False, 2))
        self.assertEqual([event["module"] for event in told["events"] if event["event"] == "strike"], ["memory"] * 3)

    def test_a_robot_that_cannot_get_there_has_not_won(self):
        from env.trial import run

        def far_away(level):
            yield from level.robot.arrive()
            yield from level.robot.glide((1.6, 0.0, 0.3))

        told = run(far_away, SEED)
        self.assertEqual((told["completed"], told["timed_out"], told["events"][-1]["event"]), (False, False, "robot_failed"))
        self.assertIn("robot failed: while", told["notes"])


if __name__ == "__main__":
    unittest.main()
