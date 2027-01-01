"""Whether the list of what the level shows, env/haul/stuffs.json, fits the list of what get_assets.py downloads, env/assets.json.
Needs nothing."""

import json
import unittest
from pathlib import Path

ENV = Path(__file__).resolve().parents[1] / "env"
PICTURES = ("diffuse", "normal", "arm", "cut", "shine")


class Lists(unittest.TestCase):
    def setUp(self):
        self.known = json.loads((ENV / "haul/stuffs.json").read_text(encoding="utf-8"))
        self.assets = json.loads((ENV / "assets.json").read_text(encoding="utf-8"))
        kinds = ("surfaces", "models", "skies")
        self.loaded = {file[0] for kind in kinds for asset in self.assets[kind] for _, files in asset["downloads"] for file in files}
        self.shown = {about[k] for about in self.known["surfaces"].values() for k in PICTURES if about.get(k)}

    def test_whatever_is_downloaded_or_made_is_known(self):
        cut = (ENV / "haul/made.py").read_text(encoding="utf-8")  # it cuts the views through windows and doors out of some skies
        for kind in ("surfaces", "models", "skies"):
            names = [asset["name"] for asset in self.assets[kind]]
            self.assertEqual([name for name in names if name not in self.known[kind] and f'"{name}"' not in cut], [])
        self.assertEqual([name for name in self.assets["made"] if name not in self.known["surfaces"]], [])

    def test_every_model_wears_its_own_pictures(self):
        """Without them it is drawn in plain gray, and nothing says so."""
        pictures = {file for file in self.loaded if file.startswith("models/") and "/textures/" in file}
        self.assertEqual(sorted(pictures - self.shown), [])
        bare = [name for name in self.known["models"] if not any(surface.startswith(f"{name}:") for surface in self.known["surfaces"])]
        self.assertEqual(bare, [])

    def test_the_pictures_of_every_model_are_downloaded(self):
        ours = tuple(f"models/{asset['name']}/" for asset in self.assets["models"])
        self.assertEqual(sorted(file for file in self.shown - self.loaded if file.startswith(ours)), [])


if __name__ == "__main__":
    unittest.main()
