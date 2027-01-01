"""The visual download has a fixed, reviewed allow list and always stays local."""

import json
import unittest
from pathlib import PurePosixPath
from urllib.parse import urlparse

from env.get_assets import LISTS, ROOT, here, right

ASSETS = json.loads(LISTS.read_text(encoding="utf-8"))
ITEMS = [item for group in ASSETS.values() for item in group]
FILES = [spec for item in ITEMS for _, entries in item["downloads"] for spec in entries]


class Assets(unittest.TestCase):
    def test_provenance(self):
        self.assertEqual(len({row[0] for row in FILES}), len(FILES))
        self.assertEqual({item["name"] for item in ASSETS["skies"]}, {"modern_evening_street"})
        for item in ITEMS:
            with self.subTest(asset=item["name"]):
                self.assertTrue(item["page"].startswith("https://"))
                self.assertIn(item["license"], ("Apache-2.0", "CC0", "Official Isaac Sim USD"))
                for url, entries in item["downloads"]:
                    self.assertEqual("https", urlparse(url).scheme)
                    self.assertTrue(entries)
                    for path, size, digest, member in entries:
                        self.assertFalse(PurePosixPath(path).is_absolute())
                        self.assertNotIn("..", PurePosixPath(path).parts)
                        self.assertGreater(size, 0)
                        self.assertRegex(digest, "^[a-f0-9]{32}$")

    def test_usd_package(self):
        package = {
            f[0]: f for item in ASSETS["robot"] for _, specifications in item["downloads"] for f in specifications
        }
        self.assertEqual(len(package), 14)
        self.assertEqual(package["ridgeback/ridgeback_franka.usd"][2], "30ac2aca6d4c4c22de8a33c1d78e6582")
        for item in ASSETS["robot"]:
            self.assertIn("/Robots/Clearpath/RidgebackFranka/", item["downloads"][0][0])

    def test_bad_checksum_or_length_fails(self):
        self.assertFalse(right(b"x", 1, "0" * 32))
        self.assertFalse(right(b"x", 2, "9dd4e461268c8034f5c8564e155c67a6"))

    @unittest.skipUnless((ROOT / "ridgeback/ridgeback_franka.usd").is_file(), "run python -m env.get_assets")
    def test_all_downloaded_bytes(self):
        for path, size, digest, _ in FILES:
            with self.subTest(path=path):
                self.assertTrue(here(path, size, digest))
        for name, item in json.loads(LISTS.with_name("stuffs.json").read_text())["surfaces"].items():
            for key in ("diffuse", "normal", "arm", "cut", "shine"):
                if item.get(key):
                    self.assertTrue((ROOT / item[key]).is_file(), name)
