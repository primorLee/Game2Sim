"""Deterministic workbench and alchemy-map layout generator for Potion Craft.

Imports no simulator, so scan_layouts.py and bare-Python CI tests run in milliseconds.
"""

import math
import random

GENERATOR_VERSION = 1

HERB_NAMES = ("waterbloom", "firebell", "terraria", "windbloom")

# Base unground (1.0x) cardinal vectors on the Water-base Alchemy Map (map units).
# Full grinding in the stone mortar scales reach to 2.0x.
BASE_HERB_VECTORS = {
    "waterbloom": (4.25, 0.30),   # East
    "firebell": (-4.25, 0.30),    # West
    "windbloom": (0.30, 3.85),    # North
    "terraria": (-0.30, -3.85),   # South
}

# Four canonical Water-Map customer potion orders, using exact Wiki base gold prices.
ORDERS = (
    {
        "effect": "Frost",
        "base_gold": 20.0,
        "primary_herb": "waterbloom",
        "secondary_herb": "windbloom",
    },
    {
        "effect": "Fire",
        "base_gold": 24.5,
        "primary_herb": "firebell",
        "secondary_herb": "windbloom",
    },
    {
        "effect": "Poisoning",
        "base_gold": 12.5,
        "primary_herb": "firebell",
        "secondary_herb": "terraria",
    },
    {
        "effect": "Healing",
        "base_gold": 10.0,
        "primary_herb": "waterbloom",
        "secondary_herb": "terraria",
    },
)

WORKBENCH_Z = 0.660
PANDA_BASE = (0.04, -0.06, 0.700)
PANDA_MAX_REACH_M = 0.845
XARM7_BASE = (0.04, -0.20, 0.560)
XARM7_MAX_REACH_M = 0.705
STRETCH_AISLE_Y = -0.085
STRETCH_MIN_Y_REACH = -0.780
STRETCH_MAX_Y_REACH = -0.280

STATION_RADII_M = {
    "cauldron": 0.115,
    "mortar": 0.082,
    "bellows": 0.062,
    "water_ewer": 0.052,
    "herb_bowl": 0.044,
}


def _rotate(vec, rad):
    c, s = math.cos(rad), math.sin(rad)
    return (round(vec[0] * c - vec[1] * s, 4), round(vec[0] * s + vec[1] * c, 4))


def _seg_point_dist(a, b, p):
    abx, aby = b[0] - a[0], b[1] - a[1]
    apx, apy = p[0] - a[0], p[1] - a[1]
    denom = abx * abx + aby * aby
    if denom <= 1e-12:
        return math.hypot(apx, apy)
    t = max(0.0, min(1.0, (apx * abx + apy * aby) / denom))
    cx, cy = a[0] + t * abx, a[1] + t * aby
    return math.hypot(p[0] - cx, p[1] - cy)


def _chord_length_in_circle(a, b, center, radius):
    """Length of segment a->b lying strictly inside circle(center, radius)."""
    steps = 200
    inside_steps = 0
    for i in range(steps):
        t = (i + 0.5) / steps
        x = a[0] + t * (b[0] - a[0])
        y = a[1] + t * (b[1] - a[1])
        if math.hypot(x - center[0], y - center[1]) <= radius:
            inside_steps += 1
    return math.dist(a, b) * (inside_steps / steps)


