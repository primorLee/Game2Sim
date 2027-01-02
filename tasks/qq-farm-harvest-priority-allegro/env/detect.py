"""Contact-based harvest and delivery tests. Called at 100 Hz."""

from env.layout import OFFSET, X, Z


def inside(x, y, z, center):
    # Tray interior half-widths 140 and 72 mm. Reserve 40 mm for a rotated crop.
    return (
        abs(x - X) < 0.10
        and abs(y - center - OFFSET) < 0.032
        and Z + 0.016 < z < Z + 0.048
    )


class Detector:
    def __init__(self):
        self.lift = 0
        self.rest = 0

    def sample(self, bilateral, high, in_tray, supported, released, slow):
        self.lift = self.lift + 1 if bilateral and high else 0
        self.rest = self.rest + 1 if in_tray and supported and released and slow else 0
        return self.lift >= 6, self.rest >= 15
