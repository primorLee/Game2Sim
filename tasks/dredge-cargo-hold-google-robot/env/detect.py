"""Pure-stdlib signal debouncing and XY containment detectors for DREDGE cargo hold."""

from typing import Optional, Tuple


class Held:
    """Debounces a boolean condition so brief glitches do not trigger state transitions."""

    def __init__(self, start_s: float = 0.08, end_s: float = 0.08):
        self.start_s = start_s
        self.end_s = end_s
        self.active = False
        self._on_s = 0.0
        self._off_s = 0.0

    def step(self, dt: float, value: bool) -> Optional[str]:
        if value:
            self._off_s = 0.0
            if not self.active:
                self._on_s += dt
                if self._on_s + 1e-9 >= self.start_s:
                    self.active = True
                    return "began"
        else:
            self._on_s = 0.0
            if self.active:
                self._off_s += dt
                if self._off_s + 1e-9 >= self.end_s:
                    self.active = False
                    return "ended"
        return None


def inside_xy(xy: Tuple[float, float], center: Tuple[float, float], half: Tuple[float, float]) -> bool:
    return abs(xy[0] - center[0]) <= half[0] and abs(xy[1] - center[1]) <= half[1]
