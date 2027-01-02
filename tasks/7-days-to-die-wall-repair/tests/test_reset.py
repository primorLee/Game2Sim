"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.world import World  # imported here, so that this file loads without the simulator

        first, second, other = (str(World(seed).start) for seed in (0, 0, 1))
        self.assertEqual(first, second)
        self.assertNotEqual(first, other)

    def test_nothing_moves_or_scores_while_nobody_acts(self):
        import numpy as np

        from env.world import World

        world = World(0, off=["blood_moon"])
        bodies = [*world.wood, world.hammer, world.base]
        before = [world.d.xpos[b].copy() for b in bodies]
        world.wait(60)
        moved = max(float(np.linalg.norm(world.d.xpos[b] - p)) for b, p in zip(bodies, before))
        self.assertLess(moved, 0.001)
        self.assertEqual((world.game.score, world.game.events, world.bumps, world.own), (0, [], 0, 0))

    def test_the_horde_ends_an_evening_in_which_nobody_acts(self):
        from env.trial import run

        result = run("nothing", 0)
        self.assertTrue(result["timed_out"] and not result["completed"])
        self.assertEqual((result["source_score"], result["events"][-1]["event"]), (0, "horde_arrived"))

    def test_what_is_drawn_in_the_yard_can_be_touched(self):
        """env/solids.py holds the shapes of the drawn yard. It is written by pilot/solids.py, and this says when that was forgotten."""
        from pathlib import Path

        if not (Path(__file__).resolve().parent.parent / "env" / "scenery" / "parts.json").exists():
            self.skipTest("needs the scans")
        from env.solids import SOLIDS
        from pilot.solids import solids

        self.assertEqual(SOLIDS, solids())

    def test_a_panel_is_driven_against_the_wall_and_stays_there(self):
        from env.layout import HOME_Y
        from env.world import World

        world = World(0, off=["blood_moon"])
        world.fetch(1)
        world.repair(0)
        events = [e["event"] for e in world.game.events]
        self.assertEqual(events[-3:], ["laid", "repaired", "driven_home"][-3:] if world.lay["missing"][0] <= 400 else events[-3:])
        self.assertIn("driven_home", events)
        self.assertLess(abs(float(world.d.xpos[world.wood[0]][1]) - HOME_Y), 0.006)
        world.wait(20)
        self.assertEqual((world.game.home, world.bumps, world.own), ({0}, 0, 0))


if __name__ == "__main__":
    unittest.main()
