"""One physics clock. A policy controls actuators, and rules read the measured state."""

import json
import os
from pathlib import Path

import mujoco as mj

from .drive import Robot
from .hardware import DECK, ROOT, TRAVEL


class End(Exception):
    """The last step was integrated and its terminal event was saved."""


def variant():
    return json.loads((ROOT / "env/variant.json").read_text())["model"]


class Simulation:
    def __init__(self, key, seed, game, config, stage):
        self.key = key
        self.seed = seed
        self.game = game
        self.cfg = config
        self.m = stage.build()
        self.d = mj.MjData(self.m)
        self.robot = Robot(key, self.m, self.d, self.cfg["base"])
        self.left, self.right = self.robot.sides
        self.fingers = set(self.robot.tip_ids)
        finger_bodies = {int(self.m.geom_bodyid[i]) for i in self.fingers}
        self.fingers.update(
            i
            for i in range(self.m.ngeom)
            if self.m.geom_bodyid[i] in finger_bodies and self.m.geom_contype[i]
        )
        self.in_transit = None
        self.views = (
            {"wrist": "d405_rgb", "overview": "d435i_camera_rgb"}
            if key == "stretch"
            else {"wrist": "tool_rgb", "overview": "station_rgb"}
        )
        self._phase = "Start"
        self._plan = "policy"
        self._camera = None
        self.recorder = None
        self.rail = self.m.geom("rail").id
        self.button = self.m.geom("cap").id
        self.drawer = self.d.joint("drawer").qpos
        self.plunger = self.d.joint("plunger").qpos
        self.caught = False
        self.opened = False
        self.pressed = False
        self.debug = bool(os.environ.get("SHOW_MOVES"))
        self.nq = int(self.m.jnt_qposadr[self.m.joint("drawer").id])
        self.nv = int(self.m.jnt_dofadr[self.m.joint("drawer").id])

    def begin(self, plan, off):
        self.game.tell("reset", layout=self.cfg, robot=self.key)
        self._plan = plan
        folder = os.getenv("TRIAL_RECORDINGS", str(ROOT / "recordings"))
        if folder:
            from .tape import Recorder

            self.recorder = Recorder(self, Path(folder), plan, off)
            self.recorder.sample(self, "Start")

    def close(self):
        if self._camera:
            self._camera.close()
            self._camera = None
        if self.recorder:
            self.recorder.finish(self)
            self.recorder = None

    def step(self, ctrl, phase="Policy"):
        g = self.game
        if g.over:
            raise End
        self._phase = phase
        self.d.ctrl[:] = ctrl
        mj.mj_step(self.m, self.d, nstep=5)
        g.ticks += 1
        # A stroke can only be registered with contact, not from a policy command.
        finger_contacts = set()
        pairs = self.d.contact.geom
        for a, b in pairs:
            if a in self.fingers:
                finger_contacts.add(b)
            elif b in self.fingers:
                finger_contacts.add(a)
        self.caught |= self.rail in finger_contacts and self.drawer[0] < 0.04
        if (
            self.caught
            and not self.opened
            and self.drawer[0] > 0.10
            and self.rail in finger_contacts
        ):
            g.tell("pull", stroke=round(float(self.drawer[0]), 5))
            self.opened = True
        if self.plunger[0] < 0.009:
            self.pressed = False
        stroke = self.button in finger_contacts and self.plunger[0] > 0.016 and not self.pressed
        if stroke:
            self.pressed = True
            g.tell("press", stroke=round(float(self.plunger[0]), 5))
        self.observe(pairs, finger_contacts, stroke)
        if not g.over and g.ticks >= g.limit:
            g.end("timeout")
        if self.recorder and (g.ticks % 5 == 0 or g.over):
            self.recorder.sample(self, phase)
        if g.over:
            raise End

    def result(self):
        g = self.game
        return dict(
            completed=g.completed,
            timed_out=g.timed_out,
            seconds=g.ticks / 100,
            source_score=g.score,
            benchmark_score=g.benchmark,
            start=self.cfg,
            events=g.events,
            notes=g.reason,
        )

    def sensors(self, rgb=False, view="wrist"):
        if view not in self.views:
            raise ValueError("Use wrist or overview")
        data = dict(
            t=self.game.ticks / 100,
            score=self.game.score,
            joints=self.d.qpos[: self.nq].copy(),
            velocity=self.d.qvel[: self.nv].copy(),
            controls=self.d.ctrl.copy(),
            hud=self.hud(),
        )
        if rgb:
            if self._camera is None:
                from .camera import Camera

                self._camera = Camera(self)
            data["rgb"] = self._camera.capture(self, view)
        return data


