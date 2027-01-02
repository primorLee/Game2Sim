"""Contact and dwell detectors shared by all plans."""


class Held:
    """Debounce both edges using elapsed simulation time in seconds."""

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on = False
        self._since = None

    def step(self, now, true):
        """The first sample starts the clock. A reversal cancels the pending edge."""
        if bool(true) == self.on:
            self._since = None
            return None
        if self._since is None:
            self._since = now
        if now - self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), None
        return "began" if self.on else "ended"


def resting(supported, touching_hand, speed, spin):
    return supported and not touching_hand and speed < 0.03 and spin < 0.2


class PushButton:
    """Require full load for one continuous dwell. Latch events until release."""

    def __init__(self):
        self.touch = Held(0.030)
        self.armed = True
        self.eligible = None

    def sample(self, seconds, depth, finger, ready):
        if depth < 0.002:
            self.armed = True
            self.eligible = None
        if not self.armed:
            return None
        hit = depth >= 0.008 and finger
        if hit:
            self.eligible = ready if self.eligible is None else self.eligible and ready
        else:
            self.eligible = None
        if self.touch.step(seconds, hit) == "began":
            self.armed = False
            return "pressed" if self.eligible else "early_press"
        return None


def aboard(q):
    return bool(-0.65 < q[0] < 0.4 and 2.95 < q[1] < 4.75)
