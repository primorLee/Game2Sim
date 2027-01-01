"""Small, physics-free detectors used by the surgical bench.

They receive numbers measured from the simulation and report changes only. Rules live in rules.py.
"""
import math


class Latch:
    """Turns 'past a threshold' into one event until it drops below a release point."""

    def __init__(self, on, off=None, name="latched"):
        self.on, self.off, self.name = float(on), float(on if off is None else off), name
        self.active = False

    def update(self, value):
        if not self.active and value >= self.on:
            self.active = True
            return self.name
        if self.active and value <= self.off:
            self.active = False
        return None


class Dwell:
    """True after a predicate has held continuously for need_s seconds."""

    def __init__(self, need_s, hz=100):
        self.need_s, self.hz = float(need_s), int(hz)
        self.count = 0

    def update(self, good, step_s=None):
        if not good:
            self.count = 0
            return False
        self.count += 1
        elapsed = self.count / self.hz if step_s is None else self.count * step_s
        return elapsed >= self.need_s - 1e-12

    def reset(self):
        self.count = 0


class Impact:
    """One contact impulse speed per fresh touch; a resting contact does not repeat it."""

    def __init__(self, least=0.0, forget_s=0.12, hz=100):
        self.least, self.forget_s, self.hz = float(least), float(forget_s), int(hz)
        self.quiet = 0
        self.touching = False

    def update(self, touching, speed=0.0):
        """Return a speed on a new enough touch, otherwise None."""
        if not touching:
            self.quiet += 1
            if self.quiet >= round(self.forget_s * self.hz):
                self.touching = False
            return None
        self.quiet = 0
        if self.touching:
            return None
        self.touching = True
        return speed if speed >= self.least else None


def inside_disk(xy, centre, radius):
    return math.dist(xy, centre) <= radius


def upright(z_axis, minimum=0.90):
    """How closely an organ's local up axis agrees with world up."""
    return z_axis[2] >= minimum


def resting(linear_speed, angular_speed, linear_limit=0.035, angular_limit=0.35):
    return math.hypot(*linear_speed) < linear_limit and math.hypot(*angular_speed) < angular_limit


def clear_of_hand(robot_contacts, minimum=1):
    """No finger/ palm contact above the solver's tiny persistent penetration noise."""
    return len(robot_contacts) < minimum
