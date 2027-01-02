"""Seed-zero editing decisions in simulator time. The recorded trajectory is never cut."""

from bisect import bisect_right

# Starting eye, point of interest, vertical FOV, camera travel and (optionally)
# aim travel. A smoothstep on the last two vectors eases the ends of each shot.
VIEWS = {
    "temple": ((12.28, -9.1, 36.8), (12.40, -0.18, 0.38), 31.1, (-0.6, 0.3, -0.5)),
    "locks": ((3.02, 0.02, 5.67), (1.84, 0.02, 0.55), 48, (0.22, 0.0, -0.13)),
    "ruby": (
        (3.275, -1.91, 1.085),
        (3.015, -2.22, 0.935),
        59,
        (0.027, -0.100, 0.05),
        (0, 0, 0.068),
    ),
    "converge": ((0.24, -0.04, 2.89), (2.39, 0.0, 0.51), 74, (0.29, 0.01, -0.53)),
    "spring": ((5.86, -1.17, 1.02), (4.06, -0.31, 0.57), 57, (-0.07, -0.08, 0.24)),
    "relay": ((3.95, -3.77, 2.44), (5.13, 0.47, 0.48), 48, (0.12, 0.33, -0.17)),
    "threshold": (
        (4.68, -1.52, 1.33),
        (6.02, 1.30, 0.71),
        39,
        (0.38, 0.36, 0.15),
        (0.51, 0, 0.03),
    ),
    "inside": (
        (10.62, -2.71, 2.14),
        (7.94, 0.85, 0.52),
        45,
        (-0.15, -0.22, 0.18),
        (0.79, -1.73, 0),
    ),
    "exchange": ((6.22, -2.8, 10.02), (6.53, 0.0, 0.45), 41, (0.65, 0.38, -0.26)),
    "escort": (
        (6.12, -0.89, 1.66),
        (5.19, 0.55, 0.86),
        54,
        (0.01, 0.48, -0.14),
        (0.35, 0.80, -0.12),
    ),
    "return": ((10.15, -2.47, 1.71), (7.86, 0.20, 0.58), 45, (0.25, -0.11, -0.09)),
    "trays": ((8.58, -1.3, 10.0), (8.93, 0.0, 0.3), 58, (0.22, 0.36, 0.29)),
    "first": ((10.13, 3.31, 1.22), (9.61, 3.66, 0.85), 44, (-0.15, 0.11, -0.10)),
    "approach": ((8.16, -3.60, 1.94), (10.37, -1.94, 0.66), 48, (0.58, -0.11, -0.31)),
    "lever": ((10.56, -2.86, 1.27), (10.78, -2.10, 0.98), 41, (0.16, -0.08, -0.24)),
    "portal": (
        (14.06, 0.04, 1.68),
        (10.64, 0.0, 0.68),
        47,
        (0.73, 0.0, 0.14),
        (1.09, 0, 0),
    ),
    "wings": ((12.84, -1.44, 8.54), (13.17, 0.0, 0.23), 57, (0.24, 0.16, 0.76)),
    "sapphire": (
        (15.14, -3.56, 1.21),
        (14.815, -3.245, 0.985),
        53,
        (0.07, 0.12, -0.05),
    ),
    "fire": (
        (14.48, 4.59, 1.86),
        (13.71, 3.13, 0.64),
        58,
        (-0.68, -0.15, 0.13),
        (-0.64, -0.62, 0),
    ),
    "flood": (
        (12.2, -0.26, 1.73),
        (13.09, -2.29, 0.60),
        52,
        (-0.13, 0.71, 0),
        (0, 1.38, 0.08),
    ),
    "procession": (
        (17.02, 0.09, 1.59),
        (13.82, 0, 0.55),
        46,
        (0.96, -0.12, 0.17),
        (1.65, 0, 0),
    ),
    "pair": ((15.18, -0.82, 5.61), (15.83, 0, 0.38), 50, (0.23, -0.12, 0.48)),
    "second": ((16.74, -0.60, 1.42), (16.17, -1.45, 0.88), 43, (0.06, -0.20, -0.16)),
    "fork": ((15.01, -2.13, 9.11), (15.75, 0.42, 0.28), 56, (0.93, 0.05, 0.63)),
    "vault": ((20.97, 0.04, 1.96), (19.11, 2.64, 0.42), 43, (-0.38, 0.08, -0.19)),
    "push": (
        (19.86, 1.19, 0.93),
        (19.43, 2.81, 0.37),
        44,
        (0.88, -0.32, 0.10),
        (0.75, 0, 0.01),
    ),
    "load": ((20.97, 1.72, 1.39), (20.17, 2.82, 0.24), 46, (-0.26, -0.21, -0.25)),
    "drain": (
        (13.44, -3.04, 1.80),
        (15.39, -4.14, 0.70),
        50,
        (-1.26, 0, 0),
        (-1.61, 0.08, 0),
    ),
    "diverge": (
        (14.89, -3.17, 12.72),
        (15.37, -0.44, 0.46),
        46,
        (-1.43, 1.22, -1.70),
        (-1.66, 0.75, 0),
    ),
    "thermal": (
        (11.75, 4.36, 2.27),
        (12.95, 2.52, 0.48),
        62,
        (0.31, 0.28, -0.07),
        (0.28, 1.13, 0),
    ),
    "alcove": (
        (16.97, 2.89, 1.65),
        (15.01, 4.13, 0.69),
        54,
        (0.05, -0.09, -0.21),
        (0.77, 0, 0.03),
    ),
    "last": ((16.83, 4.41, 1.14), (16.40, 4.18, 0.99), 53, (-0.04, -0.14, 0.01)),
    "carry": (
        (15.64, 2.41, 1.61),
        (15.85, 4.15, 0.79),
        53,
        (-2.67, 0.06, 0.20),
        (-2.86, 0, 0),
    ),
    "rejoin": (
        (14.56, -0.31, 8.03),
        (13.4, 1.27, 0.34),
        49,
        (-0.87, -0.17, -0.63),
        (0, -1.26, 0),
    ),
    "tandem": (
        (16.17, -0.29, 1.27),
        (13.25, 0, 0.78),
        40,
        (2.50, 0.51, 0.19),
        (2.30, 0, -0.15),
    ),
    "arch": (
        (20.94, -1.14, 1.96),
        (16.53, 0, 0.60),
        42,
        (-0.06, 0.59, -0.37),
        (1.96, 0, 0.11),
    ),
    "airlock": (
        (24.27, -0.18, 1.78),
        (20.75, 0, 0.67),
        46,
        (-0.02, 0.22, -0.17),
        (1.07, 0, -0.14),
    ),
    "sanctuary": ((22.1, -0.45, 10.75), (22.78, 0, 0.41), 51, (0.15, 0.20, 0.18)),
    "final": ((24.04, 3.25, 1.30), (23.43, 3.70, 0.86), 44, (-0.19, 0.21, -0.19)),
    "seal": (
        (21.62, 0.94, 1.83),
        (23.13, 3.39, 0.61),
        56,
        (0.07, -0.45, -0.06),
        (0, -1.47, 0.05),
    ),
    "exits": ((20.85, 0.03, 1.41), (24.31, 0.05, 0.75), 66, (0.21, -0.03, 0.04)),
    "blocked": ((4.01, -1.18, 2.10), (5.83, 0.94, 0.58), 54, (0.16, 0.18, -0.18)),
    "shut": ((5.01, 3.41, 1.75), (6.04, 1.17, 0.70), 48, (-0.32, 0.16, -0.14)),
}

