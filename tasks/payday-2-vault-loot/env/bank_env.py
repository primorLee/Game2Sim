"""Synchronous policy interface and independent 20 Hz review log."""

import numpy as np

from env.detectors import Detectors
from env.fixtures import BAGS
from env.layout import layout_for
from env.recording import revision
from env.robot import CONTROL_S, JOINTS
from env.routes import Tools
from env.rules import Game
from env.skills import ZERO, Command

ONBOARD = {"robot_head": (640, 360), "robot_wrist": (640, 360)}
CAMERAS = {"overview": (1280, 720), **ONBOARD}


class BankEnv:
    def __init__(self, seed, rules_off=(), render=False, dt=0.005, *, overview=True):
        """With render=True, set overview=False to create only the two mounted cameras."""
        from env.isaac.app import launch

        launch(render)
        from env.isaac.security import JOINTS as WATCH_JOINTS
        from env.isaac.sim import World

        self._layout = layout_for(seed)
        cameras = CAMERAS if overview else ONBOARD
        self._world = w = World(self._layout, cameras if render else None, dt=dt)
        self._game = Game(rules_off)
        self._detectors = Detectors(self._layout, self._game)
        self._watch_names = WATCH_JOINTS
        self.tools = Tools(self._layout)
        self._command = Command(self.tools.q, ZERO, "idle")
        self._q = w.robot.state()
        self._start = {
            "layout": self._layout,
            "bodies": w.poses.round(3).tolist(),
            "q": self._q.round(3).tolist(),
            "security": w.watch.round(3).tolist(),
        }
        self._game.tell("started", revision=revision(), off=sorted(rules_off))
        self._frames, self._ticks = [], 0
        self._snapshot()

    @property
    def over(self):
        return self._game.over

    def hud(self):
        g = self._game
        return {
            "clock": g.seconds,
            "deadline": None if "deadline" in g.off else g.number["time_limit"],
            "detection": round(g.meter, 4),
            "opened": g.opened,
            "bags": len(g.secured),
            "score": g.source_score,
            "benchmark": g.benchmark_score,
            "ended": g.over,
            "reason": g.loss_reason,
        }

    def observe(self, render=False):
        """No layout, objects, schedule, segmentation, grip state or forces."""
        obs = {"hud": self.hud(), "q": self._q.tolist(), "dq": self._world.robot.speeds().tolist()}
        if render:
            if not self._world.cameras:
                raise RuntimeError("construct BankEnv with render=True for RGB")
            self._world.bank.update(self.hud())
            obs["rgb"] = self._world.pictures(frames=32 if self._ticks == 0 else 8)
        return obs

    def step(self, q, dq=ZERO):
        """One 10 ms setpoint in env.robot.JOINTS order, metres and radians."""
        if len(q) != len(JOINTS) or len(dq) != len(JOINTS) or not np.isfinite([q, dq]).all():
            raise ValueError("expected twelve finite positions and velocities")
        self._advance(Command(tuple(q), tuple(dq), "joint_control"))
        return self.observe()

    def _advance(self, cmd):
        if self.over:
            return
        w, g = self._world, self._game
        if cmd.action != self._command.action:
            g.tell("skill", action=cmd.action)
        self._command = cmd
        w.robot.drive(cmd.q, cmd.dq)
        w.security.drive(g.seconds + CONTROL_S, g.opened)
        w.step(self._detectors.step)
        self._q = w.robot.state()
        self._ticks += 1
        if self._ticks % 5 == 0 or self.over:
            self._snapshot()

    def _snapshot(self):
        w, g, d = self._world, self._game, self._detectors
        if self._frames and self._frames[-1]["t"] == g.seconds:
            return
        self._frames.append(
            {
                "t": g.seconds,
                "q": self._q.round(6).tolist(),
                "dq": w.robot.speeds().round(6).tolist(),
                "security": w.watch.round(6).tolist(),
                "grip": w.robot.grip().row().round(7).tolist(),
                "bodies": w.poses.round(6).tolist(),
                "fingers": w.forces.astype(float).round(3).tolist(),
                "contacts": w.net.astype(float).round(3).tolist(),
                "bilateral_contact": [
                    name for name, pad in zip((*BAGS, "vault_lever"), w.forces) if min(pad) > 1.0
                ],
                "guard_contact": round(w.bump, 3),
                "lever": round(d.angle, 3),
                "vision": list(map(bool, d.seen)),
                "action": self._command.action,
                "target": [round(float(v), 6) for v in self._command.q],
                "hud": self.hud(),
            }
        )

    def run(self, commands=None):
        """Run a skill to completion, or hold the last command until termination."""
        if commands is None:
            if "deadline" in self._game.off:
                raise ValueError("an unbounded idle requires a deadline, or use a finite wait")
            while not self.over:
                self._advance(Command(self._command.q, ZERO, "idle"))
        else:
            for cmd in commands:
                self._advance(cmd)
                if self.over:
                    break

    def record(self, plan, seed):
        self._snapshot()
        g = self._game
        reason = g.loss_reason or ("completed" if g.completed else "timed_out" if g.timed_out else "plan returned")
        report = {
            "completed": g.completed,
            "timed_out": g.timed_out,
            "seconds": g.seconds,
            "source_score": g.source_score,
            "benchmark_score": g.benchmark_score,
            "start": self._start,
            "events": g.events,
            "notes": reason,
        }
        return {
            "format": 1,
            "seed": seed,
            "plan": plan,
            "physics_dt": self._world.dt,
            "control_dt": CONTROL_S,
            "joints": JOINTS,
            "security_joints": self._watch_names,
            "objects": (*BAGS, "vault_lever"),
            "report": report,
            "frames": self._frames,
        }
