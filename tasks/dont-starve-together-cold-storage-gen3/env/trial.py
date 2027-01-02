"""Game2Sim entry. Do not import Kit on a checker's plain Python machine."""

import argparse
import json
import os
from pathlib import Path
from . import hand as tool
from .rules import DT, FOOD, SLOTS, WATCHDOG, layout, stable, zone, conclude


class Finished(Exception):
    pass


class Episode:
    def __init__(self, seed, off=(), twin=False, record=None, friction=1.1, dt=DT):
        if dt not in (0.001, 0.002):
            raise ValueError("Use 2 ms or 1 ms")
        self.dt = dt
        self.scale = round(0.002 / dt)
        import numpy as np
        from .physics import World
        from .skills import Motion

        self.np = np
        self.start = layout(seed, twin)
        self.off = tuple(off)
        self.panel = tuple(self.start["percent"].items())
        self.world = World(self.start, friction, dt)
        self.motion = Motion(self.step, self.world.sense, self.mark, self.drive, dt=dt)
        self.events = []
        self.record = record
        self.actions = []
        self.frames = []
        self.switch = []
        self.rail = []
        self.opened = False
        self.sealed = False
        self.at_seal = None
        self.pull = self.push = 0.0
        self.previous = self.world.slide
        self.samples = []
        self.lifts = set()
        self.credit = {}
        self.dwell = {}
        self.status = "ready"
        self.remaining = {}
        self.peak = 0.0
        self.contact_steps = 0
        self.latch = None
        self.at_press = None
        self.note("reset", seed=seed, twin=twin, dt_s=dt)
        self.capture()

    def drive(self, v):
        self.world.speed = float(v)

    @property
    def t(self):
        return round(self.world.n * self.dt, 6)

    def note(self, event, **info):
        self.events.append(dict(t=self.t, event=event, **info))

    def mark(self, name, **args):
        self.actions.append(dict(t=self.t, op=name, **args))

    def capture(self):
        w = self.world
        if self.record and (not self.frames or self.frames[-1][0] != w.n):
            self.frames.append(
                (
                    w.n,
                    w.q.copy(),
                    w.arm.get_dof_velocities()[0, w.joints].copy(),
                    w.target[0].copy(),
                    w.arm.get_link_transforms()[0].copy(),
                    w.pose.copy(),
                    w.food.get_velocities()[w.indices].copy(),
                    w.touch.copy(),
                    w.support.copy(),
                    w.stroke,
                    len(self.actions) - 1,
                    w.arm.get_dof_positions()[0].copy(),
                    w.arm.get_dof_velocities()[0].copy(),
                    w.vel[0].copy(),
                    w.effort or 0.0,
                    len(self.credit),
                    20 * sum(v > 0 for v in self.remaining.values()),
                )
            )

    def end(self, status, **info):
        self.status = status
        self.note(status, **info)
        # A periodic capture may have run on this very tick before scoring.
        # Replace it with the settled terminal state, keeping one row per tick.
        if self.record and self.frames and self.frames[-1][0] == self.world.n:
            self.frames.pop()
        self.capture()
        raise Finished

    def scan(self):
        w = self.world
        vel = w.food.get_velocities()[w.indices]
        if self.record and (not self.samples or self.samples[-1][0] != w.n):
            # SI data used by the detector. The final inspector is independent
            # of stored/lift events and does not need the original Kit build.
            np = self.np
            measures = np.column_stack(
                (
                    w.pose[:, :3],
                    1 - 2 * (w.pose[:, 3] ** 2 + w.pose[:, 4] ** 2),
                    np.linalg.norm(vel[:, :3], axis=1),
                    np.linalg.norm(vel[:, 3:], axis=1),
                    w.support,
                    w.touch[:5],
                )
            )
            self.samples.append((w.n, measures))
        for i, f in enumerate(FOOD):
            p = w.pose[i]
            s = zone(p[:3])
            ok = (
                s is not None
                and f in self.lifts
                and stable(
                    vel[i],
                    1 - 2 * (p[3] ** 2 + p[4] ** 2),
                    w.support[i, 1 if s < 2 else 2] > 0.02,
                    w.touch[i].sum() > 0.001,
                )
            )
            old = self.dwell.get(f)
            if not ok or (old and old[0] != s):
                self.dwell.pop(f, None)
                if f in self.credit:
                    self.note("displaced", item=f, slot=self.credit.pop(f))
            if ok:
                then = self.dwell.setdefault(f, (s, w.n))[1]
                if w.n - then >= 50 * self.scale and f not in self.credit:
                    self.credit[f] = s
                    self.note(
                        "stored",
                        item=f,
                        slot=s,
                        normal_N=round(float(w.support[i].sum()), 4),
                        error_mm=round(1000 * float(self.np.linalg.norm(p[:2] - SLOTS[s])), 3),
                    )
                    self.capture()

    def step(self, q, vel, width, force):
        w = self.world
        w.tick(q, vel, width, force)
        # Credit travel under actual load, not the requested joint path.
        dy = w.slide - self.previous
        self.previous = w.slide
        if self.record:
            self.rail.append((w.slide, *w.handle, w.opening()))
        if not self.opened:
            if min(w.handle) > 0.10:
                self.pull += dy
            if w.slide >= 0.255 and self.pull >= 0.16:
                self.opened = True
                self.note(
                    "opened", mm=round(w.slide * 1000, 3), loaded_mm=round(self.pull * 1000, 3)
                )
                self.capture()
        elif not self.sealed:
            if max(w.handle) > 0.05 and w.opening() < 0.012:
                self.push -= dy
            if w.slide < 0.008 and self.push >= 0.16:
                self.sealed = True
                self.at_seal = self.credit.copy()
                self.note(
                    "sealed", mm=round(w.slide * 1000, 3), loaded_mm=round(self.push * 1000, 3)
                )
                self.capture()
        elif w.slide > 0.014:
            self.end("broken_seal")
        if w.n % (5 * self.scale) == 0:
            for i, n in enumerate(FOOD):
                if n not in self.lifts and w.pose[i, 2] > 0.115 and min(w.touch[i]) > 0.01:
                    self.lifts.add(n)
                    self.note(
                        "lift",
                        item=n,
                        height_mm=round(float(w.pose[i, 2]) * 1000, 3),
                        normals_N=[round(float(v), 3) for v in w.touch[i]],
                    )
                    self.capture()
            self.scan()
        if w.n % (25 * self.scale) == 0:
            self.capture()
        press = float(w.touch[5].sum())
        if self.record:
            self.switch.append((w.stroke, press))
        if press > 0.05:
            self.peak = max(self.peak, w.stroke)
        self.contact_steps = self.contact_steps + 1 if press > 0.05 and w.stroke > 0.007 else 0
        if self.latch is None and self.contact_steps >= 3 * self.scale:
            self.scan()
            self.latch = w.n
            self.at_press = self.credit.copy()
            self.note("press", mm=round(w.stroke * 1000, 3), force_N=round(press, 4))
            self.capture()
        if (
            self.latch is not None
            and w.n - self.latch >= 75 * self.scale
            and w.stroke < 0.001
            and press < 0.01
        ):
            self.scan()
            self.note(
                "release", peak_mm=round(self.peak * 1000, 3), rest_mm=round(w.stroke * 1000, 3)
            )
            if not self.opened or not self.sealed or w.slide > 0.008:
                self.end("open_box")
            if self.credit != self.at_press or self.at_seal != self.at_press:
                self.end("disturbed_storage")
            slots = {n: self.credit.get(n) for n in FOOD}
            status, self.remaining = conclude(self.start["percent"], slots, self.t, self.off)
            if self.remaining:
                self.note("day_four", slots=slots, margin_days=self.remaining)
            self.end(status)
        if w.n >= round(WATCHDOG / self.dt):
            self.end("safety_timeout")

    def result(self):
        count = sum(v > 0 for v in self.remaining.values())
        return dict(
            completed=self.status == "preserved",
            timed_out=self.status == "safety_timeout",
            seconds=self.t,
            source_score=count,
            benchmark_score=20 * count,
            start=self.start,
            events=self.events,
            notes=self.status,
        )

    def save(self):
        if not self.record:
            return
        path = Path(self.record)
        path.parent.mkdir(exist_ok=True, parents=True)
        names = "step joints velocity target links food motion touch support stroke action all_q all_dq drive_vel effort credited benchmark_score".split()
        data = {
            name: self.np.asarray(col, dtype="i4" if name in ("step", "action") else "f4")
            for name, col in zip(names, zip(*self.frames))
        }
        data["sample_step"] = self.np.asarray([n for n, v in self.samples], dtype="i4")
        data["samples"] = self.np.asarray([v for n, v in self.samples], dtype="f4")
        if tool.DEX3:
            data["pad_hits"] = self.np.asarray(self.world.pad_log, "f4").reshape(-1, 4)
        self.np.savez_compressed(
            path,
            **data,
            rail=self.np.asarray(self.rail, dtype="f4"),
            button=self.np.asarray(self.switch, dtype="f4"),
            dof_names=self.world.arm.shared_metatype.dof_names,
            link_names=self.world.links,
            food_names=FOOD,
            dt_s=self.dt,
            commands=json.dumps(self.actions),
            disabled=json.dumps(self.off),
            report=json.dumps(self.result(), allow_nan=False),
        )

    def play(self, policy):
        try:
            self.motion.ready()
            policy(self.motion, self.panel)
            self.end("stopped")
        except Finished:
            self.save()
            return self.result()
        except Exception as exc:
            self.status = "error"
            self.note("error", kind=type(exc).__name__)
            self.capture()
            self.save()
            raise
        finally:
            self.world.close()


