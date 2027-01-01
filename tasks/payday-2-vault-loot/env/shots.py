"""Camera positions and a continuous edit of a recorded trial. No time jumps."""

from bisect import bisect_right


class Edit:
    def __init__(self, track):
        if (
            track.seed != 0
            or track.plan not in {"wait_in_cover_and_haul", "rush_in_sight"}
            or track.events[0].get("off")
        ):
            raise ValueError("the directed cameras are for the two seed-zero films under normal rules")
        self.track = track
        self.cuts = []
        self.speeds = []
        self.starts = []
        self.real = []
        self.compose()
        self.starts = [entry[0] for entry in self.cuts]
        if not self.starts or self.starts[0] != 0 or self.starts != sorted(set(self.starts)):
            raise ValueError("shots must be in order and begin at zero")
        if track.end > 20:
            # Merge the real-time windows for arrivals, stops and every interaction.
            left = 0
            for a, b in sorted(self.real):
                if a - left >= 1.5:
                    self.speeds.append((left, a, 4.0))
                left = max(left, b)

    def cut(self, t, name, i=0):
        if t < self.track.end:
            self.cuts.append((t, name, i))

    def compose(self):
        tr = self.track
        self.cut(0, "survey")
        self.cut(3.0, "teller")
        self.cut(5.15, "approach")
        self.cut(6.95, "opening")
        latch = next((e["t"] for e in tr.events if e["event"] == "vault_opened"), None)
        if latch is None:
            return
        self.cut(9.76, "beam")
        self.cut(12.29, "follow")
        self.cut(17.45, "release")
        self.cut(latch - 2.90, "handle")
        self.cut(latch + 0.60, "portal")
        self.cut(latch + 6.44, "threshold")
        self.real.append((0, latch + 4.0))
        # Keep brief glimpses at real speed, including the camera's scans on the later trips.
        self.real.extend((f["t"] - 0.95, f["t"] + 0.75) for f in tr.frames if any(f["vision"]))
        for e in tr.events:
            if e.get("action") == "wait_in_cover":
                end = next(f["t"] for f in tr.events if f["t"] > e["t"] and f["event"] == "skill")
                self.real.append((e["t"] - 2.20, end + 0.65))
        lifts = [e["t"] for e in tr.events if e["event"] == "lifted"]
        drops = [e["t"] for e in tr.events if e["event"] == "bag_secured"]
        for i, lift in enumerate(lifts):
            self.real.append((lift - 2.65, lift + 1.73))
            self.cut(lift - 6.13, "vault", i)
            self.cut(lift - 2.44, "pick" if i in (0, 3) else "strap", i)
            self.cut(lift + 1.68, "turn", i)
            # Cross the threshold from inside the vault. Use the actual
            # recorded crossing in case a stop in cover took longer.
            if i >= len(drops):
                break
            dock = drops[i]
            out = next(f["t"] for f in tr.frames if f["t"] > lift and f["q"][0] < 11.68)
            self.cut(out - 0.61, "return", i)
            if i != 3:
                self.cut(out + 5.01, ("cross", "lane", "cross", None, "lane")[i], i)
            self.cut(dock - (9.1 if i == 3 else 7.56), "dock", i)
            self.cut(dock - 2.38, "deck" if i in (1, 3) else "unload", i)
            self.real.append((dock - 2.19, dock + 1.37))
            if i == len(drops) - 1:
                self.cut(dock + 1.48, "exit", i)
                self.real.append((dock, self.track.end))
                break
            self.cut(dock + 1.48, "depart", i)
            self.cut(dock + 6.45, "follow" if i % 2 else "lane", i)
            # Hold for the camera pan and the guard's scan during the
            # second and third approaches, even if a cover stop is unnecessary.
            if i == 0:
                self.cut(dock + 8.60, "cctv")
                self.cut(dock + 11.12, "lane")
                self.real.append((dock + 8.60, dock + 11.12))
            elif i == 1:
                self.cut(dock + 9.46, "patrol")
                self.cut(dock + 11.95, "follow")
                self.real.append((dock + 9.46, dock + 11.95))
            elif i == 3:
                self.cut(dock + 17.21, "opening")
                self.cut(dock + 21.92, "follow")
            inbound = next(f["t"] for f in tr.frames if f["t"] > dock and f["q"][0] > 10.6)
            self.cut(inbound - 2.64, "threshold", i)

    def scene(self, t):
        j = bisect_right(self.starts, t) - 1
        a, name, i = self.cuts[j]
        b = self.starts[j + 1] if j + 1 < len(self.starts) else self.track.end
        u = (t - a) / (b - a)
        p = u * u * (3 - 2 * u) - 0.5
        return j, self.view(name, t, i, p)

    def view(self, name, t, i, p):
        tr = self.track
        m = tr.layout["mirror"]
        x, y = tr.layout["bags"][i]
        y *= m
        b = tr.layout["pivot"][1] * m
        v = tr.layout["van_y"] * m
        van = v + (i - 2) * 0.31
        q = tr.frames[max(0, bisect_right(tr.times, t) - 1)]
        # Smooth travel uses the measured chassis, with the same interpolation
        # as the playback. The operator cameras stay independent of policy RGB.
        k = bisect_right(tr.times, t)
        rx = q["q"][0]
        if k < len(tr.times):
            r = tr.frames[k]
            rx += (r["q"][0] - rx) * (t - q["t"]) / (r["t"] - q["t"])

        def camera(ex, ey, ez, ax, ay, az, fov):
            return (ex, ey * m, ez), (ax, ay * m, az), fov

        if name == "survey":
            return camera(6.12 + 0.346 * p, -8.18 + 0.34 * p, 2.35 - 0.19 * p, 6.15, -0.64, 1.327, 60 - 2 * p)
        if name == "teller":
            return camera(9.998 - 0.361 * p, 1.621, 1.662, 7.364, 2.45, 1.485, 53)
        if name == "approach":
            return camera(2.626 + 0.85 * p, -1.738, 1.99 - 0.201 * p, 7.225, -0.947, 0.66, 55 - 7 * p)
        if name == "opening":
            return camera(7.73 + 0.289 * p, -4.98 + 0.52 * p, 2.184 - 0.35 * p, 7.62, -0.411, 1.012, 46 - 3 * p)
        if name == "cctv":
            return camera(6.39 - 0.235 * p, 1.61, 2.47 + 0.08 * p, 6.15, 2.42, 2.783, 36)
        if name == "patrol":
            return camera(4.423 + 0.082 * p, 1.251, 1.283, 5.991, 1.548, 1.178, 67)
        if name == "beam":
            return camera(8.33 - 0.076 * p, 0.950, 1.615, 7.72, -1.694, 0.676, 60)
        if name == "follow":
            return camera(max(2.13, rx - 2.405), -1.707, 1.464, rx + 0.54, -0.988, 0.742, 62)
        if name == "lane":
            return camera(
                7.23 + 0.79 * p, -5.52 + 0.28 * p, 2.491 - 0.28 * p, rx * 0.69 + 2.08, -0.45, 1.085, 52
            )
        if name == "cross":
            return camera(7.02 + 0.49 * p, -6.815, 2.303 + 0.23 * p, 6.97, -0.80, 1.313, 55)
        if name == "return":
            return camera(max(2.09, rx - 2.40), -1.723, 1.411 + 0.258 * p, rx - 0.26, -1.00, 0.754, 56)
        if name == "release":
            return camera(9.52 + 0.29 * p, b - 1.911, 1.49, 10.79, b - 0.26, 0.867, 55)
        if name == "handle":
            return camera(10.452 + 0.041 * p, b - 0.570, 0.947 - 0.061 * p, 11.044, b, 0.802, 40)
        if name == "portal":
            return camera(9.65 + 0.26 * p, -2.994, 1.67, 11.287, -0.811, 1.07, 66)
        if name == "threshold":
            return camera(13.955 - 0.13 * p, -2.978, 1.976, 11.93 + 1.41 * p, -1.044, 0.713, 56)
        if name == "vault":
            return camera(12.213, -3.32 + 0.083 * p, 2.17, 13.96, y + 0.211, 0.677, 57)
        if name == "pick":
            return camera(x - 2.252 + 0.22 * p, y - 1.92, 1.102 - 0.052 * p, x - 0.481, y + 0.068, 0.708, 46)
        if name == "strap":
            return camera(x - 0.63 + 0.07 * p, y - 1.026, 1.038 - 0.083 * p, x - 0.149, y + 0.022, 0.88, 39)
        if name == "turn":
            return camera(14.608, -3.435 + 0.11 * p, 1.641, 12.68, -0.902, 0.876, 57)
        if name == "dock":
            return camera(3.855, -3.612, 1.637 + 0.23 * p, 2.36, v + 0.232, 0.826, 69)
        if name == "deck":
            return camera(0.396, v - 0.56, 1.352, 1.942, van + 0.04, 0.797, 49 - 3 * p)
        if name == "unload":
            return camera(
                3.630 - 0.24 * p, van + (1.46 if i == 4 else 1.944), 1.417 - 0.109 * p, 2.027, van, 0.762, 55
            )
        if name == "depart":
            return camera(3.799, -0.203, 2.248, 2.689, v + 0.092, 0.762, 69)
        if name == "exit":
            return camera(3.864, 0.05, 1.729 + 0.126 * p, 2.302, v, 0.725, 68 + 3 * p)
        raise ValueError(name)

    def rate(self, t):
        return next((r for a, b, r in self.speeds if a <= t < b), 1.0)

    def times(self, fps, start=0.0, stop=None, realtime=False):
        """Advance by the displayed factor and include the final scored state."""
        end = min(self.track.end, stop) if stop is not None else self.track.end
        if fps <= 0 or not 0 <= start < end:
            raise ValueError("choose a positive frame rate and a valid interval")
        t = start
        while t < end - 1e-7:
            speed = 1.0 if realtime else self.rate(t)
            yield t, speed
            t += speed / fps
        yield end, 1.0