class Controller:
    """The reference plans have access to state. Other policies use Player."""

    def __init__(self, sim):
        self.s = sim
        self.r = sim.robot
        self.g = sim.game
        self.key = sim.key

    def require(self, test, reason, **evidence):
        if not test:
            self.g.tell("fault", name=reason, **evidence)
            self.g.end(reason)
            raise End

    def move(self, phase, x=None, y=None, z=None, *, grip=None, seconds=None):
        old = self.r.xyz
        pos = tuple(old[i] if x is None else x for i, x in enumerate((x, y, z)))
        self.r.move(self.s.step, phase, pos, grip, seconds)
        if self.s.debug:
            print(
                f"{self.g.ticks * 0.01:6.2f}",
                phase,
                "target",
                self.r.xyz.round(4),
                "tips",
                self.r.center().round(4),
                self.g.score,
                flush=True,
            )

    def pull(self, x):
        self.r.ready(self.s.step)
        self.move("Drawer approach", x, -0.561, TRAVEL, grip=self.r.grip_hook)
        self.move("Hook the rail", z=0.754)
        self.move("Open the drawer", y=-0.401, seconds=2.1)
        self.move("Clear the rail", y=-0.418, z=TRAVEL)
        self.require(self.s.opened, "drawer_closed", travel=float(self.s.drawer[0]))

    def push(self, x):
        z = {"stretch": 0.729, "panda": 0.744, "xarm": 0.740}[self.key]
        self.move(
            "Line up the feed",
            x,
            -0.324 if self.key == "stretch" else -0.345,
            TRAVEL,
            grip=self.r.grip_hook,
        )
        self.move("Contact the rim", z=z)
        self.move(
            "Push into the furnace", y=-0.538 if self.key == "stretch" else -0.534, seconds=2.6
        )
        self.move("Release the rim", y=-0.48)
        self.move("Clear the furnace", z=TRAVEL)

    def press(self, xy):
        self.move("Approach the press", *xy, TRAVEL, grip=self.r.grip_hook)
        self.move("Center the fingers", z=0.805)
        self.move(
            "Press", z={"stretch": 0.753, "panda": 0.763, "xarm": 0.774}[self.key], seconds=1.15
        )
        self.move("Release the press", z=TRAVEL)

    def transfer(self, name, destination, target, base=DECK, *, offset=0.0):
        """Free contact pickup, carry, release. Targets never assign item poses."""
        r, s = self.r, self.s
        x, y, z = map(float, s.at(name))
        label = f"{name} to {destination}"
        self.move(label + " • approach", x, y, TRAVEL, grip=r.grip_open)
        dz = {"stretch": -0.004, "panda": 0.001, "xarm": 0.001}[self.key] + offset
        self.move(label + " • reach", z=z + dz)
        self.move(
            label + " • grip", grip=r.grip_hold, seconds=0.99 if self.key == "xarm" else 0.61
        )
        self.move(label + " • lift", z=TRAVEL)
        self.require(
            s.holding(name) and s.at(name)[2] > 0.813,
            "missed_grasp",
            item=name,
            position=s.at(name).round(5).tolist(),
        )
        self.g.tell(
            "lift",
            item=name,
            destination=destination,
            position=[round(v, 5) for v in (x, y, z)],
        )
        s.in_transit = name
        self.move(label + " • carry", target[0], target[1], TRAVEL)
        s.in_transit = None
        drop = base + s.half_height(name) + dz + (0.005 if self.key == "stretch" else 0.006)
        self.move(label + " • lower", z=drop, seconds=2.03 if self.key == "stretch" else None)
        self.move(
            label + " • release", grip=r.grip_open, seconds=0.97 if self.key == "xarm" else 0.63
        )
        self.move(label + " • clear", z=TRAVEL)
        self.g.tell(
            "placed", item=name, destination=destination, position=s.at(name).round(5).tolist()
        )
        if s.debug:
            print("  placed", name, s.at(name), s.contact_names(name), flush=True)
