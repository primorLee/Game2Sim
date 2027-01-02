"""Plays a level with the tools of interface.py. It shows that they are enough to act, and how to connect a model.

    python by_tools.py --seed 1

It looks at no picture. What the bomb shows comes from level.look(), which tells only what one of the two cameras really sees at that moment. For each place to cut or to press, it
computes the pixel, and point() turns this pixel into a place, as for a model. It decides like the winning plan, with a book of its own.
"""

import argparse
import sys

from env import layout as lay
from env.manual import STRIP, button_is_held, right_key, wire_to_cut
from env.robot import CONTROL_S
from interface import Session, pixel
from policies.plans import Countdown


def play(level):
    session, game, book, sides, cells = Session(level=level), level.game, {}, {}, level.plan["cells"]

    def do(tool, **words):
        told = session.start(tool, **words)
        if told != "started" and not game.over:
            raise RuntimeError(f"{tool}: {told}")
        while session.task is not None and not game.over:
            session.wait(30)

    def at(name, u, v, n):
        """A place of a module as x, y, z, by way of its pixel."""
        a, b = lay.CELLS[cells[name]]
        x, y, z = session.point("wrist", *pixel(session, lay.place(level.plan, a + u, b + v, n, level.yaw())))
        return {"x": x, "y": y, "z": z}

    while session.task is not None:  # a robot on wheels drives to the table first
        session.wait(30)
    for side in lay.SIDES:
        do("turn_to", side=side)
        do("look_side")
        sides |= level.look()["sides"]
    do("turn_to", side="front")
    do("look")
    found = list(sides.values())
    serial = next(what for kind, what in found if kind == "serial")
    batteries, lit = sum(what for kind, what in found if kind == "batteries"), [what[0] for kind, what in found if kind == "indicator" and what[1]]
    wire = wire_to_cut(level.look()["wires"]["colors"], serial)
    place = at("wires", lay.wire_u(level.plan["slots"][wire - 1]), 0.0, lay.RISE + 0.007)
    do("take_cutters")
    do("cut", **place)
    do("put_cutters")
    do("look")
    seen = level.look()["button"]
    place = at("button", *lay.BUTTON_AT, lay.BUTTON_HIGH)
    if button_is_held(seen["color"], seen["word"], batteries, lit):
        session.start("hold", **place)
        watch = Countdown(CONTROL_S)
        while not game.over:
            now = level.look()
            left = watch.sees(now)
            if now.get("strip") and left(str(STRIP[now["strip"]])) >= level.robot.lets_go_s:  # the button comes up a moment after the decision
                break
            session.wait(CONTROL_S)
        session.start("release")
        session.wait(10)
    else:
        do("press", **place)
    while not game.over:
        do("look")
        while not game.over and "stage" not in level.look().get("memory", {}):
            session.wait(0.1)
        if game.over:
            break
        view = level.look()["memory"]
        key = right_key(view, book)
        book[view["stage"]] = key, view["labels"][key - 1]
        do("press", **at("memory", lay.KEY_U, lay.key_v(key), lay.CAP[2]))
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
    sys.exit(not told["completed"])