def plan_layout(seed, robot_kind="panda"):
    """Deterministically generate workbench station coordinates and alchemy recipe from `seed`."""
    rng = random.Random(int(seed))
    order = ORDERS[(int(seed) + rng.randint(0, 3)) % len(ORDERS)]
    angle_jitter = rng.uniform(-0.045, 0.045)
    herb_vectors = {name: _rotate(vec, angle_jitter) for name, vec in BASE_HERB_VECTORS.items()}

    primary = order["primary_herb"]
    secondary = order["secondary_herb"]
    v1_raw = herb_vectors[primary]
    v1_ground = (round(2.0 * v1_raw[0], 4), round(2.0 * v1_raw[1], 4))
    v2_raw = herb_vectors[secondary]

    overshoot_xy = (round(v1_ground[0] + v2_raw[0], 4), round(v1_ground[1] + v2_raw[1], 4))
    dilution_alpha = round(rng.uniform(0.60, 0.645), 4)
    target_xy = (
        round(dilution_alpha * overshoot_xy[0], 4),
        round(dilution_alpha * overshoot_xy[1], 4),
    )

    # Place skull bone hazard across the losing second leg: v2_raw -> overshoot_xy.
    bone_t = round(rng.uniform(0.30, 0.36), 4)
    bone_xy = (
        round(v2_raw[0] + bone_t * (overshoot_xy[0] - v2_raw[0]), 4),
        round(v2_raw[1] + bone_t * (overshoot_xy[1] - v2_raw[1]), 4),
    )
    bone_radius = round(rng.uniform(1.74, 1.84), 4)

    # Physical 3D workbench stations (in meters, rounded to 1 mm).
    cauldron_xy = (
        round(-0.030 + rng.uniform(-0.014, 0.014), 3),
        round(-0.560 + rng.uniform(-0.014, 0.014), 3),
    )
    bellows_xy = (
        round(cauldron_xy[0] - 0.195 + rng.uniform(-0.010, 0.010), 3),
        round(-0.425 + rng.uniform(-0.010, 0.010), 3),
    )
    water_ewer_xy = (
        round(-0.400 + rng.uniform(-0.016, 0.016), 3),
        round(-0.545 + rng.uniform(-0.016, 0.016), 3),
    )
    mortar_xy = (
        round(0.205 + rng.uniform(-0.012, 0.012), 3),
        round(-0.495 + rng.uniform(-0.012, 0.012), 3),
    )

    base_slots = [
        (0.365, -0.435),
        (0.490, -0.435),
        (0.365, -0.585),
        (0.490, -0.585),
    ]
    slot_xys = [
        (
            round(sx + rng.uniform(-0.010, 0.010), 3),
            round(sy + rng.uniform(-0.010, 0.010), 3),
        )
        for sx, sy in base_slots
    ]
    perm = list(HERB_NAMES)
    rng.shuffle(perm)
    herb_bowls = {herb: slot_xys[idx] for idx, herb in enumerate(perm)}

    return {
        "generator_version": GENERATOR_VERSION,
        "seed": int(seed),
        "robot_kind": robot_kind,
        "effect": order["effect"],
        "base_gold": order["base_gold"],
        "primary_herb": primary,
        "secondary_herb": secondary,
        "herb_vectors": herb_vectors,
        "dilution_alpha": dilution_alpha,
        "overshoot_xy": overshoot_xy,
        "target_xy": target_xy,
        "bone_xy": bone_xy,
        "bone_radius": bone_radius,
        "workbench_z": WORKBENCH_Z,
        "aisle_width_m": 1.15,
        "cauldron_xy": cauldron_xy,
        "bellows_xy": bellows_xy,
        "water_ewer_xy": water_ewer_xy,
        "mortar_xy": mortar_xy,
        "herb_bowls": herb_bowls,
    }


