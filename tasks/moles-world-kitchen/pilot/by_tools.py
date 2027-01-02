"""Plays whole rounds through the tools for a model only, to show that they are enough to win: python -m pilot.by_tools 200-215

It points where a careful person would, at the pots, the tops of the stoves, and the shelf, each with a random error of up to
2 pixels, and it only points at what the picture shows. Where these things are in the picture comes from the true positions, so
this tests the tools and not the eyes of a model. When a tool refuses a point, it steps aside and points again, and it presses a button again when the stove stays dark. It decides like the winning plan, from the times on the screens.
"""

import json
import math
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from env.layout import BAR, PASS, TOP
from env.tools import HEIGHT, WIDTH, Session
from policies import plans


def pixel(s, rng, p, off=2.0, picture="front"):
    cam = s.world.d.camera(picture)
    v = cam.xmat.reshape(3, 3).T @ (np.asarray(p, float) - cam.xpos)
    scale = 2 * math.tan(math.radians(s.world.m.camera(picture).fovy[0]) / 2) / HEIGHT
    return {"picture": picture, "x": WIDTH / 2 - v[0] / v[2] / scale + rng.uniform(-off, off), "y": HEIGHT / 2 + v[1] / v[2] / scale + rng.uniform(-off, off)}


def seen(s, rng, places, off=2.0):
    """The first of these places that the picture shows, as a point in it, or None."""
    for picture in ("front", "room"):
        for p in places:
            at = pixel(s, rng, p, 0, picture)
            if not (0 < at["x"] < WIDTH and 0 < at["y"] < HEIGHT):
                continue
            q, own = s.hit(*s.ray(**at))
            if q is not None and not own and math.dist(q, p) < .03:
                return pixel(s, rng, p, off, picture)
    return None


def on_pot(s, i):
    x, y, z = s.world.d.xpos[s.world.pot[i]]
    return [(x, y, z + BAR), (x - .03, y, z + BAR), (x + .03, y, z + BAR)] + [(x + .04 * math.cos(a), y + .04 * math.sin(a), z + .08) for a in np.linspace(0, 6.28, 9)]


def on_stove(s, k):
    x = s.world.lay["stoves"][k]
    return [(x + a, b, TOP) for b in (-.05, .06, .12, -.15, .2) for a in (0, .12, -.12, .2, -.2)]


def round_of(seed):
    from env.world import World
    w = World(seed)
    s, rng, told, refused = Session(w, pictures=False), random.Random(seed), [], []

    def use(name, places=None, **more):
        """Points at one of the places, and steps aside if the robot hides all of them."""
        if places is not None:
            at = seen(s, rng, places())
            for aside in (.5, -.5, 1.0, -1.0):
                if at:
                    break
                told.append(("stepped aside", name))
                x = w.x() + aside
                s.call("drive_to", pixel(s, rng, (x, -.1, TOP)))
                at = seen(s, rng, places())
            if not at:
                told.append(("hidden", name))
                return
            more = at
        told.append((name, s.call(name, more)["text"]))
        if places is not None and told[-1][1].startswith("Nothing happened"):  # the arm hides too much, so it steps aside before it points again
            refused.append(name)
            s.call("drive_to", pixel(s, rng, (w.x() + (.5 if len(refused) % 2 else -.5), -.1, TOP)))

    while not w.game.over and len(told) <= 150:
        dark = [k for i, k in enumerate(w.on_stove) if k is not None and w.game.start[i] is None]
        if dark:  # the screen of this stove shows that it does not cook, so the button is pressed again
            use("press", lambda: on_stove(s, dark[0]))
            continue
        todo = plans.jobs(w)
        if not todo:
            use("wait", seconds=1)
            continue
        what, pot, _ = plans.earliest(w, todo)
        k = w.stove_of[pot]
        if pot in w.lay["in_fridge"] and not s.opened and what == "load":
            use("open_fridge")
        use("take", lambda: on_pot(s, pot))
        if not s.full:  # the tool refused the point, and said so. It points again
            continue
        if what == "load":
            use("put", lambda: on_stove(s, k))
        else:
            place = w.lay["counter"][w.free.pop(0)]
            use("put", lambda: [(place + a, PASS + b, TOP) for b in (0, .05, -.05, .1) for a in (0, .02, -.02)])
    g = w.game
    return seed, g.completed, round(g.seconds, 1), g.score, w.bumps, s.calls, [t for t in told if t[1] != "Done."]


if __name__ == "__main__":
    first, _, last = sys.argv[1].partition("-")
    with ProcessPoolExecutor(5) as pool:
        rows = list(pool.map(round_of, range(int(first), int(last or first) + 1)))
    for row in rows:
        print(*row)
    print("the middle round takes", statistics.median(r[2] for r in rows), "s and", statistics.median(r[5] for r in rows), "calls")
    print("won", sum(r[1] for r in rows), "of", len(rows))
    with open("pilot/by_tools.json", "w") as file:
        json.dump(rows, file)
