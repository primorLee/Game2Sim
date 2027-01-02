"""One continuous physical journey per trial, from a seeded map to the receiving bay."""

import base64
import gzip
import json
import math
import zlib
from contextlib import ExitStack
from pathlib import Path

import mujoco as mj
import numpy as np

from env.detect import Detector
from env.porter import Walker
from env.rules import DESTINATION, Game
from env.scene import LANES, STOPS, layout, scene
from env.sensor import capture

LOGS = Path(__file__).resolve().parents[1] / "recordings" / "v8.1-rtx"


class Trip:
    def __init__(self, seed, off, dt, log):
        self.walker = Walker(scene(seed), dt)
        self.m, self.d = self.walker.m, self.walker.d
        self.game = Game(off)
        self.use_hand = True
        self.seed = seed
        self.plan = layout(seed)
        self.start = {"map": self.plan, "qpos": self.d.qpos.round(3).tolist()}
        self.detector = Detector()
        self.log = log
        self.written = 0
        self.n = 0
        self.distance = 0.0
        self.dt = dt
        self.action = "start"
        self.command = [0, 0, 0]
        self.leg = 0
        self.exposure = 0.0
        from env.encounters import Patrol

        self.patrols = [Patrol(self, j) for j in (1, 2)]
        self.ladder = self.m.body("ladder").id
        self.deployment = self.d.joint("deploy").qpos
        self.tipped = self.bridged = self.on_deck = False
        self.rain = False
        self.network_ready = False
        self.trim_peak = 0.0
        self.gate = self.pushing = False
        self.cases = {self.m.geom(f"box{i}").id: i for i in range(6)}
        self.rail = self.m.geom("rail").id
        self.pads = {
            k: int(self.m.geom(k).name.startswith("right"))
            for k in range(self.m.ngeom)
            if self.m.geom(k).name.endswith("_pad")
        }
        self.left = {k for k, v in self.pads.items() if v == 0}
        self.offset = int(
            np.flatnonzero(self.m.actuator_trnid[:, 0] == self.m.joint("out0").id)[0]
        )
        self.sway_index = self.m.joint("sway").qposadr[0]
        self.button = self.m.geom("receipt0").id
        self.mat = self.m.geom("mat0").id
        self.switch = self.m.joint("switch0").qposadr[0]
        self.bodies = [self.m.body(f"case{i}").id for i in range(6)]
        self.rack = self.m.body("rack").id
        self.first_case = min(self.cases)
        self.vel = np.stack([self.d.joint(f"parcel{i}").qvel[:3] for i in range(6)])
        self.indices = np.array(
            [self.m.joint(f"parcel{i}").dofadr[0] for i in range(6)]
        )[:, None] + np.arange(3)
        self.filtered = np.zeros((6, 3))
        self.ignore_until = np.zeros(6)
        self.landing = None
        self.overload = np.zeros(6)
        self.fall_time = None
        self.work = self.tilt = self.peak_acc = self.sway = 0.0
        self.torso = self.m.body("torso_link").id
        self.force = np.empty(6)
        self.renderer = None
        self.record()

    def record(self):
        if self.log is None:
            return
        d = self.d
        # qpos plus the model reproduce every link and camera transform.
        row = {
            "t": round(self.game.seconds, 4),
            "action": self.action,
            "velocity": self.command,
            "qpos": d.qpos.tolist(),
            "qvel": d.qvel.tolist(),
            "ctrl": d.ctrl.tolist(),
            "bodies": d.xpos.round(5).tolist(),
            "rotations": d.xquat.round(5).tolist(),
            "camera": d.cam_xpos.round(5).tolist(),
            "axes": d.cam_xmat.round(5).tolist(),
            "contacts": d.contact.geom.tolist(),
            "points": d.contact.pos.round(5).tolist(),
            "events": self.game.events[self.written :],
            "score": self.game.score,
            "likes": self.game.likes,
            "damage": list(self.game.damage),
            "station": self.game.station,
            "leg": self.leg,
            "threat": [p.state for p in self.patrols],
            "shell_pct": round(self.game.shell, 2),
            "rain": self.rain,
            "bridge_rad": round(float(self.deployment[0]), 3),
            "trim_nm": self.d.ctrl[self.walker.trim : self.walker.trim + 2]
            .round(3)
            .tolist(),
            "exposure_s": round(self.exposure, 4),
            "ties": d.eq_active.tolist(),
            "rack_rad": d.qpos[self.sway_index : self.sway_index + 2].tolist(),
            "work_j": round(self.work, 4),
        }
        if hasattr(self, "sample"):
            row["sensor"] = {
                k: base64.b64encode(zlib.compress(self.sample[k].tobytes(), 1)).decode(
                    "ascii"
                )
                for k in ("rgb", "depth_m")
            }
            row["sensor"].update(
                shape=list(self.sample["rgb"].shape),
                focal=float(self.sample["focal"]),
                origin=self.sample["origin"].tolist(),
                rotation=self.sample["rotation"].tolist(),
            )
            del self.sample
        self.written = len(self.game.events)
        self.log.write(json.dumps(row, separators=(",", ":")) + "\n")

    def in_bay(self):
        x, y = self.d.qpos[:2]
        return bool(abs(x - STOPS[-1]) < 0.35 and abs(y) < 0.24)

    def physics(self):
        d, m, g = self.d, self.m, self.game
        if g.over:
            return
        self.n += 1
        g.tick(self.dt)
        self.work += (
            float(np.maximum(0, d.actuator_force[:-1] * d.actuator_velocity[:-1]).sum())
            * self.dt
        )
        if self.fall_time is not None:
            if g.seconds - self.fall_time >= 0.8:
                for (case, obstacle), impulse in self.detector.impacts(self.dt, {}):
                    g.happen(
                        "impact",
                        case=case,
                        obstacle=obstacle,
                        impulse_ns=round(impulse, 6),
                    )
                g.happen("fall")
        elif d.qpos[2] < 0.51 or d.xmat[1, 8] < 0.55:
            self.fall_time = g.seconds
            g.tell("lost_balance")
        elif abs(d.qpos[1]) > 1.87:
            g.happen("off_trail")
        if g.over:
            return
        i = g.station
        leg = self.leg
        if self.n % self.walker.substeps == 0:
            for agent in self.patrols:
                agent.update(self)
            if g.over:
                return
            wet = bool(21.8 < d.qpos[0] < 28.7)
            if self.rain != wet:
                self.rain = wet
                g.tell("timefall" if wet else "shelter", shell_pct=round(g.shell, 2))
            if wet:
                g.rain(0.02)
            self.trim_peak = max(
                self.trim_peak,
                float(
                    np.max(
                        np.abs(
                            d.actuator_force[self.walker.trim : self.walker.trim + 2]
                        )
                    )
                ),
            )
        forces = {}
        hand = on_mat = False
        reaction = 0.0
        pairs = d.contact.geom
        for k in np.flatnonzero(
            (pairs[:, 0] >= self.first_case) | (pairs[:, 1] >= self.first_case)
        ):
            a, b = sorted(pairs[k])
            if (
                self.fall_time is not None
                and b in self.cases
                and a < self.first_case
                and m.geom_bodyid[a] == 0
            ):
                mj.mj_contactForce(m, d, k, self.force)
                pair = (self.cases[b], m.geom(a).name)
                forces[pair] = forces.get(pair, 0.0) + float(self.force[0])
            if (
                b == self.rail
                and not self.pushing
                and self.walker.push
                and a in self.left
            ):
                self.pushing = True
                g.tell(
                    "push_gate",
                    link=m.geom(a).name,
                    angle_rad=round(float(d.joint("swing").qpos[0]), 4),
                )
            if a in self.left and b == self.button:
                hand = True
                self.pressing_link = m.geom(a).name
            if leg == 3 and m.geom_bodyid[b] == self.ladder:
                if (
                    a in self.left
                    and self.walker.push
                    and not self.tipped
                    and self.deployment[0] < 0.16
                ):
                    self.tipped = True
                    g.tell(
                        "push_ladder",
                        link=m.geom(a).name,
                        angle_rad=round(float(self.deployment[0]), 4),
                    )
                if (
                    self.bridged
                    and not self.on_deck
                    and m.geom(a).name.startswith(("tire", "left_sole", "right_sole"))
                ):
                    self.on_deck = True
                    g.tell("crossing_contact", support=m.geom(a).name)
            if b == self.mat and self.cases.get(a) == g.parcel:
                on_mat = True
                mj.mj_contactForce(m, d, k, self.force)
                reaction += float(self.force[0])
        if self.tipped and not self.bridged and self.deployment[0] > 1.58:
            self.bridged = True
            g.tell("spanned", angle_rad=round(float(self.deployment[0]), 4))
        if self.pushing and not self.gate and d.joint("swing").qpos[0] >= 0.35:
            self.gate = True
            g.tell("opened", angle_rad=round(float(d.joint("swing").qpos[0]), 4))
        for case, _ in forces:
            self.ignore_until[case] = g.seconds + 0.16
        for (case, obstacle), impulse in self.detector.impacts(self.dt, forces):
            g.happen(
                "impact", case=case, obstacle=obstacle, impulse_ns=round(impulse, 6)
            )
        if g.arrived and not g.released and self.fall_time is None:
            travel = float(d.qpos[self.switch])
            if i == 6 and not hand and travel < 0.005:
                self.network_ready = True
            if self.detector.press(self.dt, hand, travel):
                if i == 6 and self.network_ready:
                    g.happen(
                        "connect",
                        link=self.pressing_link,
                        in_bay=self.in_bay(),
                        travel_m=round(travel, 4),
                    )
                elif i == 0:
                    g.happen(
                        "press",
                        station=i,
                        link=self.pressing_link,
                        in_bay=self.in_bay(),
                        travel_m=round(travel, 4),
                    )
        if g.released and on_mat and self.landing is None:
            parcel = g.parcel
            speed = max(0.0, -float(d.cvel[self.bodies[parcel], 5]))
            self.landing = [g.seconds, speed, 0.0]
            d.eq_active[parcel] = 0
            g.tell("touchdown", case=parcel, speed_m_s=round(speed, 5))
        if self.landing is not None and self.landing[2] >= 0:
            self.landing[2] += reaction * self.dt
            if (
                not on_mat
                or d.qvel[self.indices[g.parcel, 2]] >= 0
                or g.seconds - self.landing[0] >= 0.08
            ):
                g.happen(
                    "landing",
                    case=g.parcel,
                    speed_m_s=round(self.landing[1], 5),
                    impulse_ns=round(self.landing[2], 6),
                    mass_kg=self.plan["masses"][g.parcel],
                )
                self.landing[2] = -1
        if g.released and not d.eq_active[g.parcel] and self.fall_time is None:
            body = self.bodies[g.parcel]
            x, y, _z = d.xpos[body]
            inside = abs(x - STOPS[-1] + 0.36) < 0.42 and abs(y + 0.8) < 0.343
            velocity = d.cvel[body]
            if self.detector.settled(
                self.dt,
                on_mat,
                inside,
                np.linalg.norm(velocity[3:]),
                np.linalg.norm(velocity[:3]),
            ):
                g.happen(
                    "settled",
                    station=i,
                    case=g.parcel,
                    xyz_m=d.xpos[body].round(3).tolist(),
                )
                self.detector = Detector()
                self.landing = None
        if self.n % round(0.05 / self.dt) == 0 or (
            self.log is not None and self.written < len(g.events)
        ):
            self.record()

    def move(self, action, v=(0.0, 0.0, 0.0), reach=0.0):
        if self.game.over:
            return
        self.action = action
        self.command = list(map(float, v))
        start = self.d.qpos[:2].copy()
        self.walker.drive(v, self.physics, reach)
        self.distance += float(np.linalg.norm(self.d.qpos[:2] - start))
        self.tilt = max(
            self.tilt,
            math.degrees(math.acos(np.clip(self.d.xmat[self.torso, 8], -1, 1))),
        )
        self.sway = max(
            self.sway,
            math.degrees(
                np.linalg.norm(self.d.qpos[self.sway_index : self.sway_index + 2])
            ),
        )
        vel = self.d.qvel[self.indices]
        self.filtered = 0.65 * self.filtered + 0.35 * (vel - self.vel) / 0.02
        self.vel = vel.copy()
        if self.fall_time is None:
            for i, acc in enumerate(np.linalg.norm(self.filtered, axis=1)):
                if self.d.eq_active[i] and self.game.seconds > self.ignore_until[i]:
                    self.peak_acc = max(self.peak_acc, float(acc))
                    # Resettable overload fuse on the retaining latch. Use
                    # filtered inertial load, not single impact spikes.
                    if not self.game.arrived:
                        self.overload[i] = (
                            self.overload[i] + 0.02
                            if acc * self.plan["masses"][i] > 72
                            else 0.0
                        )
                        if self.overload[i] >= 0.06:
                            self.d.eq_active[i] = 0
                            self.game.tell(
                                "strap_release",
                                case=i,
                                load_n=round(acc * self.plan["masses"][i], 2),
                            )
                            self.fall_time = self.game.seconds
                            break
                    if not self.game.arrived and acc > 4:
                        self.game.shake(i, float(acc - 4) ** 2 * 0.02)


