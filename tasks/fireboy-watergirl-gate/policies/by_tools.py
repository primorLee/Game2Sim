"""Plays a level with the tools of env/interface.py. It shows that they are enough to act, and how to connect a model.

It does not look at pictures. It reads the true layout: who goes first, where the gate and the exits are, and where the gems and
the buttons are. For gems and buttons it computes the pixel, and point() turns this pixel into a place in the room, as for a model.
"""

import math

import numpy as np

from env.interface import HIGH, WIDE, Session


def pixel(session, place):
    model, data = session.level.model, session.level.data
    camera = model.camera("level").id
    x, y, z = data.cam_xmat[camera].reshape(3, 3).T @ (np.array(place) - data.cam_xpos[camera])
    slope = math.tan(math.radians(model.cam_fovy[camera]) / 2)
    return round((x / -z / slope * HIGH / WIDE + 1) * WIDE / 2 - 0.5), round((1 - y / -z / slope) * HIGH / 2 - 0.5)


def play(level):
    session, plan = Session(level=level), level.plan
    first, second, gate = plan["crosser"], plan["holder"], plan["gate_y"]

    def do(robot, tool, **words):
        session.start(robot, tool, **words)
        while session.tasks[robot] is not None and not session.game.over:
            session.wait(30)

    def go(robot, thing, top):
        place = session.point("level", *pixel(session, (*thing[:2], top)))
        do(robot, "go_to_work", x=place[0], y=place[1])

    def take(robot, gem):
        go(robot, plan["gems"][gem], 0.31)
        do(robot, "grasp")
        do(robot, "stow")

    take(first, f"{first}_near")
    take(second, f"{second}_near")
    do(first, "drive", x=-0.8, y=gate, heading=0.0)
    go(second, plan["buttons"]["near"], 0.49)
    do(second, "press")
    session.wait(3)
    do(first, "drive_straight", x=0.8, y=gate, heading=0.0)
    go(first, plan["buttons"]["far"], 0.49)
    do(first, "press")
    do(second, "let_go")
    do(second, "drive", x=-0.8, y=gate, heading=0.0)
    do(second, "drive_straight", x=0.8, y=gate, heading=0.0)
    do(first, "let_go")
    for robot in (first, second):
        take(robot, f"{robot}_far")
        x, y = plan["exits"][robot]
        do(robot, "drive", x=x, y=y, heading=0.0)
        session.wait(2)
    return session
