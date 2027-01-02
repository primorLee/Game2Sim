"""Plays a level with the tools of interface.py. It shows that they are enough to act, and how to connect a model.

    python by_tools.py --seed 1

It looks at no picture. It takes the kinds of the pieces and the places of the cars from the true state, and decides like the winning plan. For each
piece it computes the pixel in the picture from above, and point() turns this pixel into a place, as for a model.
"""

import argparse
import math

import numpy as np

from env import layout as lay
from interface import HIGH, WIDE, Session


def pixel(session, place, camera="above"):
    """Where a camera sees a place, in pixels from the upper left corner."""
    model, data = session.level.model, session.level.data
    camera = model.camera(camera).id
    x, y, z = data.cam_xmat[camera].reshape(3, 3).T @ (np.array(place) - data.cam_xpos[camera])
    slope = math.tan(math.radians(model.cam_fovy[camera]) / 2)
    return round((x / -z / slope * HIGH / WIDE + 1) * WIDE / 2 - 0.5), round((1 - y / -z / slope) * HIGH / 2 - 0.5)


def play(level):
    session, game, used = Session(level=level), level.game, set()

    def do(tool, **words):
        said = session.start(tool, **words)
        if said != "started":
            raise RuntimeError(said)
        while session.task is not None and not game.over:
            session.wait(30)

    for (column, row), (kind, turn) in sorted(lay.solve(level.plan, in_order=True).items(), key=lambda item: (-item[0][1], item[0][0])):
        number = next(k for k, thing in enumerate(level.plan["tray"]) if thing[0] == kind and k not in used)
        used.add(number)
        do("rest")  # so that the arm hides nothing
        x, y, _, angle = level.pose_of(f"piece {number}")
        place = session.point("above", *pixel(session, (x, y, lay.TOP)))
        quarter_turns = round((lay.heading_of(turn) - angle) / (math.pi / 2)) % (2 if kind == "straight" else 4)
        do("lay", x=place[0], y=place[1], column=column, row=row - level.plan["rows"][0], quarter_turns=quarter_turns)
    do("pull_lever")
    while not game.over:
        session.wait(1)
    return session


def by_tools(level):
    """The same as a policy for run(). It plays to the end by itself."""
    play(level)
    while True:
        yield


if __name__ == "__main__":
    from env.trial import run

    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("--seed", type=int, default=1)
    seed = asked.parse_args().seed
    told = run(by_tools, seed)
    print(f"seed {seed}: {'completed' if told['completed'] else 'not completed'} after {told['seconds']} s, last event {told['events'][-1]['event']}")
