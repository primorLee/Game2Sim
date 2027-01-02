"""Length and coordinate conventions for the twin haul. SI except the placards (mm)."""

from random import Random

DT = 0.002
X = 0.617
Y = 0.6
ROWS = (-Y, Y)
START = 0.230
EYE = 0.058
PAD = 0.032
PICK = 0.520
FORK = PICK - PAD
GEM = 0.022
GATE = 1.335
SLOTS = (-0.19, 0.19)
LATCH = 0.60
STILL = 0.30
PARK = 0.64
LIMIT = 90.0
TOL = 0.014
CENTRE = 0.025
GEMS = tuple("gem" + str(i) for i in range(6))
LOOSE = ("cart", "grip0", "grip1") + GEMS


def layout(seed):
    if type(seed) is not int or seed < 0:
        raise ValueError("non-negative integer seed required")
    r = Random(12071 + seed // 2)
    mean = r.randint(242, 248)
    split = r.randint(23, 33) * (-1 if seed % 2 else 1)
    direction = r.choice((-1, 1))
    targets = [
        direction * r.randint(a, b)
        for a, b in ((940, 1320), (2280, 2620), (3650, 4060))
    ]
    return dict(
        version=2,
        lines=[mean - split, mean + split],
        mass_g=r.randint(354, 438),
        targets=targets,
        heights=[r.randint(328, 356), r.randint(303, 323)],
        direction=direction,
    )


def active(s, off):
    if set(off) - {"unequal_lines", "dwell"}:
        raise ValueError("unknown intervention")
    if "unequal_lines" not in off:
        return s
    return dict(s, lines=[sum(s["lines"]) // 2] * 2)


def bays(s):
    return [
        (v * 0.001, s["heights"][i] * 0.001) for i, v in enumerate(s["targets"][:2])
    ]


def fixed(s):
    """Collider list shared with the viewer. xyz are centres, dimensions are full lengths."""
    yield "road", (0.0, 0.0, -0.06), (0.838, 11.0, 0.12)
    for prefix, y0 in (("start", 0.0), ("exit", 0.001 * s["targets"][-1])):
        for j, y in enumerate(ROWS):
            key = prefix + str(j)
            yield key + "shoe", (X, y0 + y, 0.120), (0.184, 0.214, 0.1)
            yield key + "cantilever", (0.602, y0 + y, -0.043), (0.366, 0.204, 0.086)
            yield key + "bed", (X, y0 + y, 0.035), (0.364, 0.214, 0.070)
            for k, d in enumerate((-1, 1)):
                yield (
                    key + "post" + str(k),
                    (X + d * 0.163, y0 + y, 0.273),
                    (0.032, 0.040, 0.406),
                )
                yield (
                    key + "fork" + str(k),
                    (X + d * 0.029, y0 + y, FORK - 0.005),
                    (0.018, 0.118, 0.010),
                )
                yield (
                    key + "neck" + str(k),
                    (X + d * 0.105, y0 + y, FORK - 0.006),
                    (0.144, 0.026, 0.012),
                )
    for i, (y0, z) in enumerate(bays(s)):
        y = y0 + SLOTS[i]
        yield f"bin{i}wall", (X - 0.0305, y, GATE + 0.062), (0.010, 0.216, 0.118)
        for k, h in enumerate((0.017, 0.098)):
            yield f"bin{i}bar{k}", (X + 0.0305, y, GATE + h), (0.010, 0.216, 0.009)
        yield f"bin{i}hood", (X - 0.103, y, GATE + 0.137), (0.300, 0.246, 0.032)
        yield f"bin{i}jack", (X - 0.198, y, GATE + 0.0675), (0.056, 0.20, 0.107)
        for j in range(4):
            yield (
                f"bin{i}rib{j}",
                (X, y + (j - 1.5) * 0.070, GATE + 0.062),
                (0.054, 0.011, 0.118),
            )


def tray():
    yield "spine", (0.0, 0.0, -0.009), (0.148, 1.248, 0.042)
    for i, d in enumerate((-1, 1)):
        yield f"edge{i}", (d * 0.079, 0.0, 0.025), (0.010, 0.826, 0.066)
    for j, y in enumerate((-0.409, 0.0, 0.409)):
        yield f"rib{j}", (0.0, y, 0.034), (0.148, 0.009, 0.044)


def signed_length(mm):
    """Rope cap after the 25 mm distance tolerance in the 4.5 USD adapter."""
    return mm * 0.001 - 0.025


def faults(s):
    problems = []
    lengths = s["lines"]
    if (
        min(lengths) < 206
        or max(lengths) > 284
        or not 46 <= abs(lengths[0] - lengths[1]) <= 66
    ):
        problems.append("line working range")
    if not 354 <= s["mass_g"] <= 438:
        problems.append("empty cart mass")
    if s["direction"] not in (-1, 1):
        problems.append("lane direction")
    a, b, d = [mm * s["direction"] for mm in s["targets"]]
    if a < 900 or b - a < 930 or d - b < 1000:
        problems.append("overlapping stations")
    if d + 1000 > 5480:
        problems.append("runway ends before dock")
    if min(s["heights"]) < 300 or max(s["heights"]) > 360:
        problems.append("hold envelope")
    if (max(s["heights"]) + max(lengths)) * 0.001 + PAD + EYE > 0.742:
        problems.append("vertical reach")
    if min(lengths) * 0.001 < PICK - PAD - START - EYE:
        problems.append("line initially taut")
    if 2 * Y <= 0.96:
        problems.append("chassis clearance")
    return problems
