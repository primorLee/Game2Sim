"""The plans. They share the same skills, drive, pick, turn, place, press, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and
`task.hud()` is what the screen of the game shows: the board, the queue, the hold, the score. These scripted
plans also read where the pieces lie and the column and turn that the layout keeps for each. A policy of a
model should not, see README.md.

    win       puts the I piece into hold when it is dealt, and plays it last: four lines at once
    lose      plays the I piece as soon as it is dealt: the same four lines, but not at once
    shortcut  leaves the I piece on the rack and plays the later pieces first, so that it needs no hold
    nothing   stands still until the clock of the round ends
"""

from env import layout as L
from env.rules import drop


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def start(task):
    task.skills.go(L.stand_at("machine", *L.START_BUTTON))
    task.skills.press(*L.START_BUTTON)


def fetch(task, name, station):
    """Drives to a piece on the rack or on the hold plate and picks it. Tries a second time if the hand closed on nothing."""
    sk = task.skills
    x, y, _ = task.sim.piece_pos(name)
    sk.go(L.stand_at(station, x, y))
    for _ in range(2):
        if sk.pick(name):
            break
        sk.open()
        sk.tuck()
    sk.tuck()


def play(task, name, station="rack"):
    """Takes a piece and lays it where the layout wants it, in the column and turn that are the same for every plan."""
    turns, col = task.layout["places"][name]
    fetch(task, name, station)
    x, y = L.middle(drop(task.game.board, name, turns, col))
    task.skills.go(L.stand_at("machine", x, y))
    task.skills.place(x, y, turns)


def hold(task, name):
    fetch(task, name, "rack")
    task.skills.go(L.stand_at("machine", *L.HOLD[:2]))
    task.skills.place(L.HOLD[0], L.HOLD[1])


def puzzle(task, hold_the_i_piece):
    start(task)
    for name in task.layout["queue"]:
        if name == "I" and hold_the_i_piece:
            hold(task, name)
        else:
            play(task, name)
    if hold_the_i_piece:
        play(task, "I", "machine")


def win(task):
    """Holds the I piece and plays it last."""
    puzzle(task, hold_the_i_piece=True)


def lose(task):
    """Plays the I piece when it is dealt. The only difference to win."""
    puzzle(task, hold_the_i_piece=False)


def shortcut(task):
    """Plays the later pieces first and then the I piece from the rack, without the hold. The machine does not allow it."""
    start(task)
    for name in [n for n in task.layout["queue"] if n != "I"] + ["I"]:
        play(task, name)
