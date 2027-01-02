"""Downloads the scans from Poly Haven that pilot/pack_scenery.py packs. All of them are CC0, see ASSETS.md.

    python -m pilot.fetch_scenery <folder for the downloads>
"""
import json
import sys
import urllib.request
from pathlib import Path

MATERIALS = ("weathered_brown_planks", "weathered_planks", "rough_wood", "worn_planks", "forest_ground_04", "forest_floor", "dirt", "rusty_corrugated_iron", "pine_bark", "rusty_metal_sheet")
MODELS = ("pine_tree_01", "fir_tree_01", "tree_stump_01", "wooden_crate_02", "barrel_03", "barrel_stove", "old_tyre", "covered_car", "metal_jerrycan", "wooden_lantern_01", "boulder_01", "fern_02", "old_military_crate", "dead_tree_trunk_02")
SKIES = ("belfast_sunset_puresky",)


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "scenery-fetch"}), timeout=120).read()


def save(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(get(url))


if __name__ == "__main__":
    target = Path(sys.argv[1])
    for slug in (*MATERIALS, *MODELS, *SKIES):
        files = json.loads(get(f"https://api.polyhaven.com/files/{slug}"))
        if slug in MATERIALS:
            for kind in ("Diffuse", "nor_gl", "arm"):
                save(target / slug / f"{kind}.jpg", files[kind]["1k"]["jpg"]["url"])
        elif slug in MODELS:
            main = files["gltf"]["1k"]["gltf"]
            save(target / slug / f"{slug}.gltf", main["url"])
            for name, part in main["include"].items():
                save(target / slug / name, part["url"])
        else:
            save(target / slug / f"{slug}_2k.hdr", files["hdri"]["2k"]["hdr"]["url"])
        print(slug, round(sum(p.stat().st_size for p in (target / slug).rglob("*") if p.is_file()) / 1e6, 1), "MB", flush=True)
