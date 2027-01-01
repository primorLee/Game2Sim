"""Cut list for the two released seed-zero recordings. All times are simulator seconds."""

from bisect import bisect_right

from env.cameras import overview
from env.render import work_view

# Wide lenses stay physically in a bay or look down the open light well.
# Each entry has its initial eye and aim, vertical angle, then optional rail travel.
VIEWS = {
    "lanes": ((4.65, 0.02, 1.977), (1.785, 0.0, 0.486), 54.0, (0.03, 0.06, 0.09)),
    "dock": (
        (0.277, 0.018, 2.140),
        (2.768, 0.024, 0.545),
        59.26,
        (-0.022, 0.024, 0.091),
    ),
    "exchange": ((1.598, -0.54, 4.038), (3.57, 0.51, 0.466), 55.5, (0.05, 0.06, 0.079)),
    "counterweight": (
        (5.525, -0.055, 1.565),
        (6.611, 1.823, 0.711),
        52.0,
        (0.108, 0.072, 0.014),
    ),
    "jam": ((2.46, -2.936, 1.436), (4.042, 0.612, 0.639), 47.3, (0.202, 0.146, 0.09)),
    "ruby": ((3.94, -2.42, 1.24), (3.41, -1.85, 0.997), 41.0, (0.035, 0.044, 0.011)),
    "weigh": ((3.96, -0.81, 0.51), (2.545, -0.437, 0.28), 42.0, (0, 0.17, -0.045)),
    "inside": ((6.891, -2.835, 1.694), (6.05, -0.637, 0.731), 62.0, (-0.105, 0, 0.095)),
    "return": ((6.816, 2.923, 1.394), (5.541, 0.754, 0.72), 56.5, (-0.09, 0, 0.05)),
    "hinge": ((6.621, 1.223, 1.095), (7.023, 1.877, 0.93), 43.0, (0.055, 0.016, -0.04)),
    "portal": (
        (10.87, -0.859, 1.5),
        (7.28, 0.046, 0.802),
        48.0,
        (-0.153, 0.334, -0.04),
    ),
    "plinths": ((11.436, 0.36, 1.919), (8.09, 0.04, 0.692), 50.0, (-0.15, -0.21, 0.03)),
    "sapphire": (
        (9.299, -1.462, 1.178),
        (8.775, -1.974, 1.0),
        39.0,
        (-0.039, 0.045, 0.028),
    ),
    "ballast": (
        (11.46, 0.054, 1.622),
        (9.813, 1.644, 0.632),
        53.0,
        (-0.066, 0.122, -0.073),
    ),
    "push": ((9.66, -0.12, 0.80), (10.391, 1.866, 0.489), 47.0, (0.49, 0, -0.069)),
    "last": ((8.393, -1.087, 1.953), (11.389, 0.063, 0.64), 48.0, (-0.23, 0.16, -0.14)),
    "passage": ((9.02, 0.358, 1.37), (12.13, 0.083, 0.756), 47.0, (0.54, -0.155, 0.11)),
    "exits": (
        (11.122, 0.035, 1.018),
        (12.805, 0.023, 0.638),
        84.0,
        (0.013, 0.009, -0.032),
    ),
    "blocked": (
        (3.45, -2.67, 1.473),
        (4.38, 0.61, 0.648),
        51.0,
        (0.245, 0.178, -0.111),
    ),
}


class Edit:
    def __init__(self, track):
        self.track = track
        self.cuts = [(0.0, "overview", "hh")]
        self.speeds = []
        if track.seed == 0 and not track.events[0].get("off"):
            if track.plan == "cooperate_and_hold" and track.report["completed"]:
                self.build(True)
            if track.plan == "rush_without_holding" and track.report["timed_out"]:
                self.build(False)
        self.starts = [t for t, *_ in self.cuts]

    def build(self, win):
        """Keep the comparison identical through the decision at the outside plate."""
        self.cuts.extend(
            [
                (1.08, "lanes", "hh"),
                (2.56, "dock", "hh"),
                (3.86, "ruby", "hw"),
                (7.41, "dock", "ww"),
                (10.18, "weigh", "hh"),
                (11.49, "work", "hh"),
            ]
        )
        self.speeds.extend([(2.04, 3.83, 1.5), (7.38, 9.16, 2)])
        if win:
            self.cuts.extend(
                [
                    (20.08, "inside", "hh"),
                    (23.57, "return", "hh"),
                    (25.36, "exchange", "hh"),
                    (29.22, "return", "hh"),
                    (33.47, "counterweight", "wh"),
                    (36.12, "hinge", "wh"),
                    (39.71, "portal", "hh"),
                    (46.48, "plinths", "hh"),
                    (50.05, "sapphire", "wh"),
                    (54.65, "plinths", "ww"),
                    (57.25, "overview", "hh"),
                    (61.19, "ballast", "hh"),
                    (64.38, "push", "hh"),
                    (70.57, "last", "hh"),
                    (75.82, "passage", "hh"),
                    (79.17, "exits", "hh"),
                ]
            )
            self.speeds.extend(
                [
                    (15.22, 16.70, 1.5),
                    (19.87, 23.04, 1.5),
                    (25.43, 29.61, 2),
                    (32.56, 35.37, 1.5),
                    (39.79, 44.26, 2),
                    (46.62, 49.82, 1.5),
                    (54.5, 61.76, 2),
                    (70.62, 75.95, 2),
                ]
            )
        else:
            self.cuts.extend([(16.35, "blocked", "hh"), (19.65, "jam", "hh")])
            self.speeds.extend([(18.55, 19.65, 2), (19.65, self.track.end, 24)])

    def scene(self, t):
        i = max(0, bisect_right(self.starts, t) - 1)
        start, name, eyes = self.cuts[i]
        if name == "overview":
            view = overview(self.track.layout)
        elif name == "work":
            view = work_view(self.track.layout)
        else:
            eye, at, angle, *travel = VIEWS[name]
            end = self.starts[i + 1] if i + 1 < len(self.starts) else self.track.end
            u = max(0.0, min(1.0, (t - start) / (end - start)))
            if travel:
                eye = tuple(
                    x + u * u * (3 - 2 * u) * delta for x, delta in zip(eye, travel[0])
                )
            view = eye, at, angle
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
