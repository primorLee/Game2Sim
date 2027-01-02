"""The cutters and the wires, with the robot of this folder. Each test takes the cutters from their stand and closes them once, which takes 5 to 20 s."""

import unittest
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
READY = find_spec("mujoco") and (HERE / "downloads").is_dir()


@unittest.skipUnless(READY, "needs MuJoCo and the robot")
class Cut(unittest.TestCase):
    def cut(self, seed, aside_mm=0.0, cut_n=None):
        """Aims at the right wire, or so many mm above it. Returns the level."""
        from env import layout as lay
        from env.manual import wire_to_cut
        from env.rules import Game
        from env.world import CUT_N, World

        plan = lay.layout_of(seed)
        level = World(plan, Game(plan["bomb"]), cut_n=cut_n or CUT_N)
        self.right = wire_to_cut(plan["bomb"]["wires"], plan["bomb"]["serial"])

        def moves():
            yield from level.robot.arrive()
            yield from level.robot.take_cutters()
            yield from level.robot.cut(self.right, up=aside_mm / 1000)
            yield from level.robot.put_cutters()
            yield from level.robot.look()

        for _ in moves():
            level.step()
        return level

    def ends(self, level, wire):
        """How far the two ends of a wire are apart, in mm."""
        import numpy as np

        return 1000 * float(np.linalg.norm(level.data.body(f"wire {wire} left_4").xpos - level.data.body(f"wire {wire} right_4").xpos))

    def home(self, level):
        import numpy as np

        tool = level.data.body("cutters")
        self.assertLess(np.hypot(*(tool.xpos[:2] - level.plan["stand"][:2])), 0.005)
        self.assertGreater(tool.xmat.reshape(3, 3)[2, 2], 0.98)

    def test_the_wire_parts_and_the_others_stay(self):
        level = self.cut(0)
        self.assertEqual([wire for wire, _ in level.parted], [self.right])
        self.assertIn("wires", level.game.solved)
        for wire in level.bond:
            (self.assertGreater if wire == self.right else self.assertLess)(self.ends(level, wire), 1.0)
        self.assertEqual(level.bumps, {})
        self.home(level)

    def test_a_wire_that_is_pressed_too_little_still_holds(self):
        level = self.cut(0, cut_n=500.0)
        self.assertEqual((level.parted, level.game.events), ([], []))
        self.assertGreater(level.hardest[self.right], 40.0)
        self.assertLess(self.ends(level, self.right), 1.0)
        self.home(level)

    def test_a_missed_cut_is_seen_and_done_again(self):
        """The first cut goes 7 mm too low, between two wires. The robot looks, and cuts again. The clock runs on."""
        from env import layout as lay
        from env.manual import wire_to_cut
        from env.rules import Game
        from env.world import World
        from policies.plans import cut_through

        plan = lay.layout_of(0)
        level, aims, seen = World(plan, Game(plan["bomb"])), iter(((-0.007, 0.0), (0.0, 0.0))), []
        right = wire_to_cut(plan["bomb"]["wires"], plan["bomb"]["serial"])

        def moves():
            yield from level.robot.arrive()
            yield from level.robot.take_cutters()
            seen.append((yield from cut_through(level, right, lambda: next(aims))))

        for _ in moves():
            level.step()
            if level.robot.doing == "checking the wire" and level.robot.doing not in seen:
                seen.append(level.robot.doing)
        self.assertEqual(seen, ["checking the wire", 2])
        self.assertEqual([wire for wire, _ in level.parted], [right])
        self.assertEqual((level.game.strikes, level.bumps), (0, {}))


if __name__ == "__main__":
    unittest.main()
