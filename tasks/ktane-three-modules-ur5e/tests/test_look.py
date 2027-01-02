"""The dressed level in the pictures has to move like the level of the trials, and nothing in it may touch anything."""

import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
READY = find_spec("mujoco") and find_spec("PIL") and all((HERE / "downloads" / name).is_dir() for name in ("props", "surfaces"))


@unittest.skipUnless(READY, "needs MuJoCo, Pillow, the robot, and the files from look/get_assets.py")
class Look(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from env import layout as lay
        from look.workshop import dress

        cls.plan = lay.layout_of(100)
        cls.spec = dress(cls.plan)

    def test_the_dressed_level_is_the_same_level(self):
        """Compares the two descriptions body by body. Nothing is compiled, because the pictures alone take 300 MB then."""
        from env import scene

        flat = lambda values: [round(float(v), 9) for v in values]

        def told(spec, only=None):
            out = {}
            for body in spec.bodies:
                if only is None or body.name in only:
                    joints = [(j.name, int(j.type), flat(j.pos), flat(j.axis), flat(j.range)) for j in body.joints]
                    out[body.name] = (body.parent.name if body.parent else "", flat(body.pos), flat(body.quat), joints)
            return out

        played = told(scene.build(self.plan))
        self.assertEqual(told(self.spec, played), played)
        self.assertEqual([j.name for j in self.spec.joints], [name for _, _, _, joints in played.values() for name, *_ in joints])
        self.assertEqual({g.name for g in self.spec.geoms if g.contype or g.conaffinity}, set())

    def test_every_light_answers_to_the_state(self):
        from look.bomb import lights

        names = lambda shown: {name for name, *_, test in lights(self.plan) if test(shown)}
        dark = names([4, 5, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        self.assertFalse(any(name.startswith(("strike", "solved", "strip", "display", "label", "stage")) for name in dark))
        lit = names([4, 5, 9, 2, 1, 0, 1, 3, 2, 4, 1, 3, 2, 5, 0])
        self.assertEqual({name for name in lit if name.startswith(("strike", "solved", "strip", "label", "stage"))},
                         {"strike 0", "strike 1", "solved wires", "solved memory", "strip yellow", "label 1 4", "label 2 1", "label 3 3", "label 4 2", *(f"stage {k}" for k in range(5))})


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