class Tools:
    def __init__(self, trip):
        self._trip = trip
        self._crest = 5
        self.escape = False
        self.dodge = 0
        self._crossed = False
        self.cruise = self.speed = 0.91

    @property
    def done(self):
        return self._trip.game.over

    @property
    def station(self):
        return self._trip.leg

    @property
    def height(self):
        return round(
            max(1.34, 1.55 - 0.144 * (6 - int(sum(self._trip.d.eq_active)))), 2
        )

    @property
    def load_kg(self):
        return round(
            sum(
                m
                for m, tied in zip(self._trip.plan["masses"], self._trip.d.eq_active)
                if tied
            ),
            3,
        )

    def _camera(self, name="eyes"):
        t = self._trip
        if t.renderer is None:
            from env.look import View

            t.renderer = View(t.seed)
        t.renderer.data.time = t.d.time
        t.renderer.update(t.d.qpos, t.game.damage)
        return capture(t.renderer, name)

    def inspect(self):
        return self._camera("intake")

    def survey(self):
        """Idealized wrist map of the next obstacle only, with scanner alerts."""
        i = self.station
        plan = self._trip.plan
        crest, rises = plan["paths"][i]
        if i == 3:
            ladder = rises.index(min(rises))
            board = [[int(j != ladder), 0.0] for j in range(3)]
        else:
            board = [
                [
                    int(j in plan["hazards"].get(i, [])),
                    round(h * 100 / (1.32 if i == 4 else 1.55), 1),
                ]
                for j, h in enumerate(rises)
            ]
        return {
            "board": board,
            "crest": round(crest - 10 * i, 3),
            "center": plan["bends"][i],
            "bank_deg": round(math.degrees(plan["banks"][i]), 1),
            "rough_mm": [
                round(max(row) * 1000) if i == 1 else 0 for row in plan["gravel"]
            ],
        }

    def scan(self):
        t = self._trip
        frame = self._camera()
        if t.log:
            t.sample = frame
            t.record()
        return frame

    def observe(self):
        t = self._trip
        frame = self._camera()
        depth = frame["depth_m"]
        return {
            **frame,
            "terrain_deg": t.renderer.slopes(depth),
            "load_kg": self.load_kg,
            "station": self.station,
            "height_m": self.height,
            "damage_pct": list(t.game.damage),
            "seconds": round(t.game.seconds, 3),
            "score": t.game.score,
            "returned": t.game.station,
            "rain": t.rain,
            "trim_nm": t.d.ctrl[t.walker.trim : t.walker.trim + 2].round(3).tolist(),
            "exposure_s": round(t.exposure, 4),
            "likes": t.game.likes,
            "threat": [p.state for p in t.patrols],
            "shell_pct": round(t.game.shell, 2),
            "rack_rad": t.d.qpos[t.sway_index : t.sway_index + 2].copy(),
            "bridge_rad": round(float(t.deployment[0]), 3),
            "destination": DESTINATION,
            "done": self.done,
        }

    def load(self, single=False, *, open_gate=True):
        from env.dispatch import dispatch

        t = self._trip
        if self.done or t.d.eq_active[5] or self.station:
            return False
        t.use_hand = open_gate
        ok = dispatch(t, single)
        t.vel = t.d.qvel[t.indices].copy()
        # Approach the swing rail until it no longer obscures the ridge.
        if ok:
            self._follow([(0, 0), (1, 0)], 1.51, "enter")
            self.wait(0.52)
        return ok and not self.done

    def wait(self, seconds):
        for _ in range(round(50 * seconds)):
            if self.done:
                return
            self._trip.move("wait")

    def _follow(self, path, finish, action):
        t = self._trip
        d = t.d
        xs, ys = zip(*path)
        while not self.done and d.qpos[0] < finish:
            x, y = d.qpos[:2]
            crest = self._crest
            cap = self.speed if abs(x - crest) < 2.0 else self.cruise
            vx = min(cap, max(0.22, (STOPS[self.station] - x) * 0.9))
            vy = np.clip(1.7 * (np.interp(x + 0.56, xs, ys) - y), -0.62, 0.62)
            yaw = math.atan2(d.xmat[1, 3], d.xmat[1, 0])
            c, s = math.cos(yaw), math.sin(yaw)
            push = float(np.interp(x, [0.22, 0.62, 1.07, 1.43], [0, 1, 1, 0]))
            t.walker.push = push if t.use_hand else 0
            if action == "deploy_ladder":
                t.walker.push = 1.0
                vx = min(vx, 0.33)
            if t.patrols[0].state == "pursuit" and self.escape:
                vx = 1.2
                action = "evade"
            if t.patrols[0].state == "locked" and self.dodge:
                vx = -0.38
                vy = 0.61 * self.dodge
                action = "break_lock"
            t.move(
                "open_gate" if push else action,
                (vx * c + vy * s, vy * c - vx * s, np.clip(-2 * yaw, -0.5, 0.5)),
            )

    def cross(
        self,
        lane,
        scan,
        speed=0.91,
        cruise=0.91,
        balance=True,
        escape=True,
        deploy=True,
        dodge=0,
        offset=0.0,
    ):
        if self._crossed or lane not in range(3):
            raise ValueError("choose one lane for the next ridge")
        t = self._trip
        if not self.station and not t.d.eq_active[5]:
            raise ValueError("load before departure")
        # Coordinates are a request, never proof of reaching the obstacle.
        # Reject fabricated crests that could advance a leg before travel.
        data = self.survey()
        if scan != data or not all(math.isfinite(z) for z in [speed, cruise, offset]):
            raise ValueError("invalid or stale survey")
        x = self._crest = 10 * self.station + data["crest"]
        if not (0.4 <= speed <= 1.25 and 0.4 <= cruise <= 1.25):
            raise ValueError("speed outside walking envelope")
        self.speed, self.cruise = speed, cruise
        t.walker.balance = balance
        self.escape = escape
        if dodge not in (-1, 0, 1) or not abs(offset) <= 0.16:
            raise ValueError(
                "choose dodge -1, 0 or 1 and a continuous path offset within 16 cm"
            )
        self.dodge = dodge
        y = LANES[lane] + scan["center"] + offset
        if self.station == 1:
            # Keep a 10 cm lateral margin away from the central patrol.
            y += 0.10 * (1 - lane)
        start = STOPS[self.station] - 10
        t.game.tell(
            "route",
            station=self.station,
            lane=lane,
            survey=scan,
            offset_m=float(offset),
            dodge=dodge,
            speed=speed,
            cruise=cruise,
            balance=balance,
            load_kg=round(sum(t.plan["masses"][: 6 - self._trip.game.station]), 3),
        )
        if self.station == 3:
            bank = x - 1.36
            self._follow(
                [(start, 0), (bank - 1.18, y), (bank, y)], bank - 0.79, "align"
            )
            if deploy:
                self._follow([(bank - 1, y), (bank, y)], bank - 0.26, "deploy_ladder")
                t.walker.push = 0
                for _ in range(120):
                    if self.done or t.bridged:
                        break
                    t.move("deploy_ladder")
            if not t.bridged:
                t.game.happen("river_bypass")
                return
        self._follow(
            [
                (start + (1.45 if not self.station else 0.8), 0),
                (x - 1.75, y),
                (x + 1.75, y),
            ],
            x + 1.6,
            f"cross_{lane}",
        )
        if not self.done and self.station == 3 and not t.on_deck:
            t.game.happen("river_bypass")
        if not self.done and not self.station and not t.gate:
            t.game.happen("gate_bypass")
        if not self.done:
            self._crossed = True
            t.game.tell(
                "passed", station=self.station, y_m=round(float(t.d.qpos[1]), 3)
            )

    def dock(self):
        if not self._crossed:
            raise ValueError("cross before docking")
        t = self._trip
        stop = STOPS[self.station]
        self._follow(
            [(t.d.qpos[0], t.d.qpos[1]), (stop - 1.4, 0), (stop, 0)],
            stop - 0.13,
            "approach",
        )
        self.wait(0.9)
        if not self.done and self.station < 4:
            t.leg += 1
            self._crossed = False
            t.game.tell("waypoint", leg=t.leg)
            return
        if not self.done:
            t.game.happen(
                "dock",
                station=0,
                in_bay=t.in_bay(),
                distance_m=round(t.distance, 3),
                xy_m=t.d.qpos[:2].round(3).tolist(),
            )

    def confirm(self):
        t = self._trip
        self._reach = 0.0
        for j in range(61):
            if self.done or t.game.released:
                return
            self._reach = min(1, j / 45)
            t.move("confirm", reach=self._reach)

    def connect(self):
        t = self._trip
        if t.game.station != 6 or self.done:
            return
        for k in range(64):
            if self.done:
                return
            t.move("connect", reach=min(1, k / 45))

    def collect(self, early=False):
        t = self._trip
        g = t.game
        if self.done or not g.released:
            return False
        i = g.station
        parcel = g.parcel
        body = t.bodies[parcel]
        rail = t.d.ctrl[t.offset + 2 * parcel : t.offset + 2 + 2 * parcel]
        for k in range(290):
            if self.done or g.station != i:
                break
            if not t.d.eq_active[parcel]:
                rail[1] = max(-0.04, rail[1] - 0.009)
                t.move("settle")
                continue
            # Unload at rest. Raise the parcel clear, traverse, then lower to contact.
            if k < 80:
                rail[1] = max(-0.039, rail[1] - 0.002)
            if 25 <= k < 105:
                u = (k - 25) / 79
                rail[0] = 0.795 * u * u * (3 - 2 * u)
            if early and k == 110:
                t.d.eq_active[parcel] = 0
                t.game.tell("premature_release", case=parcel)
                continue
            if k >= 110:
                height = t.d.xpos[body, 2] - 0.585
                rail[1] += np.clip(0.084 * (height - 0.018), 0.0014, 0.01)
            t.move(
                "lower" if k >= 110 else "transfer",
                reach=max(0.0, getattr(self, "_reach", 0.0) - k / 17),
            )
        if self.done:
            return g.station != i
        if g.station == 6:
            return True
        if g.station != i:
            self._reach = 0.0
            for k in range(85):
                u = min(1, k / 53)
                t.d.ctrl[-1] = 0.32 * (i + u * u * (3 - 2 * u))
                rail[1] = max(0, rail[1] - 0.021)
                if rail[1] <= 0:
                    rail[0] = max(0, rail[0] - 0.023)
                t.move("retract")
                if not rail.any() and k >= 55:
                    break
        self._crossed = False
        if g.station == i and not self.done:
            g.happen("missed_pad", xyz_m=t.d.xpos[body].round(3).tolist())
        return g.station != i


