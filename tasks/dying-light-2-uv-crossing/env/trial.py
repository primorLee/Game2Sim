import json
import os
from functools import lru_cache
from math import atan2, degrees, hypot
from pathlib import Path

from .rules import (
    CAP,
    FIXTURES,
    GOAL_X,
    LIMIT,
    advance,
    faults,
    finish,
    inside,
    layout,
    loaded_plate,
    valid_press,
)
from .walk import Walker


def describe(seed):
    scene = layout(seed)
    return dict(
        layout=scene,
        problems=faults(scene),
        side_m=scene["uv"][1],
        clearance_m=round(abs(scene["uv"][1]) - scene["radius"], 4),
        radius_m=scene["radius"],
        gate1=scene["gate1"],
        gate2=scene["gate2"],
    )


class End(Exception):
    pass


@lru_cache(maxsize=128)
def name_of(code):
    from pxr import PhysicsSchemaTools

    return str(PhysicsSchemaTools.intToSdfPath(code)).rsplit("/", 1)[-1]


class Crossing:
    def __init__(self, seed, off=(), mirror=False, record=None, profile="nominal", dt=0.002):
        import numpy as np

        from .body import FEET, ROBOT, Body
        from .course import make
        from .gait import Gait

        self.np = np
        if dt not in (0.002, 0.001):
            raise ValueError("Use 2 ms, or 1 ms for the convergence check")
        self.dt = dt
        self.substeps = round(0.02 / dt)
        self.feet = FEET
        self.curl = np.array(ROBOT["curl"])
        if not set(off) <= {"dark_decay", "second_plate"}:
            raise ValueError("unknown rule")
        self.start = layout(seed, mirror, profile)
        self.gait = Gait()
        self.robot = Body(make(self.start, dt), dt)
        self.obstacles = [
            self.robot.view.create_rigid_body_view("/World/" + key) for key in FIXTURES
        ]
        self.agent = Walker(self.step, self.read)
        self.off = off
        self.record = record
        self.events = []
        self.rows = []
        self.contact_log = []
        self.pad_hold = {}
        self.post_clear = [0.0, 0.0]
        self.hand_N = 0.0
        self.face_index = {4: "gate1", 5: "gate2"}
        self.touches = {}
        self.stroke = [0.0, 0.0]
        self.reach = []
        self.violation = None
        self.illegal = {}
        self.link = self.robot.names.index("left_wrist_yaw_link")
        self.state = "running"
        self.trips = {}
        self.charge = CAP
        self.health = 1.0
        self.foot_load = np.zeros(2)
        self.bright = False
        self.brake = 0
        self.p, self.v, self.w, self.gravity = self.robot.sense()
        self.note("reset", seed=seed, mirror=mirror, dt_s=dt)
        self.sense_arm()
        self.capture((0.0, 0.0, 0.0, 0.35, 0.35) + (0.0,) * 8)

    @property
    def now(self):
        return round(self.robot.n * self.dt, 4)

    def note(self, event, **kw):
        p = self.robot.art.get_root_transforms()[0]
        self.events.append(
            dict(t=self.now, event=event, x=round(float(p[0]), 4), y=round(float(p[1]), 4), **kw)
        )

    def end(self, state, **details):
        self.state = state
        self.note(state, charge=round(self.charge, 4), **details)
        raise End

    def read(self):
        x, y, z, w = map(float, self.p[3:])
        return dict(
            x=float(self.p[0]),
            y=float(self.p[1]),
            hand_N=self.hand_N,
            hand_forward=self.reach[-1],
            vx=float(self.v[0]),
            heading=atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)),
            yaw_rate=float(self.v[5]),
            vy=float(self.v[1]),
            seconds=self.now,
            reserve=self.charge,
            health=self.health,
            uv=self.bright,
            q=self.robot.q.copy(),
            feet_N=self.foot_load.copy(),
        )

    def obstacle(self, i):
        return self.obstacles[i].get_transforms()[0].copy()

    def sense_arm(self):
        from .body import inverse

        wrist = self.robot.art.get_link_transforms()[0, self.link]
        self.reach.append(float(inverse(self.p[3:], wrist[:3] - self.p[:3])[0]))

    def contacts(self):
        from .body import inverse

        # A sole or palm can have several collision shapes in the same
        # substep. Accumulate them before making any decision.
        groups = {}
        headers, points = self.robot.sim.get_contact_report()
        for h in headers:
            if not h.num_contact_data:
                continue
            a, b = name_of(h.actor0), name_of(h.actor1)
            if b in FIXTURES:
                a, b = b, a
            if (b in self.feet or a in self.feet) and (
                a in ("deck", "pad1", "pad2") or b == "deck"
            ):
                foot = b if b in self.feet else a
                net = (
                    sum(
                        abs(points[i].impulse[2])
                        for i in range(
                            h.contact_data_offset, h.contact_data_offset + h.num_contact_data
                        )
                    )
                    / 0.02
                )
                self.foot_load[self.feet.index(foot)] += net
            if a not in FIXTURES or b not in self.robot.names:
                continue
            if a.startswith("pad") and b not in self.feet:
                continue
            imp = sum(
                hypot(*points[i].impulse)
                for i in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data)
            )
            groups[a, b] = groups.get((a, b), 0.0) + imp
        plates = {}
        for (a, b), imp in groups.items():
            j = FIXTURES.index(a)
            tf = self.obstacle(j)
            if a.startswith("pad"):
                travel = (0.004 - float(tf[2])) * 1000
            elif a.startswith("face"):
                bar = self.obstacle(1 if j == 4 else 3)
                travel = 1000 * (0.060 + float(inverse(bar[3:], tf[:3] - bar[:3])[0]))
            else:
                travel = degrees(2 * atan2(abs(float(tf[5])), abs(float(tf[6]))))
            if self.record:
                self.contact_log.append(
                    (self.robot.n, j, self.robot.names.index(b), imp / self.dt, travel)
                )
            if imp <= 1e-6:
                continue
            if a.startswith("pad"):
                if a not in self.trips:
                    plates.setdefault(a, []).append((imp, b, travel))
                continue
            name = self.face_index.get(j, a)
            hand = b.startswith("left_hand_") or b == "left_wrist_yaw_link"
            if hand:
                self.hand_N += imp / 0.02
            elif name not in self.trips:
                self.illegal[name] = self.illegal.get(name, 0.0) + imp
                if self.illegal[name] > 0.10 and self.violation is None:
                    self.violation = dict(
                        part=name, link=b, impulse_Ns=round(self.illegal[name], 4)
                    )
            else:
                self.post_clear[int(name[-1]) - 1] += imp
            if not hand or j not in self.face_index or name in self.trips:
                continue
            if name not in self.touches:
                self.touches[name] = dict(
                    first=self.robot.n,
                    peak=0.0,
                    link=b,
                    impulse=0.0,
                    steps=0,
                    stroke=0.0,
                    start=min(self.reach[-26:]),
                    last=-1,
                    reach=0.0,
                    hold=0,
                    streak=0,
                )
                self.note("hand_contact", part=name, link=b, forward_m=round(self.reach[-1], 5))
            m = self.touches[name]
            if m["last"] != self.robot.n:
                m["steps"] += 1
                m["streak"] = 1 if self.robot.n > m["last"] + 1 else m["streak"] + 1
                m["hold"] = max(m["hold"], m["streak"])
            m["last"] = self.robot.n
            m["impulse"] += imp
            m["stroke"] = max(m["stroke"], travel)
            if imp / self.dt > m["peak"]:
                m["peak"] = imp / self.dt
                m["link"] = b
        for name, parts in plates.items():
            # Each pressure plate measures the sum of all foot impulses.
            # Report the dominant foot on the trigger step for attribution.
            _, link, travel = max(parts)
            load = sum(v[0] for v in parts)
            old = self.pad_hold.get(name, (-1, 0, 0.0, 0.0))
            state, pressed = loaded_plate(*old, self.robot.n, load, travel, self.dt)
            self.pad_hold[name] = state
            if pressed:
                _, count, total, peak = state
                self.trips[name] = self.now
                self.note(
                    "press",
                    part=name,
                    link=link,
                    peak_N=round(peak, 3),
                    mm=round(travel, 3),
                    contact_steps=count,
                    impulse_Ns=round(total, 5),
                )

    def check_gates(self):
        from .body import inverse

        for j, name in enumerate(("gate1", "gate2")):
            if name not in self.touches:
                continue
            m = self.touches[name]
            gate = self.obstacle(1 + 2 * j)
            face = self.obstacle(4 + j)
            self.stroke[j] = 1000 * (0.060 + float(inverse(gate[3:], face[:3] - gate[:3])[0]))
            if name in self.trips:
                continue
            if self.robot.n - m["first"] <= round(0.24 / self.dt):
                m["reach"] = max(m["reach"], self.reach[-1] - m["start"])
            angle = degrees(2 * atan2(abs(float(gate[5])), abs(float(gate[6]))))
            if valid_press(m["impulse"], m["hold"] * self.dt, m["stroke"], m["reach"], angle):
                self.trips[name] = self.now
                self.note(
                    "push",
                    part=name,
                    link=m["link"],
                    peak_N=round(m["peak"], 3),
                    hand_impulse_Ns=round(m["impulse"], 4),
                    contact_steps=m["steps"],
                    held_ms=round(m["hold"] * self.dt * 1000),
                    hand_advance_m=round(m["reach"], 4),
                    mm=round(m["stroke"], 3),
                    deg=round(angle, 2),
                )

    def step(self, cmd):
        b = self.robot
        gait = self.gait.update(self.w, self.gravity, cmd[:3], b.q, b.dq)
        fingers = self.curl * self.np.repeat(cmd[3:5], 7)
        arm = cmd[5:]
        if arm[0]:
            # Spread the fingers and move the thumb away from the contact face.
            flat = self.np.array([-0.96, 1.01, 1.0, -0.035, -0.04, -0.035, -0.04])
            fingers[:7] = (1.0 - arm[0]) * fingers[:7] + arm[0] * flat
        goal = self.np.r_[gait, fingers]
        self.foot_load.fill(0.0)
        self.hand_N = 0.0
        for _ in range(self.substeps):
            b.step(goal, arm)
            self.contacts()
        self.p, self.v, self.w, self.gravity = b.sense()
        self.sense_arm()
        if not self.violation:
            self.check_gates()
        lit = inside(self.p, self.start)
        if lit != self.bright:
            self.note("enter_uv" if lit else "leave_uv", charge=round(self.charge, 3))
        self.bright = lit
        self.charge, self.health = advance(self.charge, self.health, lit, 0.02, self.off)
        self.capture(cmd)
        if not self.np.isfinite(self.p).all() or not self.np.isfinite(b.q).all():
            raise FloatingPointError("nonfinite G1 state")
        if self.violation:
            self.end("body_push", **self.violation)
        if self.p[2] < 0.52 or self.gravity[2] > -0.60:
            self.end("fallen")
        if self.health <= 0:
            self.end("exhausted")
        if self.now >= LIMIT:
            self.end("safety_timeout")
        parked = (
            self.p[0] >= GOAL_X
            and abs(self.p[1]) < 0.70
            and hypot(*self.v[:2]) < 0.16
            and sum(self.foot_load) > 120.0
        )
        self.brake = self.brake + 1 if parked else 0
        if self.brake >= 12:
            self.note("landing")
            self.end(finish(self.trips, self.off))

    def capture(self, cmd):
        if self.record:
            b = self.robot
            self.rows.append(
                (
                    self.now,
                    self.p.copy(),
                    self.v.copy(),
                    b.q.copy(),
                    b.dq.copy(),
                    self.gait.a.copy(),
                    b.art.get_link_transforms()[0].copy(),
                    self.np.stack([self.obstacle(i) for i in range(6)]),
                    self.foot_load.copy(),
                    cmd,
                    self.charge,
                    self.health,
                    self.hand_N,
                    self.reach[-1],
                    self.stroke.copy(),
                    self.post_clear.copy(),
                )
            )

    def play(self, plan):
        try:
            plan(
                self.agent,
                {
                    k: (tuple(self.start[k]) if k == "uv" else self.start[k])
                    for k in ("uv", "radius", "end", "gate1", "gate2")
                },
            )
            self.end("stopped")
        except Exception as exc:
            failed = not isinstance(exc, End)
            if failed:
                self.note("error", kind=type(exc).__name__)
                self.state = "error"
            ok = self.state == "escaped"
            score = 100 if ok else 20 * len(self.trips)
            result = dict(
                completed=ok,
                timed_out=self.state in ("safety_timeout", "exhausted"),
                seconds=self.now,
                source_score=round(self.charge, 3),
                benchmark_score=score,
                start=self.start,
                events=self.events,
                notes=self.state,
            )
            if self.record:
                path = Path(self.record)
                path.parent.mkdir(parents=True, exist_ok=True)
                data = {
                    key: self.np.asarray(col, dtype="f8" if key == "commands" else "f4")
                    for key, col in zip(
                        "t base velocity q dq actions links fixtures feet commands immunity health hand_N reach_m stroke_mm incidental_Ns".split(),
                        zip(*self.rows),
                    )
                }
                k = self.np.arange(0, len(self.rows), 2)
                if k[-1] != len(self.rows) - 1:
                    k = self.np.append(k, len(self.rows) - 1)
                data["links"] = data["links"][k]
                data["link_index"] = k.astype("i4")
                data["contacts"] = self.np.asarray(self.contact_log, dtype="f4").reshape(-1, 5)
                # Score awarded for the first valid trigger on each fixture
                # and, on a complete route, for the stable landing.
                times = data["t"].astype(float)
                scores = self.np.zeros(len(times), dtype="i2")
                for event in self.events:
                    if event["event"] in ("press", "push", "escaped"):
                        scores[times + 1e-5 >= event["t"]] += 20
                data["benchmark_score"] = scores
                self.np.savez_compressed(
                    path,
                    **data,
                    report=json.dumps(result, allow_nan=False),
                    names=self.robot.names,
                    off=json.dumps(self.off),
                )
            if failed:
                raise
            return result
        finally:
            self.obstacles = None
            self.robot.close()


def run(plan, seed, rules_off, *, mirror=False, record=None, profile="nominal", dt=0.002):
    from .kit import boot

    boot()
    from policies import plans

    if record is None and os.getenv("G2S_RECORD"):
        suffix = "".join("-" + k for k in rules_off) + ("-mirror" if mirror else "")
        if profile != "nominal":
            suffix += "-" + profile
        if dt != 0.002:
            suffix += "-fine"
        record = Path(os.environ["G2S_RECORD"]) / f"{plan}{suffix}-{seed}.npz"
    return Crossing(seed, rules_off, mirror, record, profile, dt).play(getattr(plans, plan))
