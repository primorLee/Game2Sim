"""Continuous dwell and release edges, evaluated once per physics substep.

Adapted from the Game2Sim event detector (Apache-2.0).
"""


class Held:
    """Count a condition after start_s uninterrupted seconds. One false sample resets progress."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        """Returns "began" or "ended" once, when it happens, and otherwise None."""
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"

    @property
    def fraction(self):
        return 1.0 if self.on else self._since / self.start_s if self.start_s else 0.0
