"""All lengths are in metres, seeds choose positions only."""

from random import Random

START = (0.535, -0.495)
HALF = (0.038, 0.064, 0.031)
MEATS = [
    ("boar", *START),
    ("lox", 0.717, -0.495),
    ("boar2", 0.90, -0.495),
    ("lox2", 0.59, -0.636),
    ("lox3", 0.77, -0.636),
]


def layout(seed):
    rng = Random(seed)

    def delta(r):
        return round(rng.uniform(-r, r), 5) if seed else 0

    return {
        "base": START[0] + 0.0215 + delta(0.017),
        "tray": delta(0.025),
        "raw": [
            (n, round(x + delta(0.007), 5), round(y + delta(0.003), 5))
            for n, x, y in MEATS
        ],
    }


def faults(cfg):
    """Conservative tests on loaded geometry, separate from a dynamic trial."""
    problems = []
    raw = cfg["raw"]
    if sorted(n for n, _, _ in raw) != sorted(n for n, _, _ in MEATS):
        problems.append("inventory")
    if not 0.50 <= cfg["base"] <= 0.62:
        problems.append("base")
    if abs(cfg["tray"]) > 0.065:
        problems.append("tray support")
    for j, (_, x, y) in enumerate(raw):
        if not 0 <= -y - 0.121 <= 0.52:
            problems.append("reach")
        if abs(x - 0.75) + HALF[0] > 0.276 or abs(y + 0.607) + HALF[1] > 0.1885:
            problems.append("board support")
        for _, u, v in raw[j + 1 :]:
            if abs(x - u) < 0.15 and abs(y - v) < 2 * HALF[1]:
                problems.append("clearance")
    return sorted(set(problems))
