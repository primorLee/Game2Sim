"""Workcell coordinates in metres, fixed simulation time step in seconds."""

import random

PORT = (0.48, 0.14)
BUTTONS = {"smelter": (0.35, 0.28), "constructor": (0.54, 0.28)}
DT = 1 / 240


def layout(seed):
    rng = random.Random(seed)
    return [
        (
            round(x + rng.uniform(-0.021, 0.021), 5),
            round(y + rng.uniform(-0.009, 0.009), 5),
        )
        for y in (-0.225, -0.087)
        for x in (0.315, 0.435, 0.555)
    ]
