"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR.partition(".")[0]), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.scene import layout

        self.assertEqual(str(layout(0)), str(layout(0)))
        self.assertNotEqual(str(layout(0)), str(layout(1)))

    def test_nothing_scores_while_the_crew_stands_still(self):
        from env.trial import run  # imported here, so that this file loads without the simulator

        result = run("nothing", 0)
        self.assertEqual(result["source_score"], 0)
        self.assertEqual({event["event"] for event in result["events"]} - {"robots touch"}, {"sabotage", "meltdown"})
        self.assertTrue(result["timed_out"])

    def test_the_look_changes_nothing_that_can_be_touched(self):
        from env.scene import build, layout

        def touched(model):
            return [(model.geom_type[g], *model.geom_pos[g].round(9), *model.geom_size[g].round(9), model.geom_bodyid[g]) for g in range(model.ngeom) if model.geom_contype[g] or model.geom_conaffinity[g]]

        plain, dressed = build(layout(0)), build(layout(0), look=True)
        self.assertEqual(touched(plain), touched(dressed))
        self.assertEqual(plain.body_mass.tolist(), dressed.body_mass.tolist())


if __name__ == "__main__":
    unittest.main()
