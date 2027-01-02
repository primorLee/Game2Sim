"""Convert measured states to edge-triggered events. Independent of the simulator."""

from math import hypot


class Held:
    def __init__(self, start_s, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self.elapsed = False, 0.0

    def step(self, dt, yes):
        if bool(yes) == self.on:
            self.elapsed = 0.0
            return
        self.elapsed += dt
        if self.elapsed + 1e-9 < (self.start_s if yes else self.end_s):
            return
        self.elapsed, self.on = 0.0, bool(yes)
        return "began" if self.on else "ended"


def resting(pos, up, velocity, cell, height, supported, touched):
    """A 44 mm sample must be within the 96/94 mm compartment and unsupported by the hand."""
    return (
        supported
        and not touched
        and up > 0.985
        and abs(pos[2] - cell[2] - height * 0.5) < 0.0025
        and abs(pos[0] - cell[0]) < 0.019
        and abs(pos[1] - cell[1]) < 0.019
        and hypot(*velocity[:3]) < 0.014
        and hypot(*velocity[3:]) < 0.35
    )


def pressed(depth, finger_contact):
    return depth >= 0.006 and finger_contact


class Placement:
    """Only one well per item. Arrival must persist, departure takes effect immediately."""

    def __init__(self):
        self.cell, self.candidate, self.elapsed = None, None, 0.0

    def step(self, dt, target):
        if target != self.candidate:
            self.candidate, self.elapsed = target, 0.0
        self.elapsed += dt
        old = self.cell
        if old is not None and old != target:
            self.cell = None
            return "removed", old
        if old is None and target is not None and self.elapsed >= 0.10 - 1e-9:
            self.cell = target
            return "placed", target
