"""Plays a level with the tools of interface.py. It shows that they are enough to act, and how to connect a model.

    python by_tools.py --seed 1

It looks at no picture. World.read() gives it the text of a paper that a camera can see, and the pixel of a paper is worked out from the true
place. point() turns this pixel into a place on the desk, as for a model. It decides like the winning plan.
"""

import argparse
import math

import numpy as np

from env import layout as lay
from env.papers import wrong_with_paper, wrong_with_passport
from interface import CAMERAS, HIGH, WIDE, Session


def pixel(session, camera, place):
    model, data = session.level.model, session.level.data
    cam = model.camera(CAMERAS[camera]).id
    x, y, z = data.cam_xmat[cam].reshape(3, 3).T @ (np.array(place) - data.cam_xpos[cam])
    slope = math.tan(math.radians(model.cam_fovy[cam]) / 2)
    return round((x / -z / slope * HIGH / WIDE + 1) * WIDE / 2 - 0.5), round((1 - y / -z / slope) * HIGH / 2 - 0.5)


def play(level):
    session, game = Session(level=level), level.game

    def do(tool, **words):
        told = session.start(tool, **words)
        if told != "started":
            raise RuntimeError(f"{tool} {words}: {told}")
        while session.task is not None and not game.over:
            session.wait(30)

    def at(paper, camera="desk", along=0.0):
        """Where a paper lies, by way of a pixel. `along` is a place on it, along y."""
        x, y, z, _ = level.pose_of(paper)
        half = {"passport": lay.PASSPORT, "paper": lay.PAPER}[paper][2]
        return dict(zip("xyz", session.point(camera, *pixel(session, camera, (x, y + along, z + half)))))

    while not game.over:
        if game.closed:
            session.wait(0.5)
            continue
        do("call_next")
        for _ in range(60):
            if not level.at_desk() and not game.over:
                session.wait(0.5)
        if not level.at_desk():
            continue
        passport = level.read("passport")
        wrong = wrong_with_passport(passport, game.today)
        if not wrong:
            do("pick_up", **at("passport"))
            do("put_down", x=lay.ASIDE[0], y=lay.ASIDE[1], z=0.0)
            do("rest")
            place = at("paper")
            do("look_at", x=place["x"], y=place["y"])
            wrong = wrong_with_paper(passport, level.read("paper"), game.today)
            do("rest")
            do("pick_up", **at("passport"))
            do("put_down", **place)
            do("rest")
        do("stamp", color="red" if wrong else "green", y=at("passport", along=lay.VISA[0])["y"])
        do("push_drawer")
        session.wait(0.5)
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
    print(f"seed {seed}: {'completed' if told['completed'] else 'not completed'} after {told['seconds']} s, last event {told['events'][-1]['event']}, citations {told['events'][-1].get('citations')}")