COMMON = [
    (0.00, "temple"),
    (1.62, "locks"),
    (3.52, "ruby"),
    (8.40, "converge"),
    (12.01, "spring"),
    (14.51, "relay"),
    (18.08, "threshold"),
]

RELAY = [
    (22.11, "inside"),
    (26.97, "exchange"),
    (32.30, "escort"),
    (36.82, "return"),
    (42.75, "trays"),
    (47.83, "first"),
    (54.80, "approach"),
    (60.79, "lever"),
    (66.74, "portal"),
    (75.56, "wings"),
    (83.68, "sapphire"),
    (88.97, "fire"),
    (93.27, "flood"),
    (97.56, "procession"),
    (102.10, "pair"),
    (106.05, "second"),
    (112.80, "fork"),
    (119.90, "vault"),
    (125.24, "push"),
    (129.37, "load"),
    (135.12, "drain"),
    (140.18, "diverge"),
    (147.94, "thermal"),
    (152.61, "alcove"),
    (158.73, "last"),
    (163.80, "carry"),
    (171.16, "rejoin"),
    (178.72, "tandem"),
    (185.49, "arch"),
    (190.64, "airlock"),
    (199.08, "sanctuary"),
    (205.66, "final"),
    (213.02, "seal"),
    (215.84, "exits"),
]
TRANSIT = [
    (8.50, 12.22, 2),
    (22.57, 26.57, 2),
    (31.22, 36.52, 2),
    (40.82, 47.64, 2),
    (54.90, 60.58, 2),
    (68.70, 83.33, 2),
    (89.09, 106.01, 2),
    (112.81, 123.51, 2),
    (135.20, 140.16, 2),
    (140.16, 147.95, 3),
    (147.95, 158.54, 2),
    (163.96, 171.13, 2),
    (171.13, 178.76, 3),
    (178.76, 193.26, 2),
    (199.02, 205.52, 2),
]


