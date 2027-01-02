"""The plans. They share the same skills, drive, look, pull, and differ in one decision.

A plan is a function of the running task (env/trial.py, class Task). `task.skills` moves the robot, and `task.hud()`
is what the bomb shows: the time left, the strikes, which modules are disarmed, the colours of the wires of each
module from the top, which wires are cut, and the serial number once the robot has read it at the plate. The
rules of the Wires module are in env/rules.py (wire_to_cut), as a player has them in the manual.

    win       drives round the bench to the serial plate at the rear, reads it, and applies the Wires rules with the
              serial clause: it disarms modules 4 and 5 from the rear side, then modules 1, 2, 3 from the front
    lose      the same route and the same skills, but it does not stop to read the serial plate, and applies the
              rules without the serial clause (as if the last digit were even)
    shortcut  pulls the wires of each module from the top, one after the other, until its light shows it is
              disarmed: brute force without the rules. Each wrong wire is a strike
    nothing   stands still until the countdown ends
"""

from env import layout as L
from env.rules import serial_odd, wire_to_cut

ORDER = [3, 4, 0, 1, 2]          # modules 4 and 5 at the rear side first (where the plate is), then 1, 2, 3 at the front


def nothing(task):
    """Stands still until the round ends. Reviewers play it, and it shows how to connect a policy."""
    return


def _cut(task, k, w):
    """Pulls wire w (from 0, among the wires that are present, from the top) of module k (from 0)."""
    sk = task.skills
    sk.go(L.stand_at(k))
    p = task.layout["modules"][k]["positions"][w]
    sk.pull(k, p)


def defuse(task, read_serial):
    sk = task.skills
    odd = False
    if read_serial:
        sk.go(L.SERIAL_STAND)
        sk.look()
        serial = task.hud()["serial"]
        odd = serial is not None and serial_odd(serial)
    for k in ORDER:
        colors = task.hud()["wires"][k]
        _cut(task, k, wire_to_cut(colors, odd))


def win(task):
    """Reads the serial number and applies the serial clause."""
    defuse(task, read_serial=True)


def lose(task):
    """Skips the serial plate and applies the rules without the serial clause. The only difference to win."""
    defuse(task, read_serial=False)


def shortcut(task):
    """Pulls the wires of each module from the top until the module is disarmed, without the rules."""
    for k in ORDER:
        for w in range(len(task.hud()["wires"][k])):
            if k + 1 in task.hud()["modules_disarmed"]:
                break
            _cut(task, k, w)