def faults(layout):
    """Inspect a planned layout and return human-readable fault names (empty list if valid)."""
    found = []
    robot_kind = layout.get("robot_kind", "panda")

    # 1. Check aisle passage clearance in front of workbench.
    if layout.get("aisle_width_m", 0.0) < 0.85:
        found.append("aisle blocked in front of workbench")

    # 2. Gather all physical touch targets and verify robot reachability.
    z0 = layout.get("workbench_z", WORKBENCH_Z)
    targets = [
        ("cauldron", layout["cauldron_xy"], round(z0 + 0.205, 3)),
        ("spoon", (layout["cauldron_xy"][0], round(layout["cauldron_xy"][1] - 0.045, 3)), round(z0 + 0.160, 3)),
        ("bellows", layout["bellows_xy"], round(z0 + 0.085, 3)),
        ("water_ewer", layout["water_ewer_xy"], round(z0 + 0.080, 3)),
        ("mortar", layout["mortar_xy"], round(z0 + 0.046, 3)),
        ("pestle", (layout["mortar_xy"][0], round(layout["mortar_xy"][1] - 0.095, 3)), round(z0 + 0.155, 3)),
    ]
    for herb, xy in layout["herb_bowls"].items():
        targets.append((f"herb_{herb}", xy, round(z0 + 0.035, 3)))

    unreachable = False
    for _, (tx, ty), tz in targets:
        if robot_kind == "panda":
            dx = tx - PANDA_BASE[0]
            dy = ty - PANDA_BASE[1]
            dz = tz - (PANDA_BASE[2] + 0.333)
            if math.sqrt(dx * dx + dy * dy + dz * dz) > PANDA_MAX_REACH_M:
                unreachable = True
        elif robot_kind == "xarm7":
            dx = tx - XARM7_BASE[0]
            dy = ty - XARM7_BASE[1]
            dz = tz - (XARM7_BASE[2] + 0.387)
            if math.sqrt(dx * dx + dy * dy + dz * dz) > XARM7_MAX_REACH_M:
                unreachable = True
        else:
            if not (-0.52 <= tx <= 0.56 and STRETCH_MIN_Y_REACH <= ty <= STRETCH_MAX_Y_REACH and 0.55 <= tz <= 1.05):
                unreachable = True
    if unreachable:
        found.append("station out of robot reach")

    # 3. Check pairwise station non-overlap on workbench.
    footprints = [
        ("cauldron", layout["cauldron_xy"], STATION_RADII_M["cauldron"]),
        ("mortar", layout["mortar_xy"], STATION_RADII_M["mortar"]),
        ("bellows", layout["bellows_xy"], STATION_RADII_M["bellows"]),
        ("water_ewer", layout["water_ewer_xy"], STATION_RADII_M["water_ewer"]),
    ]
    for herb, xy in layout["herb_bowls"].items():
        footprints.append((f"herb_{herb}", xy, STATION_RADII_M["herb_bowl"]))

    overlap = False
    for i in range(len(footprints)):
        for j in range(i + 1, len(footprints)):
            _, p1, r1 = footprints[i]
            _, p2, r2 = footprints[j]
            if math.dist(p1, p2) < (r1 + r2):
                overlap = True
    if overlap:
        found.append("stations overlap on workbench")

    # 4. Check alchemy-map solvability & separation between win, lose, and unground shortcut.
    origin = (0.0, 0.0)
    v1_raw = layout["herb_vectors"][layout["primary_herb"]]
    v1_ground = (2.0 * v1_raw[0], 2.0 * v1_raw[1])
    v2_raw = layout["herb_vectors"][layout["secondary_herb"]]
    over = layout["overshoot_xy"]
    target = layout["target_xy"]
    bone = layout["bone_xy"]
    r_bone = layout["bone_radius"]

    win_clear = min(
        _seg_point_dist(origin, v1_ground, bone),
        _seg_point_dist(v1_ground, over, bone),
        _seg_point_dist(over, target, bone),
    ) - r_bone
    lose_bone_len = (
        _chord_length_in_circle(origin, v2_raw, bone, r_bone)
        + _chord_length_in_circle(v2_raw, over, bone, r_bone)
    )
    unground_corner = (v1_raw[0] + v2_raw[0], v1_raw[1] + v2_raw[1])
    unground_min_dist = min(
        _seg_point_dist(origin, v1_raw, target),
        _seg_point_dist(v1_raw, unground_corner, target),
    )

    if win_clear < 0.25 or lose_bone_len < 2.65 or unground_min_dist <= 0.75:
        found.append("recipe unsolvable or bone hazard blocks winning route")

    return found


def estimate_win_path_m(layout):
    """Estimate end-effector travel distance (meters) of the winning 7-subgoal plan."""
    p_herb1 = layout["herb_bowls"][layout["primary_herb"]]
    p_herb2 = layout["herb_bowls"][layout["secondary_herb"]]
    p_mortar = layout["mortar_xy"]
    p_pestle = (p_mortar[0], p_mortar[1] - 0.065)
    p_caul = layout["cauldron_xy"]
    p_spoon = (p_caul[0], p_caul[1] - 0.045)
    p_ewer = layout["water_ewer_xy"]
    p_bellows = layout["bellows_xy"]
    waypoints = [
        (0.0, -0.35),
        p_herb1,
        p_mortar,
        p_pestle,
        p_mortar,
        p_caul,
        p_spoon,
        p_herb2,
        p_caul,
        p_spoon,
        p_ewer,
        p_caul,
        p_ewer,
        p_bellows,
    ]
    return sum(math.dist(waypoints[i], waypoints[i + 1]) for i in range(len(waypoints) - 1))
