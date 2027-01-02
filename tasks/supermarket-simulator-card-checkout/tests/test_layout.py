import unittest

from env.layout import layout
from env.trial import describe, faults


class Layout(unittest.TestCase):
    def test_seed_repeatability_and_variation(self):
        self.assertEqual(describe(101), describe(101))
        self.assertNotEqual(describe(101)["layout"], describe(102)["layout"])

    def test_broken_positions(self):
        xy, _ = layout(101)
        self.assertEqual(faults(xy), [])
        for x, y, reason in ((-.210, .157, "target outside gantry range"),
                             (-.145, .095, "cartons overlap or leave too little pad clearance"),
                             (-.080, .157, "open gripper overlaps terminal")):
            self.assertIn(reason, faults([(x, y), *xy[1:]]))
