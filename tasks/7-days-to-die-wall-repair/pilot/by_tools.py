"""Plays whole evenings through the tools for a model only, to show that they are enough to win: python -m pilot.by_tools 100-115

It points where a careful person would: at the cleat of each panel on the chest, and at the ledge under each hole, each with a random
error of up to 2 pixels. Where these things are in the picture comes from the layout, and the points that a block lacks from
the layout too, so this tests the tools and not the eyes.
"""
import json
import math
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from env.tools import HEIGHT, WIDTH, Session


def pixel(s, rng, x, y, z, off=2.0):
    cam = s.world.d.camera("yard")
    v = cam.xmat.reshape(3, 3).T @ (np.array([x, y, z]) - cam.xpos)
    scale = 2 * math.tan(math.radians(s.world.m.camera("yard").fovy[0]) / 2) / HEIGHT
    return {"picture": "yard", "x": WIDTH / 2 - v[0] / v[2] / scale + rng.uniform(-off, off), "y": HEIGHT / 2 + v[1] / v[2] / scale + rng.uniform(-off, off)}


def evening(seed):
    from env.layout import LEDGE, LEDGE_DEEP, PANEL, ROWS, SHELF, WALL_Y, shelf_place
    from env.world import World
    w = World(seed, moon_seconds=float(sys.argv[2]) if len(sys.argv) > 2 else None)
    s, rng, lay = Session(w, pictures=False), random.Random(seed), w.lay
    told = []

    def use(name, *at, **more):
        told.append((name, s.call(name, pixel(s, rng, *at) if at else more)["text"]))
        return told[-1][1]

    for row in range(len(ROWS)):
        use("load_wood", *shelf_place(lay, row), SHELF + 2 * PANEL[2])
    for k, module in enumerate(lay["damaged"]):
        use("set_panel", lay["modules"][module], WALL_Y - LEDGE_DEEP + .01, LEDGE)
        use("take_hammer")
        goal = sum(lay["missing"][:k + 1])
        for _ in range(5):  # strikes until the points on the screen have grown by what this block lacked
            use("strike_again")
            if s.answer()["data"]["points_repaired"] >= goal:
                break
        use("put_hammer_back")
    return seed, w.game.completed, round(w.game.seconds, 1), round(w.game.done()), w.bumps, [t for t in told if t[1] not in ("Done.", "The wall is whole. You win.")]


if __name__ == "__main__":
    first, _, last = sys.argv[1].partition("-")
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(evening, range(int(first), int(last or first) + 1)))
    for row in rows:
        print(*row)
    print("won", sum(r[1] for r in rows), "of", len(rows))
    with open("pilot/by_tools.json", "w") as f:
        json.dump(rows, f)
