"""Stores, pump spares and inspection equipment on the raised perimeter galleries.

Each tuple describes a reserved slot on the ledge. Fit the transformed scan
inside it, preserving aspect ratio, then use the lowest vertex as the foot.
"""

from math import pi

from env.fixtures import SHELF_Z
from env.layout import HALF, LENGTH, SHELF
from env.metalwork import (
    BASALT,
    BEAM,
    BLACK,
    BRASS,
    CAST,
    EDGE,
    IRON,
    WOOD,
    Parts,
)
from env.shapes import Part, bounds, cylinder, moved, placed, ring, scaled
from env.stuff import known, scan

# x, reserved width, scan, yaw relative to the inward normal. The longer
# implements lie on a joiner's bench. A single lamp rig is taken from a set.
NORTH = (
    (0.64, 0.70, "Barrel_01", 0.1),
    (1.40, 0.70, "barrel_03", -0.18),
    (2.15, 0.60, "rock_moss_set_01", 0.4),
    (2.82, 0.62, "anthurium_botany_01", -0.4),
    (3.68, 0.82, "wooden_crate_01", 0.16),
    (4.46, 0.55, "metal_jerrycan_green", -0.4),
    (5.10, 0.62, "metal_toolbox", 0.07),
    (5.65, 0.36, "oil_tin", -0.3),
    (6.67, 0.64, "flood_lights", 0),
    (7.45, 0.70, "wine_barrel_01", 0.2),
    (8.17, 0.59, "wooden_lantern_01", -0.14),
    (8.85, 0.64, "calathea_orbifolia_01", 0.1),
    (9.71, 0.75, "vintage_suitcase", 0.05),
    (10.42, 0.54, "can_rusted", 0.15),
    (11.19, 0.70, "barrel_stove", 0),
    (11.92, 0.57, "metal_jerrycan", 0.23),
    (12.68, 0.69, "rock_moss_set_01", -0.2),
    (13.45, 0.71, "anthurium_botany_01", 0.6),
    (14.35, 0.64, "wooden_lantern_01", 0.07),
    (15.28, 0.75, "rock_moss_set_01", 0.1),
    (16.05, 0.65, "calathea_orbifolia_01", -0.45),
    (16.85, 0.76, "industrial_pastic_container", pi / 2),
    (17.79, 0.80, "wooden_crate_01", -0.1),
    (18.62, 0.60, "bench_vice_01", 0.02),
    (19.16, 0.33, "small_oil_can_01", -0.3),
    (19.85, 0.92, "crowbar_01", 0.14),
    (20.79, 0.68, "old_tyre", 0),
    (21.56, 0.67, "Barrel_01", 0.1),
    (22.50, 0.70, "rock_moss_set_01", -0.1),
    (23.28, 0.67, "calathea_orbifolia_01", 0.3),
    (24.10, 0.66, "wooden_lantern_01", -0.05),
)

SOUTH = (
    (0.62, 0.66, "barrel_03", 0.18),
    (1.51, 0.73, "rock_moss_set_01", 0.3),
    (2.27, 0.64, "calathea_orbifolia_01", -0.45),
    (3.37, 0.86, "wooden_crate_01", -0.05),
    (4.27, 0.64, "plastic_crate_02", 0.27),
    (5.11, 0.68, "plastic_crate_03", -0.17),
    (5.91, 0.63, "industrial_pastic_container", pi / 2),
    (6.66, 0.69, "rock_moss_set_01", -0.45),
    (7.52, 0.62, "anthurium_botany_01", 0.22),
    (8.38, 0.76, "wine_barrel_01", 0.1),
    (9.21, 0.67, "wooden_lantern_01", 0.08),
    (10.07, 0.65, "flood_lights", -0.07),
    (11.04, 0.60, "metal_jerrycan_green", -0.6),
    (11.86, 0.61, "barrel_03", 0.1),  # Leave the valve wheel clear of the upper hoop.
    (12.52, 0.65, "calathea_orbifolia_01", 0.18),
    (13.33, 0.70, "rock_moss_set_01", -0.12),
    (14.14, 0.61, "wooden_lantern_01", 0.12),
    (15.13, 0.69, "anthurium_botany_01", -0.2),
    (16.05, 0.74, "rock_moss_set_01", 0.15),
    (16.99, 0.63, "barrel_03", -0.18),
    (17.95, 0.83, "vintage_hand_drill", -0.12),
    (18.97, 1.05, "sledgehammer_01", 0.08),
    (20.14, 0.65, "metal_toolbox", -0.11),
    (20.85, 0.61, "metal_jerrycan", -0.3),
    (21.66, 0.80, "wooden_crate_01", 0.14),
    (22.64, 0.65, "wooden_lantern_01", 0.1),
    (23.44, 0.64, "anthurium_botany_01", 0.6),
    (24.18, 0.66, "wine_barrel_01", -0.11),
)
BENCH = {
    "crowbar_01",
    "sledgehammer_01",
    "vintage_hand_drill",
    "bench_vice_01",
    "small_oil_can_01",
    "metal_toolbox",
}
LEDGE_Y = SHELF + 0.345
WORKTOP = 0.847


