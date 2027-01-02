"""Audit open sources without network access. Verify cached originals where present."""

import json
import os
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch
from urllib.parse import urlsplit

from env.get_assets import LISTS, bring, here, location

MANIFEST = json.loads(LISTS.read_text(encoding="utf-8"))
CATALOG = json.loads(LISTS.with_name("stuffs.json").read_text(encoding="utf-8"))


class Assets(unittest.TestCase):
    def test_catalog_and_downloader_agree(self):
        for kind in ("models", "skies", "surfaces"):
            distinct = {name for name in CATALOG[kind] if ":" not in name}
            self.assertEqual(distinct, {a["name"] for a in MANIFEST[kind]})
            for name in set(CATALOG[kind]) - distinct:
                self.assertIn(name.partition(":")[0], CATALOG["models"])

    def test_only_pinned_open_sources(self):
        paths = set()
        for kind, assets in MANIFEST.items():
            for asset in assets:
                self.assertEqual(
                    asset["license"],
                    {
                        "fonts": "Apache-2.0",
                        "robots": "NVIDIA Isaac Sim Additional Software and Materials License",
                    }.get(kind, "CC0"),
                )
                self.assertTrue(asset["page"].startswith("https://"))
                for url, files in asset["downloads"]:
                    parsed = urlsplit(url)
                    self.assertEqual(parsed.scheme, "https")
                    self.assertIn(
                        parsed.hostname,
                        (
                            "dl.polyhaven.org",
                            "ambientcg.com",
                            "raw.githubusercontent.com",
                            "omniverse-content-production.s3-us-west-2.amazonaws.com",
                        ),
                    )
                    for name, size, md5, _ in files:
                        p = PurePosixPath(name)
                        self.assertFalse(p.is_absolute() or ".." in p.parts)
                        self.assertNotIn(name, paths)
                        paths.add(name)
                        self.assertGreater(size, 0)
                        self.assertRegex(md5, "^[a-f0-9]{32}$")

    def test_populated_service_galleries(self):
        self.assertEqual(len(MANIFEST["models"]), 26)
        self.assertTrue(all(m["library"] == "Poly Haven" for m in MANIFEST["models"]))

    def test_public_robot_layers(self):
        (assembly,) = MANIFEST["robots"]
        prefix = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/IsaacLab/Robots/"
        names = set()
        total = 0
        for url, files in assembly["downloads"]:
            ((name, size, _, _),) = files
            self.assertEqual(url, prefix + name)
            names.add(str(PurePosixPath(name).relative_to("KukaAllegro")))
            total += size
        self.assertEqual(
            names,
            {
                "kuka.usd",
                "Props/collisions.usd",
                "Props/materials.usd",
                "Props/visuals.usd",
                "configuration/allegro.usd",
                "configuration/allegro_primitive_collider.usd",
                "configuration/kuka.usd",
                "configuration/kuka_primitive_collider.usd",
            },
        )
        self.assertEqual(total, 90_655_496)

    def test_external_entry_is_read_only_and_independent_of_scenery(self):
        scratch = LISTS.parents[1] / "recordings"
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            entry = Path(tmp) / "assembly.usd"
            entry.write_bytes(b"incomplete")
            with (
                patch.dict(os.environ, FW_KUKA_USD=str(entry)),
                patch("env.get_assets.load") as fetch,
            ):
                layers = MANIFEST["robots"][0]["downloads"]
                for url, files in layers:
                    name, size, md5, _ = files[0]
                    relative = Path(name).relative_to("KukaAllegro")
                    expected = (
                        entry
                        if relative == Path("kuka.usd")
                        else entry.parent / relative
                    )
                    self.assertEqual(location(name), expected)
                    self.assertFalse(here(name, size, md5))
                    with self.assertRaisesRegex(ValueError, "FW_KUKA_USD"):
                        bring(url, files)
                self.assertFalse(location("more/a").is_relative_to(entry.parent))
                self.assertEqual(list(entry.parent.iterdir()), [entry])
                self.assertEqual(entry.read_bytes(), b"incomplete")
                fetch.assert_not_called()

    def test_cache_integrity(self):
        for assets in MANIFEST.values():
            for asset in assets:
                for _, files in asset["downloads"]:
                    for name, size, md5, _ in files:
                        if location(name).exists():
                            self.assertTrue(here(name, size, md5), name)
