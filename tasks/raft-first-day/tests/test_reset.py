"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

SIMULATOR = "mujoco"
ROBOT = Path(__file__).parent.parent / "downloads/mujoco_menagerie"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
@unittest.skipUnless(ROBOT.exists(), "needs the model of the robot, see ASSETS.md")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.scene import layout

        self.assertEqual(str(layout(0)), str(layout(0)))
        self.assertNotEqual(str(layout(0)), str(layout(1)))

    def test_nothing_moves_or_scores_while_the_robot_stands_still(self):
        from env.trial import THINGS, run  # imported here, so that this file loads without the simulator

        places = {}

        def watch(model, data, game, robot, water):
            if 1.0 < game.seconds < 1.03 or 30.0 < game.seconds < 30.03:
                for name in THINGS:
                    places.setdefault(name, []).append(data.body(name).xpos.copy())
            game.over = game.over or game.seconds > 30.03

        result = run("nothing", 0, watch=watch)
        self.assertEqual(result["source_score"], 0)
        self.assertEqual(result["events"], [])
        for name, seen in places.items():
            self.assertLess(abs(seen[0] - seen[-1]).max(), 0.003, name)

    def test_a_foundation_sinks_when_it_is_lost_and_the_others_stay(self):
        from env.scene import layout
        from env.trial import run

        heights = {}

        def watch(model, data, game, robot, water):
            if game.seconds < 0.03:
                game.attack_at = 8.0  # so that nobody has to wait for the first attack
            heights.update({tile: float(data.body(f"tile {tile}").xpos[2]) for tile in ("purifier", "grill", "bench", "spare")}, lost=set(game.lost))
            if game.seconds > 24:
                game.over = True

        first = layout(3)["bites"][0]

        def stays(me):  # in the middle of a foundation that is not the first to go
            yield from me.leave(me.place())
            yield from me.leave(first)

        run(stays, 3, ["thirst"], watch)
        self.assertEqual(heights.pop("lost"), {first})
        self.assertLess(heights.pop(first), -1.0)
        for tile, height in heights.items():
            self.assertAlmostEqual(height, 0.0, places=2, msg=tile)

    def test_a_barrel_passes_the_hook_at_its_time(self):
        from env.scene import HOOK_Y, layout
        from env.trial import run

        passed, soon = [], {**layout(0), "barrel_s": 110.0}  # it is on its way for about 100 s

        def watch(model, data, game, robot, water):
            if not passed and game.barrel[1] < HOOK_Y:
                passed.append(game.seconds)
                game.over = True

        with patch("env.trial.layout", lambda seed: soon):
            run("nothing", 0, ["thirst", "shark"], watch)
        self.assertAlmostEqual(passed[0], 110.0, delta=0.5)

    def test_the_look_changes_nothing_that_can_be_touched(self):
        from env.scene import build, layout

        def touched(model):
            return [(model.geom_type[g], *model.geom_pos[g].round(9), *model.geom_size[g].round(9), model.body(model.geom_bodyid[g]).name) for g in range(model.ngeom) if model.geom_contype[g] or model.geom_conaffinity[g]]

        plain, dressed = build(layout(0)), build(layout(0), look=True)
        self.assertEqual(touched(plain), touched(dressed))
        for body in range(plain.nbody):
            self.assertEqual(plain.body_mass[body], dressed.body(plain.body(body).name).mass[0], plain.body(body).name)


if __name__ == "__main__":
    unittest.main()
