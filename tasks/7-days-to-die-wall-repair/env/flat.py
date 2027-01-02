"""The level as points on a flat floor, and the plans played by the rules alone. Needs no simulator.

It follows the jobs of env/world.py step by step: the same ways, the same turns, and the measured times of the arm.
tests/test_flat.py compares it with whole evenings in the simulator on seeds 100 to 115 and 200 to 215.
"""

import math

from env.layout import AHEAD, LANE, block_stand, layout, store_stand
from env.rules import NUMBERS, Game

SPEED, ACCEL, TURN, TURN_ACCEL = 0.6, 0.6, 1.2, 2.0  # m/s, m/s2, rad/s, rad/s2, as in env/robot.py
# s, all measured in one evening of the simulator
LOAD = (12.5, 14.17, 14.05, 13.91, 13.73, 13.72)  # a panel from the store into each place on the robot
PICK = (10.17, 10.17, 9.88, 9.88, 9.64, 9.51)  # a panel out of each place, and the arm drawn in
LAY = 5.76  # the panel onto the ledge, and the arm drawn in
TAKE, STOW = 9.74, 8.09  # the hammer out of its holder and drawn back for the blow, and back into its holder
BARE = 0.52  # so much sooner is the hammer ready over a bare ledge
BLOW, HIT = 1.80, 0.42  # one blow with the wait after it, and the time into it at which the head meets the panel
SEATS = 0.46  # from the blow until a panel counts as driven home
AT_STORE = (2.77, 3.2, 3.0, 3.0, 2.93, 2.93)  # the arm drawn in at the store, after a panel went into each place. Only the last is measured
SETTLE = 0.5  # the wait at the start
SOUTH, EAST = -math.pi / 2, 0.0


def ramp(far, speed, accel):
    """Seconds for a way with a limited speed and a limited change of speed."""
    if far < 1e-6:
        return 0.0
    top = min(speed, math.sqrt(far * accel))
    return 2 * top / accel + (far - top * top / accel) / top


def play(seed, panels, off=(), moon_seconds=None):
    """`panels` says how many panels a plan loads before block number k. Returns the game."""
    lay = layout(seed)
    game = Game(lay["missing"], off, moon_seconds)
    state = {"at": lay["start"], "yaw": 0.0, "docked": None, "taken": 0}
    places = {}  # panel: its place on the robot

    def spend(seconds):
        game.tick(seconds)

    def slide(to):
        spend(ramp(math.dist(state["at"], to), SPEED, ACCEL))
        state["at"] = to

    def turn(heading):
        off_by = abs((heading - state["yaw"] + math.pi) % (2 * math.pi) - math.pi)
        spend(ramp(off_by, TURN, TURN_ACCEL))
        state["yaw"] = heading

    def undock():
        if state["docked"]:
            slide(state["docked"])
            state["docked"] = None

    def drive(to, heading):
        if math.dist(state["at"], to) >= 0.01:
            turn(math.atan2(to[1] - state["at"][1], to[0] - state["at"][0]))
            slide(to)
        turn(heading)
        spend(0.3)

    spend(SETTLE)
    for k in range(len(lay["damaged"])):
        count = min(panels(k), 6 - state["taken"])
        if count > 0:
            stand, before = store_stand(lay)
            undock()
            drive(before, SOUTH)
            slide(stand)
            state["docked"] = before
            for _ in range(count):
                place = next(p for p in range(6) if p not in places.values())
                spend(LOAD[place])
                places[state["taken"]] = place
                game.happen("loaded", panel=state["taken"])
                state["taken"] += 1
            spend(AT_STORE[place])
            undock()
        stand, before = block_stand(lay, k)
        undock()
        drive(before, EAST)
        panel = max(places, key=places.get, default=None)  # the outer ones first
        if panel is not None:
            spend(PICK[places.pop(panel)])
            game.happen("left_the_robot", panel=panel)
        slide((stand[0] + AHEAD, stand[1]))
        state["docked"] = before
        if panel is not None:
            spend(LAY)
            game.happen("laid", panel=panel, block=k)
        slide(stand)
        spend(TAKE - (BARE if panel is None else 0))
        for _ in range(math.ceil(game.missing[k] / NUMBERS["repair_points"][1])):
            spend(HIT)
            game.happen("blow", block=k)
            rest = BLOW - HIT
            if panel is not None and k not in game.home:
                spend(SEATS)
                rest -= SEATS
                game.happen("driven_home", panel=panel, block=k)
            if game.over:
                return game
            spend(rest)
        spend(STOW)
    return game


def win(k):
    """All the wood at once."""
    return 6 if k == 0 else 0


def lose(k):
    """Wood for one block, before every block."""
    return 1


def shortcut(k):
    """No wood at all."""
    return 0
