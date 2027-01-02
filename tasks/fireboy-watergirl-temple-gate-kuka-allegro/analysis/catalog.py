"""Render the per-file credits from the pinned manifest and check the installed scans."""

import argparse
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from env.get_assets import LISTS, here
from env.get_assets import ROOT as CACHE

ROOT = Path(__file__).resolve().parents[1]
MARK = "<!-- file inventory -->"
GROUPS = {
    "models": "Poly Haven models",
    "surfaces": "PBR surfaces",
    "skies": "Lighting probe",
    "fonts": "Roboto faces",
    "robots": "KUKA LBR iiwa and Allegro Hand",
}


def inventory(manifest):
    lines = []
    for key, title in GROUPS.items():
        rows = []
        for item in manifest[key]:
            for url, group in item["downloads"]:
                for filename, length, digest, member in group:
                    archive = f" · `{member}`" if member else ""
                    origin = f"[{item['library']} · {item['name']}]({item['page']})"
                    rows.append(
                        f"| `downloads/{filename}` | {item['by']} | {origin} | {item['license']} | [File]({url}){archive} | {length:,} | `{digest}` |"
                    )
        lines.extend(
            [
                "<details>",
                f"<summary>{title} ({len(rows)} files)</summary>",
                "",
                "| File or folder | Creator | Source | Licence | Download and ZIP member | Bytes | MD5 |",
                "|---|---|---|---|---|---:|---|",
                *rows,
                "",
                "</details>",
                "",
            ]
        )
    return "\n".join(lines)


def verify_packed_maps(manifest):
    """Read each generated channel back against the original greyscale image."""
    from PIL import Image, ImageChops

    channels = (
        ("R", "AmbientOcclusion", 255),
        ("G", "Roughness", None),
        ("B", "Metalness", 0),
    )
    for item in manifest["surfaces"]:
        if item["library"] != "ambientCG":
            continue
        folder = CACHE / "more" / item["name"]
        with Image.open(folder / "arm.png") as packed:
            for band, name, default in channels:
                file = folder / (name + ".jpg")
                if file.exists() or default is None:
                    with Image.open(file) as photo:
                        source = photo.convert("L")
                else:
                    source = Image.new("L", packed.size, default)
                observed = packed.getchannel(band)
                if (
                    observed.size != source.size
                    or ImageChops.difference(observed, source).getbbox()
                ):
                    raise ValueError(f"wrong packed {band} channel for {item['name']}")


def placements(manifest, write):
    from env.fixtures import SHELF_Z
    from env.galleries import BENCH, LEDGE_Y, NORTH, SOUTH, WORKTOP, scans
    from env.layout import HALF, LENGTH, SHELF
    from env.shapes import bounds
    from env.stuff import known, photographs

    # Scans can use bounding boxes during development. A release survey
    # must actually measure the pinned geometry and resolve the chosen maps.
    for asset in manifest["models"]:
        for _, group in asset["downloads"]:
            for path, size, md5, _ in group:
                if not here(path, size, md5):
                    raise ValueError(f"missing or modified model input: {path}")
    verify_packed_maps(manifest)
    for key in known()["surfaces"]:
        if photographs(key) is None:
            raise ValueError(f"incomplete texture set: {key}")
    rows, parts = [], Counter()
    for name, model, foot in scans():
        parts.update(paint.stuff for mesh, paint in model)
        lo, hi = bounds(model)
        side = 1 if lo[1] > 0 else -1
        y = sorted((side * lo[1], side * hi[1]))
        gap = y[0] - SHELF
        support = "ledge"
        if not (0 < lo[0] < hi[0] < LENGTH and gap > 0 and y[1] < HALF):
            raise ValueError(f"outside gallery: {name}")
        if name == "security_light":
            support, delta = "bracket", abs(y[1] - (HALF - 0.38))
        else:
            slots = NORTH if side == 1 else SOUTH
            if not any(
                n == name and x - span / 2 < lo[0] and hi[0] < x + span / 2
                for x, span, n, _ in slots
            ):
                raise ValueError(f"outside assigned slot: {name}")
            if name in BENCH:
                if y[0] < LEDGE_Y - 0.31 or y[1] > LEDGE_Y + 0.31:
                    raise ValueError(f"outside bench: {name}")
                support = "bench"
            delta = abs(lo[2] - (WORKTOP if name in BENCH else SHELF_Z))
        if delta > 1.0e-6 or abs(lo[2] - foot) > 1.0e-6:
            raise ValueError(f"unsupported: {name}")
        rows.append(
            [
                name,
                "north" if side == 1 else "south",
                support,
                *[round(float(v), 6) for v in (*lo, *hi, gap, delta)],
            ]
        )
    # The floodlight lens covers take a plain neutral finish. The lamp
    # bodies use the photographed surface and emission maps.
    plain = {k: n for k, n in parts.items() if k not in known()["surfaces"]}
    if plain != {"flood_lights:flood_lights_glass": 4}:
        raise ValueError(f"unexpected untextured parts: {plain}")
    if any(k not in parts for k in known()["surfaces"] if ":" in k):
        raise ValueError("unused model texture set")
    print(
        f"{sum(parts.values())} mesh parts, {len(parts) - len(plain)} model texture sets and {sum(plain.values())} plain lamp covers"
    )
    # Disjoint world-space boxes are sufficient to rule out intersections
    # between even irregularly shaped scans, including the overhead lamps.
    for a, b in combinations(rows, 2):
        if all(max(a[i], b[i]) < min(a[i + 3], b[i + 3]) for i in (3, 4, 5)):
            raise ValueError(f"overlapping scans: {a[0]}, {b[0]}")
    if {r[0] for r in rows} != {s["name"] for s in manifest["models"]}:
        raise ValueError("unplaced scan")
    header = [
        "model",
        "wall",
        "support",
        "min_x_m",
        "min_y_m",
        "min_z_m",
        "max_x_m",
        "max_y_m",
        "max_z_m",
        "clearance_m",
        "support_error_m",
    ]
    path = ROOT / "results" / "placements.csv"
    if write:
        with path.open("w", newline="", encoding="utf-8") as stream:
            csv.writer(stream, lineterminator="\n").writerows([header, *rows])
    with path.open(encoding="utf-8") as stream:
        expected = list(csv.reader(stream))
    if expected != [header, *[list(map(str, row)) for row in rows]]:
        raise ValueError("stale placement survey")
    print(
        f"{len(rows)} installed scans, minimum clearance {min(r[-2] for r in rows):.3f} m"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="rebuild the inventory and any requested measurements",
    )
    parser.add_argument(
        "--meshes",
        action="store_true",
        help="measure actual transformed scans from a populated cache",
    )
    args = parser.parse_args()
    manifest = json.loads(LISTS.read_text(encoding="utf-8"))
    page = ROOT / "ASSETS.md"
    head, marker, tail = page.read_text(encoding="utf-8").partition(MARK)
    if not marker:
        raise ValueError("missing inventory marker")
    new = "\n\n" + inventory(manifest)
    if args.write:
        page.write_text(head + MARK + new, encoding="utf-8")
    elif tail != new:
        raise ValueError("inventory differs from the manifest")
    print("Inventory matches the download manifest.")
    if args.meshes:
        placements(manifest, args.write)
