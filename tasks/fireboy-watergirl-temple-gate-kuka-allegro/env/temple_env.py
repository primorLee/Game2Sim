"""Two synchronous 100 Hz drives. The policy interface exposes encoders, RGB and scoreboard only."""

import numpy as np

from env.allegro import DIGITS, digits_of
from env.cameras import calibration
from env.detectors import Detectors
from env.fixtures import BODIES
from env.layout import build
from env.recording import revision
from env.robot import CONTROL_S, JOINTS
from env.rules import BASINS, GEMS, ROBOTS, Game
from env.skills import ZERO, Command, KukaAllegro

CAMERAS = {
    "overview": (1280, 720),
    **{f"{r}_{k}": (640, 360) for r in ("fire", "water") for k in ("head", "wrist")},
}


class TempleEnv:
    def __init__(self, seed, rules_off=(), render=False, dt=0.005):
        from env.isaac.app import launch

        launch(render)
        from env.isaac.sim import World

        layout = build(seed)
        self.survey = layout
        self._world = World(layout, CAMERAS if render else None, dt=dt)
        self._game = Game(rules_off)
        self._detectors = Detectors(layout, self._game)
        self._joints = np.array([r.state() for r in self._world.robots])
        self.arms = [
            KukaAllegro(layout, i, lambda i=i: self._joints[i]) for i in range(2)
        ]
        self._commands = [Command(r.q, ZERO, "idle") for r in self.arms]
        self._start = {
            "layout": layout,
            "bodies": self._world.poses.round(4).tolist(),
            "joints": self._joints.round(4).tolist(),
        }
        self._game.tell("round_started", revision=revision(), off=sorted(rules_off))
        self._frames = []
        self._ticks = 0
        self._monitor = None
        self._warm_camera = False
        self._snapshot()

    @property
    def over(self):
        return self._game.over

    def hud(self):
        g = self._game
        return {
            "clock": g.seconds,
            "deadline": None if "deadline" in g.off else g.number["time_limit"],
            "gems": sorted(g.gems),
            "score": g.source_score,
            "milestones": g.milestones,
            "ended": g.over,
            "result": g.loss_reason
            or ("completed" if g.completed else "timed_out" if g.timed_out else ""),
        }

    def observe(self, render=False):
        obs = {
            "hud": self.hud(),
            "robots": {
                name: {"q": q.tolist(), "dq": r.speeds().tolist()}
                for name, q, r in zip(ROBOTS, self._joints, self._world.robots)
            },
        }
        if render:
            if not self._world.cameras:
                raise RuntimeError(
                    "construct TempleEnv with render=True to request images"
                )
            self._world.temple.update(self._game.seconds, self.hud(), self._world.poses)
            obs["rgb"] = self._world.pictures(frames=8 if self._warm_camera else 48)
            self._warm_camera = True
        return obs

    def _snapshot(self):
        w = self._world
        if self._frames and self._frames[-1]["t"] == self._game.seconds:
            return
        self._frames.append(
            {
                "t": self._game.seconds,
                "q": self._joints.round(6).tolist(),
                "dq": [r.speeds().round(5).tolist() for r in w.robots],
                "bodies": w.poses.round(6).tolist(),
                "velocities": w.vel.astype(float).round(6).tolist(),
                "contacts": w.forces.astype(float).round(3).tolist(),
                "bilateral": {
                    robot: [
                        gem
                        for i, gem in enumerate(GEMS)
                        if min(w.forces[i, digits_of(j)])
                        > self._game.number["finger_contact"]
                    ]
                    for j, robot in enumerate(ROBOTS)
                },
                "net": w.net.astype(float).round(3).tolist(),
                "lever": round(self._detectors.angle, 4),
                "actions": [c.action for c in self._commands],
                "targets": [np.round([c.q, c.dq], 6).tolist() for c in self._commands],
                "hud": self.hud(),
            }
        )

    def step(self, targets):
        """Advance 10 ms with SI (q, dq) references. Omitted robots hold their target."""
        if not set(targets) <= set(ROBOTS):
            raise ValueError("unexpected robot name")
        commands = []
        for i, name in enumerate(ROBOTS):
            q, dq = targets.get(name, (self._commands[i].q, ZERO))
            if (
                len(q) != len(JOINTS)
                or len(dq) != len(JOINTS)
                or not np.isfinite([q, dq]).all()
            ):
                raise ValueError(
                    "expected 27 finite positions and velocities per robot"
                )
            commands.append(Command(tuple(q), tuple(dq), "joint_control"))
        self._advance(commands)
        return self.observe()

    def _advance(self, commands):
        if self.over:
            return
        w, g = self._world, self._game
        for i, (cmd, robot) in enumerate(zip(commands, w.robots)):
            if cmd.action != self._commands[i].action and cmd.action != "idle":
                g.tell("skill", robot=ROBOTS[i], action=cmd.action)
            robot.drive(cmd.q, cmd.dq)
        self._commands = commands
        w.step(self._detectors.step)
        self._joints = np.array([r.state() for r in w.robots])
        self._ticks += 1
        if g.seconds >= 3 * g.number["time_limit"] and not g.over:
            g.over = g.timed_out = True
            g.tell("safety_ceiling", clock="runner")
        if self._monitor:
            self._monitor(self)
        if self._ticks % 5 == 0 or self.over:
            self._snapshot()

    def run(self, *routes):
        """Play two streams to a barrier. Without streams both arms remain idle until termination."""
        if routes and len(routes) != 2:
            raise ValueError("supply one route per robot")
        active = [iter(r or ()) for r in routes] if routes else [iter(()), iter(())]
        while not self.over:
            proposed = [next(route, None) for route in active]
            if routes and not any(proposed):
                return
            commands = [
                p
                or Command(
                    c.q, ZERO, c.action if c.action.startswith("hold") else "idle"
                )
                for p, c in zip(proposed, self._commands)
            ]
            self._advance(commands)

    def record(self, plan, seed):
        self._snapshot()
        g = self._game
        report = {
            "completed": g.completed,
            "lost": g.loss_reason is not None,
            "timed_out": g.timed_out,
            "seconds": g.seconds,
            "source_score": g.source_score,
            "benchmark_score": g.benchmark_score,
            "start": self._start,
            "events": g.events,
            "notes": self.hud()["result"] or "plan returned",
        }
        return {
            "format": 3,
            "seed": seed,
            "plan": plan,
            "physics_dt": self._world.dt,
            "control_dt": CONTROL_S,
            "joints": JOINTS,
            "robots": ROBOTS,
            "objects": BODIES,
            "pose_columns": ("x", "y", "z", "qw", "qx", "qy", "qz"),
            "contact_columns": (
                *(f"{role}_{digit}" for role in ("fire", "water") for digit in DIGITS),
                "fire_base",
                "water_base",
                "stone_crate",
                *BASINS,
            ),
            "peak_at_s": self._world.peak_at.round(6).tolist(),
            "peak_contact_N": self._world.peak_contact.astype(float).round(4).tolist(),
            "cameras": calibration(CAMERAS, self.survey),
            "report": report,
            "frames": self._frames,
        }
