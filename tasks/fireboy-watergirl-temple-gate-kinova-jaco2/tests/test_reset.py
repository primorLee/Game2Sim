"""Independent Kit processes. No renderer is required for these integration tests."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests import ISAAC

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(ISAAC, "needs Isaac Lab 2.3.2")
class Physics(unittest.TestCase):
    def probe(self, case):
        scratch = ROOT / "recordings"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            out = Path(tmp) / "result.json"
            process = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "env.calibrate_robot",
                    "--case",
                    case,
                    "--out",
                    str(out),
                ],
                cwd=ROOT,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=1800,
            )
            self.assertEqual(process.returncode, 0, process.stdout[-2500:])
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(result["passed"], result)
            return result

    def test_fresh_starts_and_public_control_step(self):
        a, b = self.probe("reset"), self.probe("reset")
        self.assertEqual(a["start"], b["start"])

    def test_sixty_seconds_still(self):
        result = self.probe("idle")
        self.assertEqual(result["seconds"], 60)
        self.assertLess(result["max_drift_mm"], 1.0)

    def test_two_friction_grasps_turns_and_stops(self):
        result = self.probe("grip")
        self.assertLess(max(result["slip_mm"]), 3)
        self.assertGreaterEqual(min(result["min_lift_m"]), 0.12)

    def test_empty_room_reach_force_and_loads(self):
        data = self.probe("bench")
        self.assertLess(data["max_reach_error_mm"], 3.0)
        self.assertGreater(data["opening_m"], 0.050)
        for forces in data["settled_tip_N"]:
            self.assertEqual(len(forces), 3)
            self.assertGreater(min(forces), 0.1)
            self.assertLess(sum(forces), 40.0)
        self.assertGreater(data["end_deg"], 45)
        self.assertEqual(data["crate_mass_kg"], 7.0)
        self.assertGreater(data["push_m"], 1.0)

    def test_springs_latch_and_push(self):
        observed = self.probe("mechanisms")
        self.assertEqual(len(observed["placement_mm"]), 6)
        self.assertLess(max(observed["carry_slip_mm"].values()), 3)
        self.assertLess(max(observed["placement_mm"].values()), 3)
        self.assertGreater(min(observed["carry_m"].values()), 2)

    def test_unassisted_max_speed_departure_fails(self):
        self.probe("solo_rush")
        self.probe("solo_latched")

    def test_hazard_role_reversal(self):
        for case in ("short_circuit", "overheat"):
            self.probe(case)

    def test_robots_cannot_drive_through_each_other(self):
        self.probe("collision")

    def test_specimen_is_too_light(self):
        self.probe("gem_on_button")

    def test_gate_obstruction(self):
        self.probe("wedge_gate_a")

    def test_lifting_the_wrong_specimen(self):
        self.probe("wrong_element_gem")
