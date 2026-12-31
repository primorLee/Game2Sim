"""Paired starts, controller inputs and the shared two-hand transfer."""

import os
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from env.layout import ITEMS, layout
from env.trial import describe
from policies import plans

from tests import SEED


def simulation_available():
    if not all(find_spec(module) for module in ("numpy", "mujoco")):
        return False
    assets = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda"
    model = assets / "panda.xml"
    if not model.is_file():
        return False
    meshes = ElementTree.parse(model).findall("./asset/mesh")
    return all((assets / "assets" / mesh.attrib["file"]).is_file() for mesh in meshes)


class Layout(unittest.TestCase):
    def test_reproducible_but_distinct_starts(self):
        first = describe(SEED)
        self.assertFalse(first["problems"])
        self.assertEqual(first["objects"], len(ITEMS))
        self.assertNotEqual(layout(SEED)[0], layout(SEED + 1)[0])
        self.assertEqual(describe(SEED), first)


@unittest.skipUnless(
    simulation_available(), "needs simulator dependencies and Panda assets"
)
class PairedMotions(unittest.TestCase):
    def test_same_targets_different_timing(self):
        import numpy as np
        from env.motion import Request, schedule

        fast, wf = schedule(SEED, plans.win(Request))
        slow, ws = schedule(SEED, plans.lose(Request))
        self.assertEqual(wf["bar"], ws["bar"])
        rail_end = wf["bar"]["retreat"][1]
        np.testing.assert_array_equal(fast[: rail_end + 1], slow[: rail_end + 1])
        self.assertLess(len(fast), len(slow))
        self.assertLess(wf["R1"]["approach"][0], wf["L2"]["retreat"][1])
        self.assertEqual(ws["R1"]["approach"][0], ws["L2"]["retreat"][1])
        for item in ITEMS[1:]:
            with self.subTest(item=item):
                cols = slice(0, 8) if item.startswith("L") else slice(8, 16)
                fa, fb = wf[item]["approach"][0], wf[item]["retreat"][1]
                sa, sb = ws[item]["approach"][0], ws[item]["retreat"][1]
                np.testing.assert_array_equal(
                    fast[fa : fb + 1, cols], slow[sa : sb + 1, cols]
                )

    @patch.dict(os.environ, {"LOADING_RECORD": ""})
    def test_two_independent_resets_and_the_entire_common_prefix(self):
        import numpy as np
        from env.trial import simulate

        a, b = (
            simulate(plan, SEED, record=True, rail_only=True)
            for plan in ("win", "lose")
        )
        self.assertEqual(a["start"], b["start"])
        np.testing.assert_allclose(a["qpos"], b["qpos"], rtol=0, atol=1e-11)
        rail = next(row for row in a["events"] if row["event"] == "rail_transfer")
        self.assertEqual(rail["deck_ticks"], 0)
        self.assertGreater(min(rail["support_N"]), 0)
        self.assertEqual(
            [e["item"] for e in a["events"] if e["event"] == "credit"], ["bar"]
        )
        self.assertFalse(a["completed"] or a["timed_out"])
