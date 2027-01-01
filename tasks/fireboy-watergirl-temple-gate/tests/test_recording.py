"""Regression tests for the offline HUD and evidence files."""

import tempfile
import unittest
from pathlib import Path

from env.recording import read, sample_hud, save


class Recording(unittest.TestCase):
    def test_substep_events_do_not_move_to_next_keyframe(self):
        prev = {"clock": 1.0, "gems": [], "score": 0, "milestones": 0, "ended": False}
        events = [
            {"t": 1.0, "event": "gate_a_crossed", "score": 0},
            {
                "t": 1.015,
                "event": "gem_deposited",
                "gem": "red_gem_1",
                "score": 1,
                "milestones": 1,
            },
            {
                "t": 1.025,
                "event": "gem_deposited",
                "gem": "blue_gem_1",
                "score": 2,
                "milestones": 2,
            },
            {"t": 1.030, "event": "goo_contact", "score": 2, "milestones": 2},
        ]
        self.assertEqual(sample_hud(prev, events, 1.01)["milestones"], 0)
        self.assertEqual(sample_hud(prev, events, 1.015)["score"], 1)
        after = sample_hud(prev, events, 1.025)
        self.assertEqual(after["gems"], ["blue_gem_1", "red_gem_1"])
        self.assertEqual(after["milestones"], 2)
        self.assertFalse(after["ended"])
        self.assertEqual(sample_hud(after, events, 1.04)["result"], "goo_contact")
        self.assertEqual(prev["gems"], [])

    def test_gzip_ignores_file_name_and_clock(self):
        task = Path(__file__).resolve().parents[1]
        parent = task / "recordings"
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as w:
            a, b = (Path(w) / name for name in ("one.gz", "two.gz"))
            doc = {"frames": [{"t": 0.015}], "report": {"completed": False}}
            save(a, doc)
            save(b, doc)
            self.assertEqual(read(a), doc)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with self.assertRaises(ValueError):
                save(b, {"broken": float("nan")})
            self.assertEqual(read(b), doc)
