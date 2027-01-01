"""Only an upright, stationary, released object supported by the table qualifies."""

from env.rules import NUMBERS, X, TARGET


class Bays:
    def __init__(self):
        self.since = {}

    def sample(self, t, poses, supported, touched):
        candidates = {}
        tol = NUMBERS["tolerance"][1]
        for i, (x, y, z, upright, speed, spin) in enumerate(poses):
            if (
                i not in supported
                or i in touched
                or abs(y - TARGET) > tol
                or abs(z - 0.015) > 0.001
                or not upright
                or speed > 0.008
                or spin > 0.08
            ):
                continue
            for j, center in enumerate(X):
                if abs(x - center) <= tol:
                    candidates.setdefault(j, []).append(i)
        self.since = {
            (j, ids[0]): self.since.get((j, ids[0]), t)
            for j, ids in candidates.items()
            if len(ids) == 1
        }
        return {
            j: i
            for (j, i), start in self.since.items()
            if t - start >= NUMBERS["dwell"][1] - 1e-8
        }
