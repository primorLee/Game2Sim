"""Conservative envelopes for both mirrors, all plans, the patrol and all five carries."""

import json
import unittest
from itertools import combinations
from math import hypot

from env.dressing import stock
from env.fixtures import LENGTH, WIDTH, TABLE_Z
from env.get_assets import LISTS, ROOT, verify
from env.layout import HALF, inflated, layout_for, overlap, tables
from env.robot import REACH
from env.security import TARGET_Z


class Dressing(unittest.TestCase):
    def test_inventory_and_variants(self):
        manifest = json.loads(LISTS.read_text(encoding="utf-8"))
        scans = [a for a in manifest["models"] if a["library"] == "Poly Haven"]
        self.assertTrue(18 <= len(scans) <= 25)
        registry = json.loads(LISTS.with_name("stuffs.json").read_text(encoding="utf-8"))
        names = {a["name"] for a in scans}
        self.assertEqual(len(scans), len(names))
        self.assertEqual(names, set(registry["models"]))
        for asset in scans:
            name = asset["name"]
            self.assertEqual(asset["license"], "CC0")
            self.assertEqual(asset["page"], "https://polyhaven.com/a/" + name)
            for uri, _ in asset["downloads"]:
                self.assertTrue(uri.startswith("https://dl.polyhaven.org/file/ph-assets/Models/"))
        for seed in (0, 1):
            props = stock(layout_for(seed))
            self.assertEqual(names, {p.name for p in props})
            for prop in props:
                self.assertTrue(any(k.startswith(prop.only) for k in registry["models"][prop.name]["parts"]))
        if (ROOT / "ridgeback/ridgeback_franka.usd").is_file():
            self.assertEqual(verify(manifest)[1], len(scans))

    def test_clearance_across_layouts(self):
        # Full yaw of the leading load plus 30 mm of tracking allowance.
        swept = hypot(REACH + LENGTH / 2, WIDTH / 2) + 0.03
        chassis = hypot(0.48, 0.40) + 0.03
        for seed in range(160):
            layout = layout_for(seed)
            m = layout["mirror"]
            objects = stock(layout)
            x, lo, hi = layout["laser"]
            curtain = (x - 0.03, lo, 0, x + 0.03, hi, 3.8)
            # Van/express, lobby/portal, obstruction probe and full vault turn.
            # The final pickup leg is straight with yaw zero, never a full turn.
            corridors = [
                (2.37, -2.75, 0, 10.45, -1.06, 1.56),
                (3.03, -1.15, 0, 10.32, -1.06, 1.56),
                (5.90, -1.15, 0, 6.08, 1.56, 1.56),
                (10.31, -2.68, 0, 12.88, 0.36, 1.56),
                (12.88, -2.01, 0, 12.88, 1.35, 1.56),
            ]
            occupied = [inflated(b, swept, swept) for b in corridors]
            for x, y, _ in layout["pick_stands"]:
                y *= m
                occupied.extend(
                    (
                        inflated((12.88, y, 0, x, y, 1.56), chassis, chassis),
                        (12.88, y - 0.16, TABLE_Z - 0.02, x + REACH + LENGTH / 2 + 0.03, y + 0.16, 1.0),
                    )
                )
            # Explicitly include the empty approach to the lever.
            y = m * layout["pivot"][1]
            occupied.append((9.62, y - 0.8, 0, 11.24, y + 0.8, 1.56))
            for prop in objects:
                with self.subTest(seed=seed, name=prop.name, support=prop.support):
                    a, b, c, d, e, f = prop.box
                    self.assertFalse(overlap(prop.box, curtain))
                    lo, hi = sorted((m * b, m * e))
                    box = (a, lo, c, d, hi, f)
                    self.assertFalse(any(overlap(box, route) for route in occupied))
                    if prop.support in ("table", "shelf"):
                        self.assertTrue(
                            any(t[0] <= a < d <= t[3] and t[1] <= b < e <= t[4] for t in tables(layout))
                        )
                    # All observer-to-chassis segments are in this horizontal
                    # envelope, including offsets of the eyes and patrol rise.
                    if d < 2.3 or a > 13.75 or lo > 2.57 or hi < -3.0:
                        continue
                    # At the jamb even the higher camera ray has already
                    # descended well below the lights, for any crossing.
                    z = TARGET_Z + (2.78 - TARGET_Z) * (13.75 - a) / (13.75 - 6.31)
                    self.assertGreater(c, max(1.70, z))
            self.assertTrue(
                all(
                    p.box[3] < 0 or m * p.at[1] + p.size[1] / 2 < -HALF for p in objects if p.support == "apron"
                )
            )

    def test_no_interpenetrating_stock(self):
        for seed in range(160):
            # Touching is permitted for stacked crates. Only the cup sits
            # inside the rim of another piece of stock.
            objects = [(p, p.box) for p in stock(layout_for(seed))]
            for (p, a), (q, b) in combinations(objects, 2):
                if not overlap(a, b):
                    continue
                depth = min(min(a[i + 3], b[i + 3]) - max(a[i], b[i]) for i in range(3))
                if depth > 1e-6:
                    self.assertEqual(
                        {p.only, q.only},
                        {"tea_set_01_saucer_circular_03", "tea_set_01_cup_small_01"},
                        (seed, p.name, q.name),
                    )
