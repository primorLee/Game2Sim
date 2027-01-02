"""Replay selection and cache checks independent of the GPU and encoder."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from env.kit import QUALITY
from env.movie import cached, image_key, schedule


def example():
    frames = [
        {
            "t": (i + 1) / 20,
            "score": 0,
            "held": ["ore"] if 41 <= i < 67 else [],
            "contacts": [],
            "bodies": {"arm": [i]},
            "panel": {"capacity": 5},
        }
        for i in range(120)
    ]
    frames[10]["contacts"] = [["/World/PowerSlide", "/World/arm/leftfinger"]]
    return {
        "rule_off": None,
        "frames": frames,
        "result": {"source_score": 0, "events": [{"t": 3.78}, {"t": 6.0}]},
    }


class MovieTests(unittest.TestCase):
    def test_windows_and_terminal_score(self):
        trial = example()
        rate, rows = schedule(trial, 3, 8)
        playback = {index: speed for index, speed, _ in rows}
        self.assertEqual(rate, 24)
        self.assertEqual(rows[0][0], 0)
        self.assertEqual(rows[-1], (119, 0, 48))
        self.assertEqual(list(playback), sorted(set(playback)))
        self.assertEqual(len(rows), len(playback))
        for index in [10, 41, 67, 74, 75, 118]:
            self.assertIn(index, playback)
        self.assertEqual(playback[0], 8)
        self.assertEqual(playback[41], 1)
        self.assertEqual(playback[75], 1)
        self.assertTrue(all(repeat > 0 for _, _, repeat in rows))

    def test_event_preview_and_pilot(self):
        trial = example()
        rate, rows = schedule(trial, 3, 8, events_only=True)
        self.assertTrue(all(speed == 0 and hold == rate for _, speed, hold in rows))
        self.assertEqual([k for k, _, _ in rows], [0, 10, 41, 67, 74, 75, 118, 119])
        _, pilot = schedule(trial, 3, 8, seconds=2)
        self.assertEqual(pilot[-1][0], 39)
        self.assertTrue(all(index <= 39 for index, _, _ in pilot))

    def test_invalid_recording(self):
        trial = example()
        trial["rule_off"] = "power_limit"
        with self.assertRaises(ValueError):
            schedule(trial, 3, 8)
        trial = example()
        trial["frames"][-1]["score"] = 2
        with self.assertRaises(ValueError):
            schedule(trial, 3, 8)
        trial = example()
        trial["frames"][-1]["t"] = 0
        with self.assertRaises(ValueError):
            schedule(trial, 3, 8)

    def test_identical_pose_can_share_pixels_across_plans(self):
        a, b = example()["frames"][:2]

        def key(f, scene="panda", view="sensor", size=(1280, 720)):
            return image_key(scene, f, view, size)

        self.assertEqual(key(a), key(dict(a, plan="lose", t=20)))
        self.assertNotEqual(key(a), key(b))
        self.assertNotEqual(key(a), key(a, scene="ur5e"))
        self.assertNotEqual(key(a), key(a, view="wrist"))
        self.assertNotEqual(key(a), key(a, size=(3840, 2160)))
        self.assertNotEqual(key(a), key(dict(a, panel={"capacity": 9})))

    def test_resume_after_interruption(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "frame.png"
            self.assertFalse(cached(image))
            image.write_bytes(b"sample")
            self.assertFalse(cached(image))
            meta = {
                "key": "frame",
                "quality": QUALITY,
                "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
            }
            image.with_suffix(".json").write_text(json.dumps(meta))
            self.assertTrue(cached(image))
            image.write_bytes(b"damaged")
            self.assertFalse(cached(image))
