"""Physical workcell. One 400 Hz clock drives motion, detectors and inventory."""

from itertools import repeat
from math import isfinite

import mujoco as mj
import numpy as np

from env.allegro import CLOSE, OPEN, Fingers
from env.detect import Lot, Switch
from env.layout import BUTTON, SCALE, SLOTS
from env.motion import interpolate, solve
from env.rules import HZ, LIMIT, Game
from env.scene import build


class Stop(Exception):
    pass


class Sim:
    def __init__(self, cfg, off=()):
        self.cfg = cfg
        self.game = Game(cfg["preload"], cfg["crops"], off)
        m = self.m = build(cfg)
        d = self.d = mj.MjData(m)
        self.ref = solve(m, (0.37, 0, 0.23))
        d.qpos[:7] = self.ref
        d.qpos[7:23] = OPEN
        self.joints = OPEN.copy()
        self.grip = 255
        self.poses = {}
        self.gain = m.actuator_gainprm[:7, 0]
        self.key = Switch()
        self.lots = [Lot() for _ in SLOTS]
        self.fingers = Fingers(m)
        self.pad = m.geom("scale").id
        self.cap = m.geom("cap").id
        self.index = {m.geom("lot" + str(i)).id: i for i in range(5)}
        self.frames = []
        self.evidence = []
        self.denied = set()
        self.renderer = None
        self.speed = 0.0
        self.peak = 0.0
        mj.mj_step1(m, d)
        for _ in range(120):
            self.step(self.ref)
        self.start = d.qpos.round(5).tolist()
        self.save("ready")

    def step(self, ref):
        self.d.ctrl[:7] = ref + self.d.qfrc_bias[:7] / self.gain
        target = OPEN if self.grip else CLOSE
        self.joints += np.clip(target - self.joints, -0.006, 0.006)
        self.d.ctrl[7:] = self.joints
        # Complete integration and then refresh contacts and kinematics at the
        # exact pose detectors see. The split step supports implicitfast.
        mj.mj_step2(self.m, self.d)
        mj.mj_step1(self.m, self.d)

    def save(self, action):
        g, d = self.game, self.d
        self.frames.append(
            (
                g.tick,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                action,
                g.wheat,
                g.corn,
                g.queued,
                d.contact.geom.copy(),
                sorted(g.admitted),
            )
        )

    def detect(self):
        m, d, g = self.m, self.d, self.game
        touch = {}
        finger = False
        for a, b in d.contact.geom:
            if a in self.index:
                touch.setdefault(self.index[a], set()).add(b)
            if b in self.index:
                touch.setdefault(self.index[b], set()).add(a)
            if a == self.cap or b == self.cap:
                finger |= m.geom_bodyid[b if a == self.cap else a] in self.fingers.all
        depth = d.qpos[23]
        self.peak = max(self.peak, depth)
        pressed = self.key.update(depth, finger)
        if finger or self.key.down:
            self.evidence.append(
                (g.tick, -1, 0, 0, 0, self.key.down, depth, 0, 0, 0, 0)
            )
        if pressed and d.joint("latch").qpos[0] >= 0.11:
            g.log("button", down_ticks=self.key.down, travel_mm=round(depth * 1000, 2))
            g.press()
        for i, lot in enumerate(self.lots):
            if g.end or i in g.admitted:
                continue
            others = touch.get(i, ())
            fingers = self.fingers.all.intersection(m.geom_bodyid[j] for j in others)
            z = d.qpos[26 + 7 * i]
            on = self.pad in others and d.joint("shutter").qpos[0] >= 0.11
            centered = still = False
            if on:
                x, y = d.qpos[24 + 7 * i : 26 + 7 * i]
                centered = abs(x - SCALE[0]) < 0.035 and abs(y - SCALE[1]) < 0.032
                v = d.qvel[24 + 6 * i : 30 + 6 * i]
                still = v[:3] @ v[:3] < 0.0004 and v[3:] @ v[3:] < 0.09
            was = lot.lifted
            released, held = lot.update(
                self.fingers.grips(fingers), z, centered, on, still, not fingers
            )
            if lot.air or lot.touch:
                self.evidence.append(
                    (
                        g.tick,
                        i,
                        lot.air,
                        lot.touch,
                        lot.rest,
                        0,
                        z,
                        x - SCALE[0] if on else 0,
                        y - SCALE[1] if on else 0,
                        (v[:3] @ v[:3]) ** 0.5 if on else 0,
                        (v[3:] @ v[3:]) ** 0.5 if on else 0,
                    )
                )
            if lot.lifted and not was:
                g.log("lift", slot=i, air_ticks=lot.air)
            if held and i not in self.denied:
                self.denied.add(i)
                g.log("held_on_scale", slot=i)
            if (released or held) and g.receive(i, released):
                # Silo intake consumes a lot. Park its free body below the bench.
                d.qpos[24 + 7 * i : 31 + 7 * i] = [
                    0.15 + 0.09 * i,
                    0,
                    -0.37,
                    1,
                    0,
                    0,
                    0,
                ]
                d.qvel[24 + 6 * i : 30 + 6 * i] = 0
                mj.mj_step1(m, d)

    def advance(self, refs, label):
        g = self.game
        for q in refs:
            self.step(q)
            g.tick += 1
            self.speed = max(self.speed, float(abs(self.d.qvel[:7]).max()))
            self.detect()
            if g.tick >= LIMIT:
                g.finish("watchdog")
            if g.tick % 20 == 0 or g.end:
                self.save(label)
            if g.end:
                raise Stop

    def wait(self, seconds, label):
        steps = min(round(HZ * seconds), LIMIT - self.game.tick)
        self.advance(repeat(self.ref, steps), label)

    def move(self, xy, z, seconds, label, settle=0.12):
        key = (*xy, z)
        if key not in self.poses:
            self.poses[key] = solve(self.m, key)
        goal = self.poses[key]
        self.advance(interpolate(self.ref, goal, seconds), label)
        self.ref = goal
        self.wait(settle, label)