def play(policy, seed, off=(), dt=0.002, record=True):
    LOGS.mkdir(parents=True, exist_ok=True)
    name = "-".join([policy.__name__, *sorted(off), str(seed)])
    if Path(name).name != name:
        raise ValueError("expected a simple trial name")
    with ExitStack() as stack:
        stream = None
        if record:
            stream = stack.enter_context(
                gzip.open(LOGS / (name + ".jsonl.gz"), "wt", compresslevel=1)
            )
        trip = Trip(seed, off, dt, stream)
        g = trip.game
        try:
            policy(Tools(trip))
            while trip.fall_time is not None and not g.over:
                trip.move("fall")
            if not g.over:
                g.happen(
                    "offline"
                    if g.station == 6
                    else "unconfirmed"
                    if g.arrived
                    else "abandoned",
                    reason="policy stopped without delivery",
                )
            if stream and len(g.events) > trip.written:
                trip.record()
        finally:
            if trip.renderer is not None:
                trip.renderer.close()
        return {
            "completed": g.completed,
            "timed_out": g.timed_out,
            "seconds": g.seconds,
            "source_score": g.score,
            "benchmark_score": round(
                sum(100 - dmg for dmg in g.damage[6 - g.station :]) / 6, 3
            ),
            "start": trip.start,
            "events": g.events,
            "notes": "order 5 v8.1",
            "metrics": {
                "distance_m": round(trip.distance, 3),
                "tilt_deg": round(trip.tilt, 3),
                "sway_deg": round(trip.sway, 3),
                "trim_nm": round(trip.trim_peak, 3),
                "peak_filtered_m_s2": round(trip.peak_acc, 3),
                "positive_j_m": round(trip.work / trip.distance, 3)
                if trip.distance
                else None,
                "mean_damage_pct": round(sum(g.damage) / 6, 4),
            },
        }
