"""Seeded counterexamples to assigning each item to the nearest free space."""
import itertools
import random

NAMES = ("memo", "folio", "pencil_tin", "sketchbook", "journal")
# Box envelopes in metres. Sleeves and covers are included.
HEIGHTS = dict(zip(NAMES, (.044, .054, .049, .038, .042)))
SIZES = dict(zip(NAMES, ((.084, .074), (.157, .140), (.082, .190), (.126, .105), (.105, .142))))
PADS = ((.110, .101), (.190, .169), (.098, .218), (.155, .129), (.132, .167))
COLUMNS = (-.72, -.36, 0, .36, .72)
DESK_Y = .265
TRAY_Y = -.270


def layout(seed):
    rng = random.Random(seed)
    pads = list(PADS)
    rng.shuffle(pads)
    locations = list(COLUMNS)
    # The memo sits across from the only pad wide enough for the folio.
    first = locations.pop(pads.index(PADS[1]))
    rng.shuffle(locations)
    starts = {name: (x + rng.uniform(-.013, .013), TRAY_Y + rng.uniform(-.012, .012))
              for name, x in zip(NAMES, [first] + locations)}
    return {"starts": starts, "pads": pads}


def assignments(scene):
    """Enumerate perfect matches for this five-item problem."""
    for order in itertools.permutations(range(len(NAMES))):
        if all(all(side <= limit for side, limit in zip(SIZES[name], scene["pads"][slot]))
               for name, slot in zip(NAMES, order)):
            yield order


def nearest(scene):
    free = list(range(len(NAMES)))
    result = []
    for name in NAMES:
        x, _ = scene["starts"][name]
        slot = min(free, key=lambda i: abs(COLUMNS[i] - x))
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
    return {"layout": scene, "valid_assignments": len(matches),
            "folio_column": scene["pads"].index(PADS[1]), "problems": problems}
