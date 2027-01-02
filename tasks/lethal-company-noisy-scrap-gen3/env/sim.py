"""CPU dynamics. Actuator targets are the only writes after reset."""

import math
import gzip
import json

from env.detect import Held, resting, aboard, PushButton
import numpy as np
import mujoco as mj
from env.scene import SLOTS, LEVER, REACH
from env.arm import build, stroke, lever_path
from env.appearance import show_status

DT = 0.02
FAR = -4.6
SPEED = 0.8


class Simulation:
    def __init__(self, spec, game):
        self.pickups, self.loud = spec["pickups"], spec["loud"]
        self.m, self.d, self.ik = build(spec)
        self.n = self.ik.n
        self.lower = stroke(self.ik, 0, round(0.60 / DT))
        self.raise_load = stroke(self.ik, 0, round(0.70 / DT))[::-1]
        self.release = stroke(self.ik, 0.008, math.ceil(0.65 / DT))
        # The button needs less stroke than a grasp. Avoid the plunger limit.
        self.button_stroke = stroke(self.ik, 0.006, round(0.60 / DT))
        self.approach, self.sweep = lever_path(self.ik)
        self.game = game
        self.start = dict(spec, qpos=self.d.qpos.round(6).tolist())
        self.rattle = False
        self.last_sound = None
        self.waypoint = 1
        self.settled = [Held(0.25) for _ in self.pickups]
        self.lifted = [Held(0.04, 0.04) for _ in self.pickups]
        self.cargo = [self.d.joint(f"cargo{i}") for i in range(5)]
        self.geom = {self.m.geom(f"scrap{i}").id: i for i in range(5)}
        self.deck = self.m.geom("bay").id
        self.patrol = self.m.geom("patrol").id
        self.guard_body = self.m.geom_bodyid[self.patrol]
        self.fingers = {
            self.m.body(name).id for name in ("left_finger", "right_finger")
        }
        self.robot = self.m.body("base").id
        self.button = PushButton()
        self.close_at = None
        self.pad = self.m.geom("pushpad").id
        self.push_dwell = Held(0.030)
        self.lever_knob = self.m.geom("knob").id
        self.plunger = self.d.joint("plunger").qpos
        self.hatch = self.d.joint("hatch").qpos
        self.lever = self.d.joint("lever").qpos
        self.door_ctrl = self.d.actuator("door_drive").ctrl
        self.record = None
        self.next_event = 0
        self.action = "reset"
        self.renderer = None
        self.physics_steps = 0
        self.physics_dt = self.m.opt.timestep
        self.substeps = round(DT / self.physics_dt)

    def record_to(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.record = gzip.open(path, "xt", compresslevel=2)
        self.write_frame()

    def write_frame(self):
        d = self.d
        events = self.game.events[self.next_event :]
        for event in events:
            if event["event"] in (
                "drive",
                "grasp",
                "place",
                "press_attempt",
                "push_attempt",
                "wait",
            ):
                self.action = event["event"]
        row = dict(
            t=self.game.seconds,
            action=self.action,
            q=d.qpos.tolist(),
            v=d.qvel.tolist(),
            u=d.ctrl.tolist(),
            contacts=d.contact.geom.tolist(),
            score=self.game.score,
            cargo=len(self.game.aboard),
            benchmark=self.game.benchmark,
            rattle=self.rattle,
            sealed=self.game.sealed,
            held=[i for i, state in enumerate(self.lifted) if state.on],
            events=events,
        )
        self.next_event = len(self.game.events)
        self.record.write(
            json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
        )

    def close(self):
        if self.record:
            self.record.close()
        if self.renderer:
            self.renderer.close()

    def picture(self, camera="shoulder"):
        if self.renderer is None:
            self.renderer = mj.Renderer(
                self.m, height=360, width=640, max_geom=self.m.ngeom + 64
            )
        show_status(self.m, len(self.game.aboard), self.game.score, self.game.sealed)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render()

    def cue(self):
        """One audible 100 ms click at 8 kHz when a carried mechanism rattles."""
        t = np.arange(800) / 8000.0
        if self.rattle:
            return (np.exp(-90 * t) * np.sin(2 * np.pi * 1430 * t)).astype("float32")
        return np.zeros(800, dtype="float32")

    def _guard(self):
        pos = np.array([self.d.joint("guard_" + axis).qpos[0] for axis in "xy"])
        sound = self.cargo[self.loud].qpos[:2] if self.rattle else None
        if self.game.heard(pos, sound):
            if self.last_sound is None:
                self.game.tell(
                    "heard",
                    patrol=pos.round(3).tolist(),
                    source=sound.round(3).tolist(),
                )
            self.last_sound = sound.copy()
        if self.last_sound is not None:
            delta = self.last_sound - pos
            speed = 1.9
            if np.linalg.norm(delta) < 0.04:
                self.last_sound = None
        else:
            delta = np.array([-0.8, 0.22 * self.waypoint]) - pos
            speed = 0.32
            if np.linalg.norm(delta) < 0.025:
                self.waypoint *= -1
        self.d.ctrl[-2:] = delta * min(6.0, speed / max(0.001, np.linalg.norm(delta)))

        if self.close_at is not None:
            u = min(1.0, (self.game.seconds - self.close_at) / 1.6)
            self.door_ctrl[0] = 2.15 * u * u * (3 - 2 * u)

    def _touches(self, geom):
        ids = self.m.geom_bodyid
        return {
            int(ids[b if a == geom else a])
            for a, b in self.d.contact.geom
            if geom in (a, b)
        } & self.fingers

    def _door(self):
        """Only enable the lever while the real shutter is closed."""
        game = self.game
        if self.close_at is None:
            depth = float(self.plunger[0])
            finger = depth >= 0.008 and bool(self._touches(self.pad))
            event = self.button.sample(
                game.seconds,
                depth,
                finger,
                game.full and aboard(self.d.qpos),
            )
            if event:
                game.tell(event, depth=round(depth, 5))
                if event == "pressed":
                    self.close_at = game.seconds
        else:
            closed = bool(self.hatch[0] >= 2.145)
            if closed != game.sealed:
                game.sealed = closed
                game.tell(
                    "closed" if closed else "reopened",
                    travel=round(float(self.hatch[0]), 5),
                )

    def _observe(self):
        d, game = self.d, self.game
        game.seconds = round(d.time, 6)
        fingers = [set() for _ in self.cargo]
        on_deck = set()
        hit = None
        pushing = False
        bodies = self.m.geom_bodyid
        contacts = d.contact
        for index, (a, b) in enumerate(contacts.geom):
            if self.lever_knob in (a, b):
                # MuJoCo's normal points from geom a to b. Require a finger
                # against the back of the bar, not a tap on its top surface.
                other = b if a == self.lever_knob else a
                nx = contacts[index].frame[0] * (-1 if a == self.lever_knob else 1)
                if bodies[other] in self.fingers and nx >= 0.70:
                    pushing = True
            if bodies[a] == self.guard_body or bodies[b] == self.guard_body:
                part, other = (a, b) if bodies[a] == self.guard_body else (b, a)
                if hit is None and self.m.body_rootid[bodies[other]] == self.robot:
                    hit = [int(part), int(other)]
            if b in self.geom:
                a, b = b, a
            if a in self.geom:
                i = self.geom[a]
                if b == self.deck:
                    on_deck.add(i)
                if bodies[b] in self.fingers:
                    fingers[i].add(bodies[b])
        for i, obj in enumerate(self.cargo):
            grasp = len(fingers[i]) == 2 and obj.qpos[2] > 0.84
            if self.lifted[i].step(game.seconds, grasp) == "began":
                game.tell("lifted", item=i, z=round(float(obj.qpos[2]), 3))
            supported = (
                i in on_deck
                and abs(obj.qpos[0] - REACH) < 0.13
                and abs(obj.qpos[1] - 3.60) < 0.56
            )
            stable = resting(
                supported,
                fingers[i],
                math.hypot(*obj.qvel[:3]),
                math.hypot(*obj.qvel[3:]),
            )
            if self.settled[i].step(game.seconds, stable):
                game.cargo(i, self.settled[i].on)
        if self.rattle != self.lifted[self.loud].on:
            self.rattle = self.lifted[self.loud].on
            game.tell("rattle_on" if self.rattle else "rattle_off")
        if hit is not None:
            game.tell("patrol_contact", geoms=hit)
        self._door()
        pushed = (
            self.push_dwell.step(game.seconds, pushing and self.lever[0] >= 0.425)
            == "began"
        )
        if pushed:
            game.tell("push", angle_rad=round(float(self.lever[0]), 5))
        game.step(
            game.seconds,
            contact=hit is not None,
            pushed=pushed,
            robot_aboard=aboard(d.qpos),
        )

    def advance(self, n):
        for _ in range(n):
            if self.game.over:
                break
            self._guard()
            # Hold controller targets for 20 ms, but never skip an intervening contact.
            for _ in range(self.substeps):
                mj.mj_step(self.m, self.d)
                self.physics_steps += 1
                expected = self.physics_steps * self.physics_dt
                if (
                    abs(self.d.time - expected) > 1e-5
                    or not np.isfinite(self.d.qpos).all()
                ):
                    raise ArithmeticError("invalid physics state")
                # mj_step integrates qpos after computing contacts. Match contacts and
                # camera transforms to the state being scored and recorded.
                mj.mj_fwdPosition(self.m, self.d)
                self._observe()
                if self.game.over:
                    break
            if self.record and (
                self.physics_steps % (2 * self.substeps) == 0 or self.game.over
            ):
                self.write_frame()

    def move(self, axis, target, duration, settle):
        if self.game.over:
            return
        old = self.d.ctrl[axis]
        steps = max(1, math.ceil(duration / DT))
        for k in range(steps):
            if self.game.over:
                return
            self.d.ctrl[axis] = old + (target - old) * (k + 1) / steps
            self.advance(1)
        self.advance(round(settle / DT))

    def drive(self, x, y):
        if self.game.over:
            return
        self.game.tell("drive", x=x, y=y)
        for axis, goal in ((self.n + 1, x), (self.n + 2, y)):
            distance = abs(goal - self.d.ctrl[axis])
            if distance > 1e-6:
                self.move(axis, goal, distance / SPEED, 0.85)

    def follow(self, path, settle):
        for target in path[1:]:
            if self.game.over:
                return
            self.d.ctrl[: self.n] = target
            self.advance(1)
        self.advance(round(settle / DT))

    def pick(self):
        if self.game.over:
            return
        self.game.tell("grasp")
        self.follow(self.lower, 0.28)
        self.move(self.n, 0, 0.24, 0.2)
        self.follow(self.raise_load, 0.28)

    def place(self):
        if self.game.over:
            return
        self.game.tell("place")
        self.follow(self.release, 0.32)
        self.move(self.n, 255, 0.25, 0.32)
        self.follow(self.release[::-1], 0.28)

    def deliver(self, i, detour):
        if detour:
            self.drive(FAR, self.pickups[i])
            self.drive(FAR, SLOTS[i])
        self.drive(0, SLOTS[i])
        self.place()

    def press(self):
        if self.game.over:
            return
        self.game.tell("press_attempt")
        self.follow(self.button_stroke, 0.18)
        self.follow(self.button_stroke[::-1], 0.2)

    def push(self):
        if self.game.over:
            return
        self.game.tell("push_attempt")
        self.follow(self.approach, 0.08)
        self.follow(self.sweep, 0.28)
        # A miss leaves the robot free to align and try again.
        if not self.game.over:
            self.follow(self.sweep[::-1], 0.10)
            self.follow(self.approach[::-1], 0.18)

    def depart(self):
        self.drive(0, LEVER)
        self.push()

    def wait(self):
        while not self.game.over:
            self.advance(50)


class Tools:
    """Agent-facing API. No layout or detector fields in the observations."""

    def __init__(self, simulation):
        self._sim = simulation

    def observe(self, direction="outbound"):
        """Read the three robot cameras at the same instant, without advancing time."""
        if direction not in ("outbound", "inbound", "west", "east"):
            raise ValueError("unknown head camera direction")
        sim = self._sim
        return dict(
            rgb=sim.picture(),
            head_rgb=sim.picture("head_" + direction),
            wrist_rgb=sim.picture("wrist"),
            audio=sim.cue(),
            seconds_left=max(0.0, sim.game.time_limit - sim.game.seconds),
            cargo=len(sim.game.aboard),
            value=sim.game.score,
            door_closed=sim.game.sealed,
            xy=sim.d.qpos[:2].copy(),
            done=sim.game.over,
        )

    def drive(self, x, y):
        if not (-4.85 <= x <= 0.3 and -4.7 <= y <= 4.7):
            raise ValueError("target outside yard")
        self._sim.drive(x, y)

    def grasp(self):
        self._sim.pick()

    def place(self):
        self._sim.place()

    def press(self):
        self._sim.press()

    def push(self):
        self._sim.push()

    def wait(self, seconds):
        if not 0 < seconds <= 300:
            raise ValueError("wait must be in (0, 300] seconds")
        self._sim.advance(math.ceil(seconds / DT))
