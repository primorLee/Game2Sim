"""Plays whole days through the tools for a model only, to show that they are enough to win: python -m pilot.by_tools 100-115

It points where a careful person would: at the plants, the red button, and any visible place on the floor of the bin, each with a random error
of up to 2 pixels. It points again after the tool said that it found no plant. Where these things are in the picture comes from the layout, so this tests the tools and not the eyes.
"""
import json
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from env.tools import HEIGHT, WIDTH, Session


def pixel(s, rng, x, y, z, off=2.0):
    cam = s.world.d.camera("farm")
    v = cam.xmat.reshape(3, 3).T @ (np.array([x, y, z]) - cam.xpos)
    scale = 2 * math.tan(math.radians(s.world.m.camera("farm").fovy[0]) / 2) / HEIGHT
    return {"picture": "farm", "x": WIDTH / 2 - v[0] / v[2] / scale + rng.uniform(-off, off), "y": HEIGHT / 2 + v[1] / v[2] / scale + rng.uniform(-off, off)}


def floor(s, rng, bx, by, used):
    """A random place on the floor of the bin that the picture `farm` shows, away from the places used before. The front wall hides a part of the floor."""
    from env.layout import BIN
    while True:
        at = bx + rng.uniform(-.25, .25), by + rng.uniform(-.35, .35), BIN[3]
        seen, _ = s.hit(*s.ray(**pixel(s, rng, *at, off=0)))
        if seen is not None and abs(seen[2] - BIN[3]) < .01 and all(math.dist(at[:2], other[:2]) > .13 for other in used):
            used.append(at)
            return at


def day(seed):
    from env.world import PRESS_TOP, SET, SOIL, STEM, World
    w = World(seed)
    s, rng, lay = Session(w, pictures=False), random.Random(seed), w.lay
    told = []

    def use(name, *at, **more):
        told.append((name, s.call(name, pixel(s, rng, *at) if at else more)["text"]))
        return told[-1][1]

    use("take_can")
    for plot in lay["dry"]:
        if s.answer()["data"]["water"] == 0:
            use("press_pump", *lay["pump"], PRESS_TOP)
        x, y = lay["plots"][plot]
        use("water", x, y, SOIL)
    use("put_can_back")
    used = []
    for crop in lay["ripe"]:
        for _ in range(3):
            if "finds nothing" not in use("pick", *lay["crops"][crop][:2], SET + STEM):
                break
        use("drop", *floor(s, rng, *lay["bin"], used))
    for _ in range(3):
        if not w.game.over:
            use("wait", seconds=3)  # a parsnip can still roll in the bin, and the gold shows it
    return seed, w.game.completed, round(w.game.seconds, 1), round(w.game.done()), w.bumps, [t for t in told if t[1] != "Done."]


if __name__ == "__main__":
    first, _, last = sys.argv[1].partition("-")
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(day, range(int(first), int(last or first) + 1)))
    for row in rows:
        print(*row)
    print("won", sum(r[1] for r in rows), "of", len(rows))
    with open("pilot/by_tools.json", "w") as f:
        json.dump(rows, f)
