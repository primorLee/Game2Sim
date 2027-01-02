"""The release checks need no Kit, weights, graphics or NumPy."""

import csv
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from env.rules import Water, HandTravel, layout, faults, judge
from env.trial import describe
from policies import plans

HERE = Path(__file__).resolve().parents[1]
META = json.loads((HERE / "task.json").read_text())


def table(name):
    with (HERE / "results" / (name + ".csv")).open(newline="") as src:
        return list(csv.DictReader(src))


class PairedDeck(unittest.TestCase):
    def test_reproducible_without_simulator(self):
        self.assertEqual(describe(4321), describe(4321))
        self.assertEqual(describe(4321)["problems"], [])

    def test_no_duplicates(self):
        # Build ranges only. No formal outcomes in this test.
        items = [layout(i) for i in range(1024)]
        self.assertEqual(len({json.dumps(s, sort_keys=True) for s in items}), len(items))
        self.assertTrue(all(not faults(s) for s in items))
        self.assertEqual({s["bay"] > 0 for s in items}, {False, True})

    def test_adjacent_seeds_swap_only_inlets(self):
        for i in range(0, 160, 2):
            a, b = layout(i), layout(i + 1)
            self.assertEqual(b, layout(i, invert=True))
            self.assertEqual(a["leaks"], b["leaks"][::-1])
            self.assertNotEqual(plans.choose(a), plans.choose(b))
            self.assertEqual(plans.sketch(a), plans.sketch(b))
            self.assertAlmostEqual(sum(a["leaks"]), 0.54)
            self.assertEqual(a["water"], 30.0)

    def test_deliberately_unreachable(self):
        self.assertEqual(faults(dict(layout(1), x=1.7)), ["approach"])

    def test_deliberately_pinched_passage(self):
        a = layout(1)
        self.assertEqual(faults(dict(a, far=a["bay"] + 0.20)), ["spacing"])
        self.assertEqual(faults(dict(a, bay=-a["bay"])), ["spacing"])

    def test_deliberately_bad_inlet(self):
        self.assertEqual(faults(dict(layout(1), leaks=[-0.01, 0.55])), ["inflow"])
        self.assertEqual(faults(dict(layout(1), leaks=[0.12, 0.52])), ["inflow"])

    def test_deliberately_unsafe_start(self):
        self.assertEqual(faults(dict(layout(4), water=36)), ["waterline"])
        self.assertEqual(faults(dict(layout(4), deadline=-1)), ["waterline"])

    def test_deliberately_soft_latch(self):
        self.assertEqual(faults(dict(layout(9), springs=[96, 0])), ["load"])
        self.assertEqual(faults(dict(layout(9), torque=5)), ["load"])

    def test_only_supported_variants(self):
        for bad in [False, -1, 1.3, "8"]:
            with self.assertRaises(ValueError):
                layout(bad)
        with self.assertRaises(ValueError):
            layout(9, profile="boost")
        with self.assertRaises(ValueError):
            Water(layout(0), ["everything"])

    def test_simultaneous_spring_and_return_load(self):
        for i in (13, 123):
            for name, k in (("heavy", 1.3), ("light", 0.7)):
                cfg = layout(i, profile=name)
                self.assertEqual(faults(cfg), [])
                self.assertEqual(cfg["leaks"], layout(i)["leaks"])
                self.assertEqual(cfg["springs"], [round(v * k, 3) for v in layout(i)["springs"]])
                self.assertEqual(cfg["torque"], round(k * layout(i)["torque"], 4))

    def test_public_chart(self):
        s = layout(1)
        survey = plans.sketch(s)
        self.assertEqual(set(survey), {"x", "bay", "far"})
        for k, v in survey.items():
            self.assertAlmostEqual(20 * v, round(20 * v))
            self.assertLessEqual(abs(s[k] - v), 0.025000001)

    def test_same_visits_one_decision(self):
        for seed in (10, 11):
            s = layout(seed)
            with patch.object(plans, "execute") as do:
                plans.win(None, s)
                win = do.call_args.args[-1]
                plans.lose(None, s)
                lose = do.call_args.args[-1]
                plans.shortcut(None, s)
                cut = do.call_args.args[-1]
            self.assertEqual(sorted(win), sorted("NFBBBB"))
            self.assertEqual(sorted(win), sorted(lose))
            self.assertNotEqual(win[0], lose[0])
            self.assertEqual(cut, win[:-1])
            self.assertIn(win[-1], "NF")

    def test_disjoint_final_sample(self):
        self.assertEqual(META["seeds"], list(range(40000, 40016)))
        self.assertTrue(set(META["seeds"]).isdisjoint(range(41000, 41120)))
        self.assertEqual(META["tested_rule"], "inflow")


