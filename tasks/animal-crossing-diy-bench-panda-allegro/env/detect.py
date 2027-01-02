"""Pure-Python motion-to-event detectors for Animal Crossing DIY bench task."""


class Held:
    """Fires "began" after condition stays true for start_s, "ended" after false for end_s."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


def inside_xy(point, center_xy, half_xy):
    return (
        abs(point[0] - center_xy[0]) <= half_xy[0]
        and abs(point[1] - center_xy[1]) <= half_xy[1]
    )