def subset(name, k):
    parts = list(known()["models"][name]["parts"])
    if name == "flood_lights":
        return [
            part for part in parts if part.startswith("flood_lights_standing_double_a_")
        ]
    if name == "vintage_suitcase":
        return [part for part in parts if part.startswith("vintage_suitcase_01_")]
    if name in ("rock_moss_set_01", "anthurium_botany_01", "calathea_orbifolia_01"):
        return parts[k % len(parts)]
    return None


def scans():
    """Yield the model, its installed geometry and the exact supporting plane."""
    for sign, slots in ((1, NORTH), (-1, SOUTH)):
        used = 0
        for k, (x, width, name, yaw) in enumerate(slots):
            if not (used < x - width / 2 and x + width / 2 < LENGTH):
                raise ValueError(f"overlap on the service ledge at {x}")
            used = x + width / 2
            raw = scan(name, back=False, only=subset(name, k))
            lean = (
                pi / 2
                if name in ("crowbar_01", "sledgehammer_01", "vintage_hand_drill")
                else 0
            )
            roll = pi / 2 if name == "old_tyre" else 0
            model = placed(raw, yaw=yaw + (pi if sign > 0 else 0), lean=lean, roll=roll)
            lo, hi = bounds(model)
            size = hi - lo
            scale = min((width - 0.045) / size[0], 0.58 / size[1], 1.10 / size[2], 1.22)
            foot = WORKTOP if name in BENCH else SHELF_Z
            delta = (
                x - scale * (lo[0] + hi[0]) / 2,
                sign * LEDGE_Y - scale * (lo[1] + hi[1]) / 2,
                foot - scale * lo[2],
            )
            fitted = [
                Part(moved(scaled(mesh, scale), delta), paint) for mesh, paint in model
            ]
            yield name, fitted, foot
        # Wall lights are mounted by their flat rear face to backing plates.
        for x in (3.96, 9.43, 15.73, 20.14, 23.90):
            fixture = scan("security_light", (None, None, 0.40), back=False)
            model = placed(fixture, yaw=pi if sign > 0 else 0)
            lo, hi = bounds(model)
            pos = (x, sign * (HALF - 0.38) - (hi[1] if sign > 0 else lo[1]), 2.20)
            yield "security_light", placed(model, pos), pos[2]


def stores():
    p = Parts()
    installed = set()
    for name, model, foot in scans():
        lo, hi = bounds(model)
        if (
            lo[1] * hi[1] <= 0
            or min(abs(lo[1]), abs(hi[1])) < SHELF
            or max(abs(lo[1]), abs(hi[1])) > HALF
            or abs(lo[2] - foot) > 1e-5
        ):
            raise ValueError(f"misplaced {name}")
        installed.add(name)
        p.extend(model)
        if name == "security_light":
            sign = 1 if lo[1] > 0 else -1
            x = (hi[0] + lo[0]) / 2
            p.box(CAST, (x, sign * (HALF - 0.19), 2.40), (0.125, 0.19, 0.151), 0.01)
    if installed != set(known()["models"]):
        raise ValueError("unplaced scans in the asset catalogue")
    for sign, slots in ((1, NORTH), (-1, SOUTH)):
        y = sign * LEDGE_Y
        for x, width, name, _ in slots:
            if name not in BENCH:
                continue
            for d in (-1, 1):
                p.box(
                    BEAM,
                    (x + d * (width / 2 - 0.061), y, 0.565),
                    (0.038, 0.243, 0.237),
                    0.005,
                )
            p.box(WOOD, (x, y, WORKTOP - 0.032), (width / 2, 0.31, 0.032), 0.006)
            p.box(
                IRON, (x, y - sign * 0.30, WORKTOP - 0.069), (width / 2, 0.012, 0.026)
            )
    return p.done()


def winch():
    """A bronze capstan with a timber drum, a ratchet ring and wound black cable."""
    p = Parts()
    p.box(BASALT, (0, 0, 0.08), (0.28, 0.275, 0.08), 0.012)
    p.disc(CAST, (0, 0, 0.20), 0.235, 0.064)
    p.disc(WOOD, (0, 0, 0.49), 0.172, 0.23)
    for z in (0.27, 0.71):
        p.disc(IRON, (0, 0, z), 0.265, 0.021)
        p.rim(BRASS, (0, 0, z), 0.256, 0.012)
    for i in range(15):
        p.add(BLACK, ring(0.204, 0.013, (0, 0, 0.302 + i * 0.027)))
    p.add(EDGE, cylinder(0.082, 0.056, (0, 0, 0.754), 8))
    for k in range(6):
        p.add(
            BRASS,
            moved(
                cylinder(0.017, 0.072, (0, 0, 0), 12),
                (0.0, 0.0, 0.787),
                lean=pi / 2,
                yaw=pi * k / 6,
            ),
        )
    return p.done()
