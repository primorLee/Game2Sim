"""Corrupt in-memory copies only. Public NPZ files remain untouched."""

import csv
import json
import unittest
from importlib.util import find_spec
from pathlib import Path


@unittest.skipUnless(find_spec("numpy"), "requires NumPy")
class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import numpy as np

        import audit
        from env.layout import layout

        base = Path(__file__).resolve().parents[1]
        with (base / "results/trials.csv").open(encoding="utf-8") as f:
            cls.row = next(
                row
                for row in csv.DictReader(f)
                if row["condition"] == "lose" and row["seed"] == "1000"
            )
        cls.events = [
            json.loads(line)
            for line in (base / cls.row["trace_ref"])
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        cls.cfg = layout(1000)
        with np.load(base / "dataset/lose-1000.npz", allow_pickle=False) as archive:
            cls.data = dict(archive)
        _, times, states = audit.ledger(cls.row, cls.events, cls.cfg)
        cls.inputs = (cls.row, cls.events, cls.cfg, times, states, None)

    def test_loss_archive_corruption(self):
        import audit

        audit.archive(self.data, *self.inputs)
        for field, value in (
            ("tick", 0),
            ("queued", 0),
            ("qpos", 400),
            ("contact_pairs", 0),
            ("bilateral", True),
            ("disabled", "x"),
            ("sensors", 0),
            ("admitted", False),
        ):
            with self.subTest(field=field):
                bad = self.data[field].copy()
                if field == "sensors":
                    # Preserve debounce counters, remove measured height and travel.
                    bad[:, 6:] = 0
                else:
                    bad[...] = value
                with self.assertRaises(AssertionError):
                    audit.archive({**self.data, field: bad}, *self.inputs)

    def test_camera_and_sensor_metadata(self):
        import audit

        for field in ("camera_parent", "camera_pos", "camera_quat", "sensor_columns"):
            with self.subTest(field=field):
                bad = self.data[field].copy()
                bad[...] = 0
                with self.assertRaises(AssertionError):
                    audit.metadata({**self.data, field: bad}, None)

    def test_wrong_result_and_false_admission(self):
        import audit

        with self.assertRaises(AssertionError):
            audit.ledger({**self.row, "completed": "1"}, self.events, self.cfg)
        wrong = [e.copy() for e in self.events]
        next(e for e in wrong if e["event"] == "admit")["crop"] = "X"
        with self.assertRaises(AssertionError):
            audit.ledger(self.row, wrong, self.cfg)
