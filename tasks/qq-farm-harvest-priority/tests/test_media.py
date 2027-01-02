"""The original public stills must match the current reset views."""

import unittest
from pathlib import Path


class ResetViews(unittest.TestCase):
    def test_public_views(self):
        media = Path(__file__).resolve().parents[1] / "media"
        for public, source in [
            ("greenhouse.jpg", "greenhouse.jpg"),
            ("start.png", "robot.png"),
        ]:
            with self.subTest(public=public):
                self.assertTrue(
                    (media / public).read_bytes()
                    == (media / "preview" / source).read_bytes(),
                    f"Run preview.py to synchronize {public}",
                )
