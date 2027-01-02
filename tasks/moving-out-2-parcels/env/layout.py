"""Lengths are in metres, times in seconds."""

import random


def layout(seed, kind):
    rng = random.Random(seed)
    row = [round((i - 2) * 0.084 + rng.uniform(-0.003, 0.003), 5) for i in range(5)]
    order = rng.sample(range(5), 5)
    if kind == "bench":
        order = [0, 1, 2]
        row = [0, -0.127, 0.127]
    if kind == "plant":
        order = order[:4]
    items = []
    for i, slot in enumerate(order):
        w = [0.038, 0.056, 0.035, 0.05, 0.043][i] if kind == "study" else 0.045
        length = (
            [0.042, 0.074, 0.061, 0.06, 0.053][i]
            if kind == "study"
            else (0.098 if kind == "bench" else 0.059)
        )
        x = 0.44 if kind != "bench" or i == 0 else 0.61
        items.append([round(x + rng.uniform(-0.002, 0.002), 5), row[slot], w, length])
    dest = [[0.61, y + (0.55 if kind == "warehouse" else 0)] for y in row]
    if kind == "plant":
        dest = dest[:4]
    if kind == "bench":
        dest = [[0.61, 0], [0.44, 0]]
    return {
        "seed": seed,
        "items": items,
        "dest": dest,
        "order": order,
        "good": rng.choice([1, 2]),
        "need": rng.choice([16, 32]),
    }


def fits(i, j):
    # The first bay alone takes a full folder. Smaller items have fallback positions.
    return [0.038, 0.056, 0.035, 0.050, 0.043][i] <= [0.06, 0.044, 0.039, 0.054, 0.046][
        j
    ] and [0.042, 0.074, 0.061, 0.06, 0.053][i] <= [0.078, 0.05, 0.066, 0.068, 0.06][j]
