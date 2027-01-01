"""Desk pad footprints and deliberately conflicting nearest placements. SI units."""

import itertools
import random

NAMES = ("memo", "folio", "pencil_tin", "sketchbook", "journal")
SIZES = dict(
    zip(NAMES, ((0.057, 0.041), (0.112, 0.061), (0.120, 0.035), (0.091, 0.047), (0.080, 0.056)))
)
HEIGHTS = dict(zip(NAMES, (0.041, 0.053, 0.047, 0.042, 0.046)))
PADS = ((0.073, 0.055), (0.127, 0.078), (0.136, 0.049), (0.106, 0.062), (0.096, 0.074))
COLUMNS = (-0.264, -0.132, 0.0, 0.132, 0.264)
DESK_X = 0.366
TRAY_X = 0.549
MAT = (0.175, 0.694)
COVER_Z = 0.077
RIDGE = -0.060
OPEN_STROKE = 0.158


def layout(seed):
    rng = random.Random(seed)
    pads = list(PADS)
    rng.shuffle(pads)
    locations = list(COLUMNS)
    # Align the smallest item with the only bay large enough for the folder.
    first = locations.pop(pads.index(PADS[1]))
    rng.shuffle(locations)
    starts = {
        name: [round(TRAY_X + rng.uniform(-0.006, 0.006), 5), round(y + rng.uniform(-0.005, 0.005), 5)]
        for name, y in zip(NAMES, [first] + locations)
    }
    return {"starts": starts, "pads": pads}


def assignments(scene):
    for order in itertools.permutations(range(len(NAMES))):
        if all(
            all(side <= limit for side, limit in zip(SIZES[name], scene["pads"][slot]))
            for name, slot in zip(NAMES, order)
        ):
            yield order


def nearest(scene):
    free = list(range(len(NAMES)))
    result = []
    for name in NAMES:
        y = scene["starts"][name][1]
        slot = min(free, key=lambda i: abs(COLUMNS[i] - y))
        free.remove(slot)
        result.append(slot)
    return tuple(result)


def describe(seed):
    scene = layout(seed)
    matches = list(assignments(scene))
    problems = []
    if not matches:
        problems.append("No legal layout")
    if nearest(scene) in matches:
        problems.append("The paired policies agree")
    for name, (x, y) in scene["starts"].items():
        if abs(x - TRAY_X) + SIZES[name][0] / 2 >= 0.079 or abs(y) + SIZES[name][1] / 2 >= 0.392:
            problems.append("Carton overhang")
    return {
        "layout": scene,
        "valid_assignments": len(matches),
        "folio_column": scene["pads"].index(PADS[1]),
        "problems": problems,
    }
