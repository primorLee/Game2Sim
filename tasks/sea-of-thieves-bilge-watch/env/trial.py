"""One live episode. The state recorder never writes to the dynamics."""

import json
from math import atan2
import os
from pathlib import Path

from .rules import HandTravel, LIMIT, STATIONS, Water, judge, layout, faults


def describe(seed):
    s = layout(seed)
    return dict(
        layout=s,
        problems=faults(s),
        side_m=s["bay"],
        distance_m=abs(s["far"]),
        near_rate=s["leaks"][0],
        far_rate=s["leaks"][1],
        torsion=s["torque"],
        travel_m=s["x"],
    )


class End(Exception):
    pass


class Watch:
    def __init__(
        self, seed, off=(), *, dt=0.002, record=None, invert=False, profile="standard", limit=LIMIT
    ):
        import numpy as np
        from .body import Body
        from .course import make
        from .rack import Rack
        from .body import ROBOT
        from .gait import Gait
        from .walk import Walker

        if dt not in (0.001, 0.002):
            raise ValueError("expected 1 or 2 ms")
        self.np = np
        self.dt = dt
        self.ms = round(1000 * dt)
        self.limit = limit
        self.off = tuple(off)
        self.s = s = layout(seed, invert=invert, profile=profile)
        if faults(s):
            raise ValueError(faults(s))
        self.level = Water(s, off)
        self.rows = []
        self.events = []
        self.raw = []
        self.hits = []
        self.state = "running"
        self.record = record
        self.pending = None
        self.reset_ms = 0
        self.batches = 0
        self.impulses = np.zeros((3, 5))
        self.loads = [HandTravel() for _ in range(3)]
        self.strokes = [0, 0]
        self.reached = False
        self.tipped = False
        self.in_bin = [0] * 36
        self.fill_ms = 0
        self.seen = set()
        self.stable_ms = 0
        self.apex = -10.0
        self.peak = [0.0, 0.0, 0.0]
        self.touch_duration = [0, 0, 0]
        self.foot = np.zeros(4)
        self.b = Body(make(self.s, dt), dt)
        self.r = Rack(self.b, s)
        self.p, self.v, self.w, self.gravity = self.b.sense()
        self.low = float(self.p[2])
        self.high_tilt = 0.0
        self.gait = Gait()
        self.rest = np.array(ROBOT["home"][29:])
        self.curl = np.array(ROBOT["curl"])
        self.cmd = (0.0,) * 20
        self.robot = Walker(self.step, self.read)
        self.note("reset", seed=seed, dt_s=dt, invert=invert, disabled=list(self.off))
        self.capture()

    @property
    def now(self):
        return round(self.b.n * self.dt, 4)

    @property
    def score(self):
        return judge(len(self.level.patched), len(self.level.caught), self.state == "safe")

    def note(self, event, **data):
        p = self.b.art.get_root_transforms()[0]
        self.events.append(
            dict(
                t=self.now,
                event=event,
                x=round(float(p[0]), 5),
                y=round(float(p[1]), 5),
                water=self.level.level,
                points=self.score,
                **data,
            )
        )

    def end(self, reason):
        self.state = reason
        self.note(reason)
        raise End

    def read(self):
        a, b, c, d = map(float, self.p[3:])
        return dict(
            x=float(self.p[0]),
            y=float(self.p[1]),
            z=float(self.p[2]),
            vx=float(self.v[0]),
            vy=float(self.v[1]),
            yaw_rate=float(self.v[5]),
            heading=atan2(2 * (d * c + a * b), 1 - 2 * (b * b + c * c)),
            q=self.b.q.copy(),
            dq=self.b.dq.copy(),
            seconds=self.now,
            level=self.level.level,
            leaks=tuple(self.s["leaks"]),
            sealed=tuple(self.r.armed),
            degrees=round(self.r.angle, 2),
            delivered=len(self.level.caught),
            points=self.score,
        )

    def witness(self, i):
        return dict(
            impulse_Ns=[round(float(x), 6) for x in self.impulses[i]],
            hand_ms=self.touch_duration[i],
            loaded=round(float(self.loads[i].travel), 6),
            same_tick=round(float(self.loads[i].raw), 6),
            peak=round(float(self.peak[i]), 6),
        )

    def motion(self, prev):
        r = self.r
        current = [float(r.slide[0]), float(r.slide[1]), r.angle]
        self.impulses += r.j
        for i, pos in enumerate(current):
            self.peak[i] = max(self.peak[i], pos)
            hand = sum(r.j[i, :3])
            self.loads[i].tick(self.ms, hand, pos - prev[i])
            if hand > 1e-6:
                self.touch_duration[i] += self.ms
                if i not in self.seen:
                    self.note("contact", station=STATIONS[i])
                    self.seen.add(i)
            if self.record and sum(r.j[i]) > 1e-7:
                self.hits.append((self.b.n, i, *r.j[i]))
            if self.impulses[i, 4] > 0.05:
                self.note("impact", station=STATIONS[i], actors=sorted(r.actors), **self.witness(i))
                self.end("body_push")
        for i in range(2):
            if r.armed[i]:
                if current[i] < 0.048:
                    self.end("loose_patch")
                continue
            self.strokes[i] = self.strokes[i] + self.ms if current[i] >= 0.055 else 0
            if self.pending is not None or self.strokes[i] < 240:
                continue
            if (
                sum(self.impulses[i, :3]) < 0.04
                or self.loads[i].travel < 0.024
                or self.touch_duration[i] < 18
            ):
                continue
            self.level.patch(i)
            r.armed[i] = True
            self.pending = i
            self.note(
                "sealed",
                station=STATIONS[i],
                mm=round(current[i] * 1000, 4),
                held_ms=self.strokes[i],
                **self.witness(i),
            )
        return current

    def pour(self, xyz):
        r = self.r
        # A real load must have been resting in the cup before this stroke.
        if self.batches >= 4 or self.pending in (0, 1):
            return
        if r.feed != self.batches:
            return
        lo = 9 * self.batches
        hi = lo + 9
        if not self.reached:
            ready = abs(r.angle) < 4.0 and r.inbox(xyz[lo:hi]).all()
            self.fill_ms = self.fill_ms + self.ms if ready else 0
            if self.fill_ms >= 80:
                self.reached = True
                self.note("filled", batch=self.batches + 1, ids=list(range(lo, hi)))
        if not self.reached:
            return
        if (
            not self.tipped
            and r.angle >= 60.0
            and self.loads[2].travel >= 18.0
            and sum(self.impulses[2, :3]) >= 0.04
            and self.touch_duration[2] >= 18
        ):
            self.tipped = True
            self.pending = 2
            self.note(
                "tipped", batch=self.batches + 1, degrees=round(r.angle, 5), **self.witness(2)
            )
        if not self.tipped:
            return
        present = r.outboard(xyz[lo:hi])
        fresh = []
        for i, keep in enumerate(present, lo):
            self.in_bin[i] = self.in_bin[i] + self.ms if keep else 0
            if self.in_bin[i] >= 120 and i not in self.level.caught:
                fresh.append(i)
        if fresh:
            removed = self.level.bail(fresh)
            self.note("outboard", ids=fresh, removed=removed, batch=self.batches + 1)

    def let_go(self):
        # Release at the line and keep clear for 120 ms. The next load
        # drops only after the rocker returns and both tools have left it.
        i = self.pending
        if i is None:
            return
        x = float(self.b.art.get_root_transforms()[0, 0])
        self.apex = max(x, self.apex)
        clear = (
            x <= self.s["x"] - 0.775
            and self.apex - x >= 0.205
            and sum(self.r.j[i]) < 1e-6
            and (i != 2 or abs(self.r.angle) < 4.0)
        )
        self.reset_ms = self.reset_ms + self.ms if clear else 0
        if self.reset_ms < 120:
            return
        if i == 2:
            lo = 9 * self.batches
            count = sum(j in self.level.caught for j in range(lo, lo + 9))
            if not count:
                self.end("inboard")
            self.batches += 1
            self.tipped = False
            self.reached = False
            self.fill_ms = 0
            self.note("bail", batch=self.batches, retained=count)
            if self.batches < 4:
                self.r.feed = self.batches
                self.note("feed", drawer=self.batches)
        self.note(
            "released",
            station=STATIONS[i],
            back_m=round(self.apex - x, 5),
            actors=sorted(self.r.actors),
            **self.witness(i),
        )
        self.r.actors.clear()
        self.pending = None
        self.reset_ms = 0
        self.apex = -10.0
        self.seen.discard(i)
        self.impulses[i] = 0.0
        self.touch_duration[i] = 0
        self.loads[i] = HandTravel()
        self.peak[i] = 0.0

    def step(self, cmd):
        b = self.b
        r = self.r
        self.cmd = cmd
        self.foot.fill(0.0)
        gait = self.gait.update(self.w, self.gravity, cmd[:3], b.q, b.dq)
        mix = cmd[5]
        gait[14] += cmd[4] * mix
        target = self.np.r_[gait, (1.0 - mix) * self.rest + mix * self.curl * cmd[3]]
        for _ in range(20 // self.ms):
            prev = (float(r.slide[0]), float(r.slide[1]), r.angle)
            r.before()
            b.step(target, cmd[5:])
            r.contacts()
            self.foot += r.feet
            xyz = r.loads()
            if self.record:
                self.raw.append((*r.slide[:2], r.angle, *r.slide[3:]))
            # A breach reaching the rim beats a simultaneous rescue.
            if self.level.tick(self.ms):
                self.end("sank")
            self.motion(prev)
            self.pour(xyz)
            self.let_go()
            if self.pending is None and self.level.rescued():
                self.stable_ms += self.ms
            else:
                self.stable_ms = 0
            if self.stable_ms >= 200:
                self.end("safe")
            if b.n >= round(self.limit / self.dt):
                self.end("bell")
        self.sense()
        self.capture()

    def sense(self):
        self.p, self.v, self.w, self.gravity = self.b.sense()
        self.low = min(float(self.p[2]), self.low)
        self.high_tilt = max(self.high_tilt, float(1.0 + self.gravity[2]))
        if self.low < 0.58 or self.high_tilt > 0.50:
            self.end("fell")
        if abs(self.p[1] - self.s["bay"]) > 2.31 or not -1.28 <= self.p[0] <= 1.48:
            self.end("off_deck")

    def capture(self):
        if not self.record:
            return
        b = self.b
        p, v, _, _ = b.sense()
        links = b.art.get_link_transforms()[0].copy()
        sample = (
            b.n,
            p,
            v,
            b.q.copy(),
            b.dq.copy(),
            self.cmd,
            links,
            self.r.state.copy(),
            self.r.loads(),
            self.foot.copy(),
            self.level.level,
            self.score,
            tuple(self.r.armed),
            len(self.level.caught),
            self.r.feed,
            self.gait.a.copy(),
        )
        if self.rows and self.rows[-1][0] == b.n:
            self.rows[-1] = sample
        else:
            self.rows.append(sample)

    def save(self, result):
        np = self.np
        path = Path(self.record)
        path.parent.mkdir(exist_ok=True, parents=True)

        def delta(x, scale):
            ticks = np.rint(np.asarray(x, dtype=np.float64) * scale)
            if abs(ticks).max() > 32767:
                raise ArithmeticError("state outside encoding bounds")
            code = ticks.astype("i2")
            code[1:] = np.diff(code, axis=0)
            return code

        keys = "step base velocity q dq commands links fixtures balls foot_Ns water points sealed caught feed gait".split()
        a = dict(zip(keys, zip(*self.rows)))
        samples = np.arange(0, len(self.rows), 2)
        if samples[-1] != len(self.rows) - 1:
            samples = np.append(samples, len(self.rows) - 1)
        links = np.asarray(a.pop("links"))[samples]
        data = dict(
            step=np.asarray(a.pop("step"), "i4"),
            commands=np.asarray(a.pop("commands"), "f8"),
            frames=samples.astype("i4"),
            xyz=delta(links[:, :, :3], 5000.0),
            xyzw=delta(links[:, :, 3:], 32000.0),
            balls=delta(a.pop("balls"), 5000.0),
            q=delta(a.pop("q"), 8000.0),
            dq=np.asarray(a.pop("dq"), "f2"),
            contacts=np.asarray(self.hits, "f4").reshape((-1, 7)),
            rack=np.asarray(self.raw, "f4"),
            report=json.dumps(result, allow_nan=False),
            names=self.b.names,
            off=json.dumps(self.off),
        )
        for key, col in a.items():
            data[key] = np.asarray(col, "f4")
        np.savez_compressed(path, **data)

    def play(self, plan):
        try:
            # The scripted baseline uses the chart. An agent using the RGB
            # interface receives only the instrument panel and proprioception.
            try:
                plan(
                    self.robot,
                    dict(
                        x=self.s["x"],
                        bay=self.s["bay"],
                        far=self.s["far"],
                        leaks=tuple(self.s["leaks"]),
                    ),
                )
                self.end("stopped")
            except End:
                pass
            self.capture()
            success = self.state == "safe"
            result = dict(
                completed=success,
                timed_out=self.state == "bell",
                seconds=self.now,
                benchmark_score=self.score,
                source_score=int(success),
                start=self.s,
                events=self.events,
                notes=self.state,
            )
            if self.record:
                self.save(result)
            return result
        finally:
            self.r = None
            self.b.close()


def run(
    plan, seed, rules_off, *, invert=False, record=None, dt=0.002, profile="standard", limit=LIMIT
):
    from .kit import boot

    boot()
    from policies import plans

    if record is None and os.getenv("G2S_RECORD"):
        tag = "".join("-" + k for k in rules_off)
        if invert:
            tag += "-invert"
        if dt != 0.002:
            tag += "-fine"
        if profile != "standard":
            tag += "-" + profile
        record = Path(os.environ["G2S_RECORD"]) / f"{plan}{tag}-{seed}.npz"
    return Watch(
        seed, rules_off, dt=dt, record=record, profile=profile, invert=invert, limit=limit
    ).play(getattr(plans, plan))
