"""A matched pair has the same deck, total inflow and fill line."""

from random import Random

LIMIT = 64
CAP = 36.0
OPEN = 30.0
GOAL = 8.0
STATIONS = ("near", "far", "pail")


def layout(seed, *, invert=False, profile="standard"):
    if type(seed) is not int or seed < 0:
        raise ValueError("a nonnegative integer seed is required")
    pair = seed // 2
    rng = Random(57009 + pair)
    x = round(rng.uniform(1.458, 1.492), 4)
    side = rng.choice([-1, 1])
    width = side * round(rng.uniform(1.692, 1.776), 4)
    extra = side * round(rng.uniform(1.182, 1.248), 4)
    small = round(0.040 + 0.004 * (pair % 8), 3)
    rates = [round(0.54 - small, 3), small]
    if (seed & 1) ^ rng.randrange(2) ^ bool(invert):
        rates.reverse()
    scene = dict(
        version=1,
        x=x,
        bay=width,
        far=round(width + extra, 4),
        leaks=rates,
        springs=[round(rng.uniform(88.0, 110.0), 3) for _ in range(2)],
        torque=round(rng.uniform(0.54, 0.615), 4),
        water=OPEN,
        capacity=CAP,
        goal=GOAL,
        deadline=LIMIT,
        profile=profile,
    )
    if profile == "heavy":
        scene["springs"] = [round(k * 1.3, 3) for k in scene["springs"]]
        scene["torque"] = round(scene["torque"] * 1.3, 4)
    elif profile == "light":
        scene["springs"] = [round(k * 0.7, 3) for k in scene["springs"]]
        scene["torque"] = round(scene["torque"] * 0.7, 4)
    elif profile not in ("standard", "miss_bin"):
        raise ValueError("unknown commissioning condition")
    return scene


def faults(scene):
    bad = []
    if not 1.45 <= scene["x"] <= 1.50:
        bad.append("approach")
    if not (
        1.66 <= abs(scene["bay"]) <= 1.80
        and scene["bay"] * scene["far"] > 0
        and 1.15 <= abs(scene["far"] - scene["bay"]) <= 1.26
    ):
        bad.append("spacing")
    rates = scene["leaks"]
    if len(rates) != 2 or round(sum(rates), 7) != 0.54 or min(rates) <= 0 or min(rates) >= 0.1:
        bad.append("inflow")
    if not (0 < scene["goal"] < scene["water"] < scene["capacity"] and scene["deadline"] > 0):
        bad.append("waterline")
    if not (
        55 < min(scene["springs"]) <= max(scene["springs"]) < 160 and 0.32 < scene["torque"] < 0.84
    ):
        bad.append("load")
    return bad


class HandTravel:
    """Signed movement during nonoverlapping 4 ms impulse-response windows.

    A solver can kick a rigid link away from the tool in a single tick.
    Include its response for the next tick at 500 Hz. A reversal counts
    against it. Contact duration and impulse still use measured hits only.
    """

    def __init__(self):
        self.remaining = 0
        self.raw = self.travel = 0.0

    def tick(self, ms, impulse, change):
        if impulse > 1e-6:
            self.remaining = 4
            self.raw += change
        if self.remaining:
            self.travel += change
            self.remaining -= ms


class Water:
    """Millirates times integer milliseconds give exact millionths of a unit."""

    def __init__(self, scene, off):
        self.leaks = [round(rate * 1000) for rate in scene["leaks"]]
        self.micro = round(scene["water"] * 10**6)
        self.full = round(scene["capacity"] * 10**6)
        self.goal = round(scene["goal"] * 10**6)
        self.patched = set()
        self.caught = set()
        self.off = set(off)
        if self.off - {"inflow", "both_patches"}:
            raise ValueError("unknown rule")

    @property
    def level(self):
        return self.micro / 10**6

    def tick(self, ms):
        if "inflow" not in self.off:
            self.micro += ms * sum(v for i, v in enumerate(self.leaks) if i not in self.patched)
        return self.micro >= self.full

    def patch(self, index):
        if index not in (0, 1) or index in self.patched:
            raise ValueError("not an open leak")
        self.patched.add(index)

    def bail(self, ids):
        keys = set(ids)
        if (
            len(keys) != len(ids)
            or not keys
            or min(keys) < 0
            or max(keys) >= 36
            or keys & self.caught
        ):
            raise ValueError("missing, invalid or reused payload")
        before = self.micro
        self.caught.update(keys)
        self.micro = max(0, self.micro - len(ids) * 10**6)
        return (before - self.micro) / 10**6

    def rescued(self):
        return self.micro <= self.goal and (len(self.patched) == 2 or "both_patches" in self.off)


def judge(sealed, balls, safe):
    """Up to 80 for two repairs and the load, with 100 for a rescued ship."""
    if safe:
        return 100
    return int(20 * sealed + 40 * balls // 36)
