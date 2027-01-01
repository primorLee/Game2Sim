"""Use fresh Kit processes. The standard-library CI run has no Isaac installation."""

import json
import os
import subprocess
import sys
import unittest
from importlib.util import find_spec

from env.calibrate_robot import accepted
from env.trial import RECORDS, TASK

HAS_SIM = find_spec("isaaclab") is not None
OUT = RECORDS / "probes"


def child(name, module, *args):
    OUT.mkdir(parents=True, exist_ok=True)
    data, log = OUT / (name + ".json"), OUT / (name + ".log")
    command = [sys.executable, "-u", "-m", module, *args]
    if module == "env.calibrate_robot":
        command += ["--out"]
    with log.open("w", encoding="utf-8") as stdout:
        proc = subprocess.run(
            command + [str(data)], cwd=TASK, stdout=stdout, stderr=subprocess.STDOUT, check=False, timeout=900
        )
    if proc.returncode:
        raise RuntimeError(f"{name} failed. See {log}\n{log.read_text(errors='replace')[-1200:]}")
    return json.loads(data.read_text())


def probe(scenario):
    return child(scenario, "tests.probe", scenario)


@unittest.skipUnless(HAS_SIM, "needs Isaac Lab 2.3.2")
class Physics(unittest.TestCase):
    def test_reset_idle_minute_contacts_and_rays(self):
        a = probe("idle")
        b = child("repeat", "tests.probe", "idle")
        self.assertEqual(a, b, "all 1,201 samples including security motion must repeat")
        self.assertEqual(a["hud"]["clock"], 60.0)
        self.assertEqual(a["hud"]["score"], 0)
        self.assertFalse(a["hud"]["ended"] or a["hud"]["opened"])
        self.assertEqual(a["meter_peak"], 0.0)
        self.assertEqual(a["peak_bump"], 0)
        self.assertEqual(a["bag_joints"], [])
        self.assertEqual(a["raycast"], ["pillar_0", "pillar_1", "pillar_2", "gap_clear"])
        self.assertAlmostEqual(a["guard_kg"], 80, places=4)
        for v in a["bag_kg"]:
            self.assertAlmostEqual(v, 1.2, places=5)
        self.assertLess(a["q_drift"], 1e-4)
        self.assertLess(a["bodies_drift"], 1e-4)
        self.assertGreater(a["patrol_span"], 2.4)
        self.assertGreater(a["pan_span"], 2.3)

    def test_friction_and_integration_rate(self):
        for dt in ("0.005", "0.0025"):
            with self.subTest(dt=dt):
                report = child("carry-" + dt, "env.calibrate_robot", "--dt", dt)
                self.assertTrue(accepted(report), report)
                self.assertLess(report["bottom_mm"], 3.0)
                self.assertLess(max(report["reach_error_mm"].values()), 2.0)
                self.assertGreater(report["push_peak_n"], 1.0)
                self.assertGreater(report["pushed_mm"], 100)
                self.assertGreaterEqual(report["stops"], 6)

    def test_stopped_behind_cover_and_exposed_to_each_observer(self):
        safe = probe("cover")
        self.assertFalse(safe["hud"]["ended"])
        self.assertEqual(safe["meter_peak"], 0)
        self.assertAlmostEqual(safe["stationary_s"], 22.0)
        self.assertLess(safe["target_error_m"], 0.003)
        for hazard in ("guard", "cctv"):
            with self.subTest(hazard=hazard):
                a = probe(hazard)
                self.assertEqual(a["meter_peak"], 1.0)
                self.assertGreater(a["stationary_s"], 0.55)
                self.assertLess(a["target_error_m"], 0.003)
                self.assertEqual(a["hud"]["reason"], "alarm_triggered")
                self.assertEqual(a["last_seen"], [hazard == "guard", hazard == "cctv"])
                self.assertTrue(a["events"][-1][hazard])

    def test_guard_is_solid(self):
        report = probe("block")
        self.assertEqual(report["hud"]["reason"], "guard_blocked")
        self.assertGreater(report["events"][-1]["force_n"], 10)

    def test_lever_holds_after_release(self):
        report = probe("lever")
        self.assertTrue(report["hud"]["opened"] and report["released"])
        self.assertGreaterEqual(report["lever"], 45)
        self.assertGreater(report["opening"], 1.86)

    def test_laser_terminates_immediately(self):
        report = probe("laser")
        self.assertEqual(report["hud"]["reason"], "laser_alarm")
        self.assertEqual(report["hud"]["score"], 0)
        self.assertFalse(report["hud"]["opened"])

    def test_drop_cannot_score(self):
        report = probe("drop")
        self.assertTrue(report["hud"]["opened"])
        self.assertEqual(report["hud"]["reason"], "thrown_bag")
        self.assertEqual(report["hud"]["score"], 0)

    def test_cannot_drive_through_a_pillar(self):
        a = probe("wall")
        half = a["start"]["layout"]["pillars"][0][2] / 2
        self.assertGreater(a["distance_to_centre"], half + 0.38)
        self.assertLess(a["distance_to_centre"], half + 0.42)

    @unittest.skipUnless(os.environ.get("PD2_TEST_RGB") == "1", "set PD2_TEST_RGB=1 for live RTX")
    def test_http_with_live_cameras(self):
        result = child("http", "tests.probe", "http", "--render")
        self.assertEqual(result["optics"], {"robot_head": [640, 360], "robot_wrist": [640, 360]})
        self.assertEqual(result["served"], result["hud"])
        self.assertEqual(result["hud"]["clock"], 0.02)

    @unittest.skipUnless(os.environ.get("PD2_TEST_RGB") == "1", "set PD2_TEST_RGB=1 for live RTX")
    def test_mounted_rgb_and_policy_boundary(self):
        a = child("live", "tests.probe", "idle", "--render")
        b = child("blind", "tests.probe", "idle")
        self.assertEqual(a["renderer"], "RealTimePathTracing")
        self.assertEqual(a["ambient"], 0.0)
        self.assertEqual(
            a["optics"], {"overview": [1280, 720], "robot_head": [640, 360], "robot_wrist": [640, 360]}
        )
        self.assertEqual(a["start"], b["start"])
        self.assertEqual(a["trace"], b["trace"])


if __name__ == "__main__":
    unittest.main()
