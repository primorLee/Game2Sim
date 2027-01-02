"""Audit open sources without network access. Verify cached originals where present."""

import json
import unittest
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from env.get_assets import LISTS, ROOT, here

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
        self.assertEqual(len(MANIFEST["robots"][0]["downloads"]), 3)

    def test_cache_integrity(self):
        for assets in MANIFEST.values():
            for asset in assets:
                for _, files in asset["downloads"]:
                    for name, size, md5, _ in files:
                        if (ROOT / name).exists():
                            self.assertTrue(here(name, size, md5), name)