class Tools:
    def __init__(self, sim):
        self._s = sim

    def picture(self, view="station"):
        if view not in ("station", "wrist"):
            raise ValueError(view)
        s = self._s
        if s.renderer is None:
            s.renderer = mj.Renderer(s.m, height=360, width=640, max_geom=2200)
        from env.mill import status

        status(s.m, *self.display())
        s.renderer.update_scene(s.d, camera=view)
        from env.optics import render

        return render(s.renderer, samples=4)

    def labels(self):
        """Printed crop codes in slot order, as on the five tins at reset."""
        return self._s.cfg["crops"]

    def display(self):
        g = self._s.game
        return g.wheat, g.corn, g.queued

    def take(self, slot):
        if type(slot) is not int or not 0 <= slot < len(SLOTS):
            raise ValueError(slot)
        s = self._s
        from env.guards import prepare

        if not s.game.admitted:
            prepare(s)
        xy = SLOTS[slot]
        s.grip = 255
        s.move(xy, 0.195, 0.84, "approach")
        s.move(xy, 0.032, 0.67, "lower", 0.39)
        s.grip = 0
        s.wait(0.39, "grasp")
        s.move(xy, 0.195, 0.76, "lift")

    def place(self, release=True):
        s = self._s
        s.move(SCALE, 0.195, 1.1, "carry")
        s.move(SCALE, 0.060 if not release else 0.076, 0.67, "weigh", 0.42)
        if release:
            s.grip = 255
            s.wait(0.36, "release")
        else:
            s.wait(0.36, "hold")
        s.move(SCALE, 0.195, 0.68, "withdraw")

    def press(self, hold=0.22):
        hold = _duration(hold)
        s = self._s
        s.grip = 0
        s.move(BUTTON, 0.195, 0.73, "reach")
        s.move(BUTTON, 0.055, 0.72, "press", hold + 0.21)
        s.move(BUTTON, 0.195, 0.66, "reset")

    def wait(self, seconds):
        self._s.wait(_duration(seconds), "idle")


def _duration(seconds):
    if not isinstance(seconds, (float, int)) or seconds < 0:
        raise ValueError("Duration must be a nonnegative number of seconds")
    if isinstance(seconds, float) and not isfinite(seconds):
        raise ValueError("Duration must be finite")
    return min(seconds, LIMIT / HZ)
