"""The dressed level in the pictures has to move like the level of the trials, nothing in it may touch anything, and the arm may not go through things."""

import subprocess
import sys
import unittest
from collections import defaultdict
from importlib.util import find_spec
from pathlib import Path

try:
    from env import arms
except ImportError:
    arms = None

HERE = Path(__file__).resolve().parent.parent
READY = find_spec("mujoco") and find_spec("PIL") and all((HERE / "downloads" / name).is_dir() for name in ("props", "surfaces")) and arms and arms.downloaded(arms.this_robot())


@unittest.skipUnless(READY, "needs MuJoCo, Pillow, the robot, and the files from look/get_assets.py")
class Look(unittest.TestCase):
    def test_the_dressed_level_is_the_same_level(self):
        """Compares the two descriptions body by body. Nothing is compiled, because the pictures alone take 300 MB then."""
        from env import layout as lay
        from env import scene
        from look.room import dress

        plan = lay.layout_of(301)
        flat = lambda values: [round(float(v), 9) for v in values]

        def told(spec, only=None):
            out = {}
            for body in spec.bodies:
                if only is None or body.name in only:
                    joints = [(j.name, int(j.type), flat(j.pos), flat(j.axis), flat(j.range)) for j in body.joints]
                    out[body.name] = (body.parent.name if body.parent else "", flat(body.pos), flat(body.quat), joints)
            return out

        played = told(scene.build(plan))
        spec = dress(plan)
        self.assertEqual(told(spec, played), played)
        self.assertEqual([j.name for j in spec.joints], [name for _, _, _, joints in played.values() for name, *_ in joints])
        self.assertEqual({g.name for g in spec.geoms if g.contype or g.conaffinity}, set())

    def test_the_arm_stays_away_from_what_only_the_pictures_show(self):
        """Plays the round of the pictures and the videos, and looks how near the arm comes to the things on the table, and to the station house and the trees, as boxes around them."""
        import math

        import numpy as np

        from env import layout as lay
        from env.rules import Game
        from env.world import World
        from look.props import Prop
        from look.room import LYING, NEAR, station_shapes
        from look.shapes import Shape
        from policies import plans

        plan = lay.layout_of(113)
        level, boxes = World(plan, Game((), plan["most"])), {}  # as in env/trial.py: this level allows 14 pieces, and the others 12
        for name, (x, y, z, turn) in NEAR.items():
            prop = Prop(name)
            r = math.hypot(*np.maximum(abs(prop.low), abs(prop.high))[:2])
            high = 0.03 if name in LYING else prop.high[2] - min(prop.low[2], 0.0)
            if name == "desk_lamp_arm_01":  # its corners one by one, because it is thin and tall
                continue
            boxes[name] = np.array([[x - r, y - r, z], [x + r, y + r, z + high]])
        shapes = defaultdict(lambda: Shape(1.0))
        station_shapes(shapes, level.plan, np.random.default_rng(0))
        boxes["station house"] = np.array([np.min(shapes["roof"].corners, 0), np.max(shapes["roof"].corners, 0)])
        for kind in ("pine", "leaves", "autumn"):
            if shapes[kind].corners:
                boxes[kind] = np.array(shapes[kind].corners)
        lamp, (x, y, z, turn) = Prop("desk_lamp_arm_01"), NEAR["desk_lamp_arm_01"]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        corners = np.concatenate([p[0] for p in lamp.parts.values()])[::20]
        boxes["desk_lamp_arm_01"] = corners @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + (x, y, z)
        m, d = level.model, level.data
        arm = [g for g in range(m.ngeom) if level.owner[g] == -2]
        names = list(boxes)
        low, high = (np.array([end(boxes[name], axis=0) for name in names]) for end in (np.min, np.max))
        moves, nearest, step = plans.win(level), {name: 9.0 for name in boxes}, 0
        while not level.game.over:
            next(moves, None)
            level.step()
            step += 1
            if step % 10:
                continue
            for g in arm:
                turned, half = d.geom_xmat[g].reshape(3, 3), m.geom_aabb[g, 3:]
                middle, reach = d.geom_xpos[g] + turned @ m.geom_aabb[g, :3], abs(turned) @ half
                gaps = np.linalg.norm(np.maximum(np.maximum(low - middle - reach, middle - reach - high), 0), axis=1)  # between boxes along the axes of the table
                for name, far in zip(names, gaps):
                    if far < nearest[name] and len(boxes[name]) > 2:  # points, which fill their box only in part: between them and the box of this part of the arm
                        far = np.linalg.norm(np.maximum(abs((boxes[name] - middle) @ turned) - half, 0), axis=1).min()
                    nearest[name] = min(nearest[name], float(far))
        self.assertTrue(level.game.completed, level.game.events[-1])
        table = HERE / "results" / "rounds" / "win-113.npz"
        if table.is_file():  # then this was the round of the table. Another processor may change the times a little
            from env.recording import load

            bare = lambda events: [{k: v for k, v in e.items() if k != "t"} for e in events]
            self.assertEqual(bare(level.game.events), bare(load(table)["events"]))
        for name, far in nearest.items():
            self.assertGreater(far, 0.01, f"{name}: {nearest}")


class Apart(unittest.TestCase):
    def test_a_trial_never_loads_the_renderer(self):
        if not find_spec("mujoco"):
            self.skipTest("needs MuJoCo")
        code = ("import importlib, pathlib, sys; "
                "[importlib.import_module(f'{path.parent}.{path.stem}') for where in ('env', 'policies') for path in pathlib.Path(where).glob('*.py') if path.stem != 'get_robot']; "
                "sys.exit(', '.join(name for name in sys.modules if 'mjrf' in name or 'filament' in name or name.split('.')[0] == 'look') or 0)")
        told = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True)
        self.assertEqual((told.returncode, told.stderr.strip()), (0, ""))


if __name__ == "__main__":
    unittest.main()
