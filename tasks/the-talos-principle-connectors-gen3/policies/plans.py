"""The plans. They share the same skills, drive, pick, place, press, and differ in one decision: where a connector goes.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows. These scripted plans also read the layout, as a player sees the
ruin, and where the connectors stand. A policy of a model should not, see README.md.

    win       sets each connector down at the spot nearest the straight line that sees the emitter and its receiver
              (layout.good_spots), presses its link button, and takes the sigil once the gate is open.
              It carries the connectors the long way round the dividing wall
    lose      the same, but it sets each connector on the straight line from the emitter to its receiver, before the
              ruined block that stands in between (layout.straight_spots). The block stops the beam
    shortcut  like win, but it carries each connector straight through the doorway with the purple barrier, which is
              shorter. The barrier makes the hand let go, so it arrives with nothing and waits for the end of the round
    nothing   stands still until the round ends
"""

import math

from env import layout as L
from env.skills import CARRY_V

GATE_WAIT_S = 5.0


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def relay(task, k, kind, through_door=False):
    """Fetches connector k, sets it down at spot k of `kind`, and presses its link button."""
    sk, lay = task.skills, task.layout
    st = L.stands(lay)
    others = [n for n in task.names if n != f"c{k}"]
    sk.go(st[f"pick:{k}"], through_door=through_door, avoid=others)
    closed = sk.pick(f"c{k}")
    if not closed:
        sk.open()
        sk.tuck()
        closed = sk.pick(f"c{k}")
    sk.go(st[f"{kind}:{k}"], carrying=True, through_door=through_door, avoid=others)
    x, y = lay["spots"][kind][k]
    sk.place(x, y)
    sk.press_link(f"c{k}")


def take_sigil(task, through_door=False):
    sk = task.skills
    sk.go(L.stands(task.layout)["sigil"], through_door=through_door, avoid=task.names)
    sk.wait_until(lambda: task.hud()["gate"] == "open", GATE_WAIT_S)
    if task.hud()["gate"] != "open":
        sk.wait_until(lambda: task.game.over, 1e9)    # nothing else to try: it waits for the round to end
    sk.pick("sigil", lift=0.08)
    sk.wait(1.0, "holding the sigil")


def solve(task, kind, through_door=False):
    for k in range(len(task.layout["connectors"])):
        relay(task, k, kind, through_door)
    take_sigil(task, through_door)


def win(task):
    """Each connector where it sees the emitter and its receiver, around the ruined block."""
    solve(task, "good")


def lose(task):
    """Each connector on the straight line from the emitter to its receiver. The only difference to win."""
    solve(task, "straight")


def shortcut(task):
    """Like win, but it carries each connector through the purple barrier, which makes the robot drop it."""
    sk, lay = task.skills, task.layout
    st = L.stands(lay)
    x = lay["door_x"]
    for k in range(len(lay["connectors"])):
        others = [n for n in task.names if n != f"c{k}"]
        for attempt in range(2):                            # a dropped connector goes back to its start: it tries once more
            sk.go(st[f"pick:{k}"], avoid=others)
            sk.pick(f"c{k}")
            sk.go((x, -1.2, math.pi / 2), carrying=True, avoid=others)
            sk.drive([(x, 0.6, math.pi / 2)], v=CARRY_V)    # straight through the doorway and its barrier
            if f"c{k}" in task.game.holding:
                break
            sk.wait(1.5)                                    # until the barrier has sent it back
        if f"c{k}" not in task.game.holding:
            sk.wait_until(lambda: task.game.over, 1e9)      # it has nothing left in its hand twice, and this plan gives up
            return
        way = L.route(lay, tuple(sk.sim.base_goal), st[f"good:{k}"], carrying=True, through_door=True,
                      avoid=[tuple(sk.sim.item_pos(n)[:2]) for n in others])
        if way is None:
            sk.wait_until(lambda: task.game.over, 1e9)
            return
        sk.drive(way, v=CARRY_V)
        sx, sy = lay["spots"]["good"][k]
        sk.place(sx, sy)
        sk.press_link(f"c{k}")
        if k + 1 < len(lay["connectors"]):                  # back through the doorway for the next one
            sk.go((x, 1.2, -math.pi / 2), through_door=True, avoid=task.names)
            sk.drive([(x, -1.2, -math.pi / 2)])
    take_sigil(task, through_door=True)