class Flood(unittest.TestCase):
    def test_exact_first_overflow(self):
        w = Water(layout(170), [])
        self.assertTrue(all(not w.tick(2) for _ in range(5555)))
        self.assertAlmostEqual(w.level, 35.9994)
        self.assertTrue(w.tick(2))
        self.assertAlmostEqual(w.level, 36.00048)

    def test_fixed_point(self):
        for i in range(16):
            s = layout(i)
            a, b = Water(s, []), Water(s, [])
            for k in range(3001):
                a.tick(2)
                b.tick(1)
                b.tick(1)
                if k == 350:
                    a.patch(1)
                    b.patch(1)
            self.assertEqual(a.level, b.level)
            self.assertAlmostEqual(a.level, 30 + 0.702 * 0.54 + 5.3 * s["leaks"][0])

    def test_rule_switch_does_not_close_holes(self):
        w = Water(layout(9), ["inflow"])
        self.assertFalse(w.tick(90000))
        self.assertEqual(w.level, 30.0)
        w.bail(range(25))
        self.assertFalse(w.rescued())
        w.patch(0)
        self.assertFalse(w.rescued())
        w.patch(1)
        self.assertTrue(w.rescued())

    def test_second_patch_boundary(self):
        w = Water(layout(9), [])
        w.patch(0)
        w.bail(range(22))
        self.assertFalse(w.rescued())
        w.patch(1)
        self.assertTrue(w.rescued())
        self.assertFalse(w.tick(60000))
        self.assertEqual(w.level, 8.0)
        with self.assertRaises(ValueError):
            w.patch(0)
        with self.assertRaises(ValueError):
            w.patch(2)

    def test_one_patch_counterfactual(self):
        w = Water(layout(6), ["both_patches"])
        w.patch(1)
        w.bail(range(23))
        self.assertTrue(w.rescued())
        w.tick(35000)
        self.assertFalse(w.rescued())

    def test_credit_cannot_be_saved_for_later(self):
        w = Water(layout(1), [])
        self.assertEqual(w.bail(list(range(36))), 30.0)
        self.assertEqual(w.level, 0.0)
        w.tick(2000)
        self.assertEqual(w.level, 1.08)
        self.assertFalse(w.rescued())

    def test_never_pay_twice(self):
        w = Water(layout(0), [])
        w.bail([4, 12])
        for ids in ([4], [4, 7], [1, 1], [-1], [36], []):
            with self.assertRaises(ValueError):
                w.bail(ids)
        self.assertEqual(w.caught, {4, 12})
        self.assertEqual(w.level, 28.0)

    def test_partial_score_never_rescues(self):
        self.assertEqual(judge(2, 36, False), 80)
        self.assertEqual(judge(2, 27, True), 100)
        self.assertEqual(judge(0, 9, False), 10)
        self.assertEqual(judge(0, 0, False), 0)


class Contact(unittest.TestCase):
    def test_16009_response_window(self):
        x = HandTravel()
        x.tick(2, 0.088, 17.9955)
        x.tick(2, 0, 0.008)
        x.tick(2, 0, 97.0)
        self.assertLess(x.raw, 18.0)
        self.assertAlmostEqual(x.travel, 18.0035)

    def test_no_motion_without_hand(self):
        x = HandTravel()
        for _ in range(1000):
            x.tick(1, 1e-7, 1.0)
        self.assertEqual(x.travel, 0.0)

    def test_no_double_count_and_subtract_rebound(self):
        x = HandTravel()
        for p, v in [(1, 1), (1, 3), (1, -2), (0, -1), (0, 4)]:
            x.tick(2, p, v)
        self.assertEqual(x.travel, 1.0)
        self.assertEqual(x.raw, 2.0)

    def test_duration_in_milliseconds(self):
        for ms in (1, 2):
            x = HandTravel()
            for j in range(12 // ms):
                x.tick(ms, 0.040 if not j else 0.0, 2.0 * ms)
            self.assertEqual(x.travel, 8.0)


class Art(unittest.TestCase):
    def test_surface_maps(self):
        root = HERE / "assets/textures"
        entries = (root / "SHA256SUMS").read_text().splitlines()
        self.assertEqual(len(entries), 9)
        for line in entries:
            h, rel = line.split()
            self.assertEqual(hashlib.sha256((root / rel).read_bytes()).hexdigest(), h)

    def test_retained_layout_scan(self):
        rows = table("layouts")
        self.assertEqual([int(r["seed"]) for r in rows], list(range(160)))
        self.assertFalse(any(r["problems"] for r in rows))
        for row in rows:
            desc = describe(int(row["seed"]))
            for key in ("side_m", "distance_m", "near_rate", "far_rate", "torsion", "travel_m"):
                self.assertAlmostEqual(float(row[key]), desc[key])


class API(unittest.TestCase):
    def test_arm_target_is_latched(self):
        from env.walk import Walker

        calls = []
        w = Walker(calls.append, lambda: {})
        w.arm(plans.LEFT, plans.RIGHT, 0.5, -0.1)
        self.assertFalse(calls)
        w.command(0.2, 0.0, 0.1, seconds=0.04, curl=0.2)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], (0.2, 0.0, 0.1, 0.2, -0.1, 0.5, *plans.LEFT, *plans.RIGHT))

    def test_unreachable_commands(self):
        from env.walk import Walker

        w = Walker(self.fail, lambda: {})
        for vx, vy, yaw in [(2, 0, 0), (0, 0.31, 0), (0, 0, -0.21), (float("nan"), 0, 0)]:
            with self.assertRaises(ValueError):
                w.command(vx, vy, yaw)
        with self.assertRaises(ValueError):
            w.arm((0.0,) * 7, (8.0,) * 7)
        with self.assertRaises(ValueError):
            w.command(0.0, curl=1.1)
        with self.assertRaises(ValueError):
            w.arm([0], [])

    def test_gait_integrity(self):
        from prepare import check

        with self.assertRaises(ValueError):
            check(b"unversioned")