def offset(start, travel, u):
    return tuple(x + u * dx for x, dx in zip(start, travel))


class Edit:
    def __init__(self, track):
        self.track = track
        self.cuts = [(0.0, "overview")]
        self.speeds = []
        if track.seed == 0 and not track.events[0].get("off"):
            if track.plan == "cooperate_and_hold" and track.report["completed"]:
                self.cuts = COMMON + RELAY
                self.speeds = TRANSIT
            elif track.plan == "rush_without_holding" and track.report["timed_out"]:
                self.cuts = COMMON + [(RELAY[0][0], "blocked"), (165.0, "shut")]
                self.speeds = [TRANSIT[0], (RELAY[0][0], track.end, 32)]
        self.starts = [t for t, _ in self.cuts]

    def scene(self, t):
        i = max(0, bisect_right(self.starts, t) - 1)
        start, name = self.cuts[i]
        actions = self.track.frames[max(0, bisect_right(self.track.times, t) - 1)][
            "actions"
        ]
        eyes = "".join(
            "w" if a.startswith(("grasp ", "deposit ", "pull ")) else "h"
            for a in actions
        )
        if name == "overview":
            from env.cameras import overview

            view = overview(self.track.layout)
            view = (*view[:2], 31.1)
        else:
            eye, at, angle, travel, *aim = VIEWS[name]
            end = self.starts[i + 1] if i + 1 < len(self.starts) else self.track.end
            u = max(0.0, min(1.0, (t - start) / (end - start)))
            ease = u * u * (3 - 2 * u)
            view = (
                offset(eye, travel, ease),
                offset(at, aim[0], ease) if aim else at,
                angle,
            )
        return i, view, eyes

    def rate(self, t):
        return next((s for a, b, s in self.speeds if a <= t < b), 1.0)

    def times(self, fps, start=0.0, stop=None, realtime=False):
        """Preserve every interval and always finish on the final measured pose."""
        end = min(self.track.end, stop) if stop is not None else self.track.end
        if fps <= 0 or not 0 <= start < end:
            raise ValueError("choose a positive frame rate and a valid interval")
        t = start
        while t < end - 1e-7:
            rate = 1.0 if realtime else self.rate(t)
            yield t, rate
            t += rate / fps
        yield end, 1.0
