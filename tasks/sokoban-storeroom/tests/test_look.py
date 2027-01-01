"""The finished look is only drawn. The model with it and the model of plain boxes have to be the same for the physics."""

import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda" / "panda.xml").exists()
TOUCH = ("type", "contype", "conaffinity", "condim", "priority", "size", "pos", "quat", "friction", "solref", "solimp", "margin", "gap", "rbound")
DRAWN = ("body_geom", "body_bvh", "dof_length")  # these count the drawn shapes too. Only sleeping uses the last one, and it is off


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class Look(unittest.TestCase):
    def test_it_changes_nothing_that_is_touched_or_weighed(self):
        import mujoco
        import numpy as np

        from env.level import make
        from env.scene import build

        for seed, crates in ((800, 2), (801, 3)):
            level = make(seed, crates)
            plain, dressed = build(level, plain=True), build(level)
            for field in [n for n in dir(plain.opt) if not n.startswith("_")]:
                np.testing.assert_array_equal(getattr(plain.opt, field), getattr(dressed.opt, field), field)
            self.assertEqual((plain.nexclude, plain.npair, plain.neq), (dressed.nexclude, dressed.npair, dressed.neq))
            np.testing.assert_array_equal(plain.exclude_signature, dressed.exclude_signature)
            self.assertFalse(dressed.opt.enableflags & mujoco.mjtEnableBit.mjENBL_SLEEP)
            self.assertGreater(dressed.ngeom, plain.ngeom)
            touched = [[i for i in range(m.ngeom) if m.geom_contype[i] or m.geom_conaffinity[i]] for m in (plain, dressed)]
            self.assertEqual(*[[(m.geom(i).name, m.body(m.geom_bodyid[i]).name) for i in rows] for m, rows in zip((plain, dressed), touched)])
            for field in TOUCH:
                a, b = (getattr(m, f"geom_{field}")[rows] for m, rows in zip((plain, dressed), touched))
                np.testing.assert_array_equal(a, b, f"geom_{field}")
            for field in [n for n in dir(plain) if n.startswith(("body_", "jnt_", "dof_", "actuator_")) or n == "qpos0"]:
                a, b = getattr(plain, field), getattr(dressed, field)
                if isinstance(a, np.ndarray) and not field.startswith(DRAWN):
                    np.testing.assert_array_equal(a, b, field)


if __name__ == "__main__":
    unittest.main()