def run(plan, seed, rules_off, *, twin=False, record=None):
    from .kit import boot

    boot()
    from policies import plans

    if record is None and os.getenv("G2S_RECORD"):
        suffix = "".join("-" + k for k in rules_off) + ("-twin" if twin else "")
        record = Path(os.environ["G2S_RECORD"]) / f"{plan}{suffix}-{seed}.npz"
    return Episode(seed, rules_off, twin, record).play(getattr(plans, plan))


def describe(seed):
    from .rules import faults, viable

    data = layout(seed)
    fits = list(viable(data["percent"], WATCHDOG))
    xy = list(data["positions"].values())
    gap = min(b[0] - a[0] - 0.042 for a, b in zip(xy, xy[1:]))
    return dict(
        layout=data,
        problems=faults(data),
        pairs=len(fits),
        guaranteed_margin_days=round(max((m for _, m in fits), default=0.0), 4),
        min_gap_mm=round(1000 * gap, 3),
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("plans", nargs="+")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--twin", action="store_true")
    p.add_argument("--verbose", action="store_true")
    args = p.parse_args()
    from .kit import stop
    import time

    try:
        for seed in range(args.seed, args.seed + args.count):
            for condition in args.plans:
                plan, _, rule = condition.partition(":")
                t = time.monotonic()
                r = run(plan, seed, [rule] if rule else [], twin=args.twin)
                if args.verbose:
                    print(json.dumps(r, allow_nan=False), flush=True)
                print(
                    "TRIAL",
                    condition,
                    seed,
                    r["notes"],
                    r["seconds"],
                    r["benchmark_score"],
                    [e.get("item") for e in r["events"] if e["event"] == "stored"],
                    round(time.monotonic() - t, 2),
                    flush=True,
                )
        print("COLD_DONE", flush=True)
    finally:
        stop()


if __name__ == "__main__":
    main()
