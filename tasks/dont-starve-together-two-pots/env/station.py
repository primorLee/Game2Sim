"""Closed-loop rigid-body simulation. Only joint actuator commands move the Panda."""

from copy import deepcopy
from pathlib import Path

import mujoco as mj

from env import layout
from env.arm import Arm
from env.detect import Held, Placement, pressed, resting
from env.geometry import make
from env.record import Recorder
from env.rules import Game


class Tools:
    """Motion and observation interface for external policies. Trusted Python, not a sandbox."""

    __slots__ = ("__station",)

    def __init__(self, station):
        self.__station = station

    def observe(self, camera="robot", size=(960, 540)):
        if camera not in ("robot", "wrist", "player"):
            raise ValueError("choose robot, wrist or player")
        return self.__station.observe(camera, size)

    def wait(self, seconds):
        self.__station.wait(seconds)

    def move(self, xyz, opening, seconds=0.8):
        self.__station.move(xyz, opening, seconds)

    def transfer(self, source, target):
        self.__station.transfer(source, target)

    def press(self, surface):
        self.__station.press(surface)

    def stir(self, pot):
        self.__station.stir(pot)

    def open_lid(self, pot):
        self.__station.open_lid(pot)


class Station:
    def __init__(self, seed, rules_off=(), dt=0.002, record=True):
        if dt not in (0.001, 0.002):
            raise ValueError("use a 1 ms or 2 ms integration step")
        self.seed, self.setup = seed, layout.build(seed)
        self.game = Game(self.setup["stock"], rules_off)
        self.m = make(self.setup, dt)
        self.d = mj.MjData(self.m)
        self.arm = Arm(self.m, self.d)
        # The camera binds these vertices by body index. Fail early if the MJCF changes.
        expected = ["hand", "left_finger", "right_finger"]
        expected += [f"switch{i}" for i in range(len(self.setup["buttons"]))]
        expected += [f"object{i}" for i in range(len(self.setup["stock"]))]
        if [self.m.body(i).name for i in range(9, self.m.nbody)] != expected:
            raise ValueError("camera and physics body order differ")
        self.dt, self.ticks = dt, 0
        self.interval = round(0.01 / dt)
        self.sensors = [Placement() for _ in self.setup["sources"]]
        self.buttons = [Held(0.018, 0.02) for _ in self.setup["buttons"]]
        self.grasps = [Held(0.03, 0.02) for _ in self.setup["sources"]]
        self.lifts = [False] * len(self.grasps)
        self.recorder = Recorder(self.m, self.setup) if record else None
        self.visual = None
        self.action = "rest"
        self.gids = {self.m.geom(f"grip{i}").id: i for i in range(len(self.grasps))}
        self.fingers = {
            g
            for g, body in enumerate(self.m.geom_bodyid)
            if self.m.body(body).name in ("left_finger", "right_finger")
        }
        self.arm_parts = {
            g
            for g, body in enumerate(self.m.geom_bodyid)
            if self.m.body(body).name.startswith(("link", "hand", "left_", "right_"))
        }
        self.beds = {self.m.geom(f"bed{i}").id for i in range(len(self.setup["trays"]))}
        self.caps = [self.m.geom(f"button{i}").id for i in range(len(self.buttons))]
        self.objects = [self.d.body(f"object{i}") for i in range(len(self.grasps))]
        self.qvel = self.d.qvel[9 + len(self.buttons) :].reshape(-1, 6)
        self.cells = self.setup["cells"]
        self._reset()

    def _reset(self):
        for _ in range(round(1.0 / self.dt)):
            self.arm.drive(self.arm.q, self.arm.opening)
            mj.mj_step(self.m, self.d)
        self.d.time = 0.0
        mj.mj_forward(self.m, self.d)
        self.start = {"layout": self.setup, "pose": self.d.qpos.round(4).tolist()}
        self._record()

    def _record(self, force=False):
        if self.recorder:
            self.recorder.add(self.d, self.game, self.action, force)

    def _sample(self, interval):
        g, d = self.game, self.d
        pairs = d.contact.geom.tolist()
        contact = {}
        for a, b in pairs:
            if a in self.gids or a in self.caps:
                contact.setdefault(a, set()).add(b)
            if b in self.gids or b in self.caps:
                contact.setdefault(b, set()).add(a)
        for gid, i in self.gids.items():
            touch = contact.get(gid, set())
            body = self.objects[i]
            pos = body.xpos
            fingers = {self.m.geom_bodyid[k] for k in touch & self.fingers}
            grip = self.grasps[i].step(interval, len(fingers) == 2)
            if grip == "began":
                g.tell("grasp", item=i)
            if grip == "ended":
                g.tell("release", item=i)
                self.lifts[i] = False
            if self.grasps[i].on and not self.lifts[i] and pos[2] > 0.135:
                g.tell("lifted", item=i, z_m=round(float(pos[2]), 4))
                self.lifts[i] = True
            cell = None
            if touch & self.beds and not touch & self.arm_parts:
                for j, xyz in enumerate(self.cells):
                    if abs(pos[0] - xyz[0]) < 0.02 and resting(
                        pos, body.xmat[8], self.qvel[i], xyz, layout.HEIGHT, True, False
                    ):
                        cell = j
                        break
            edge = self.sensors[i].step(interval, cell)
            if edge:
                g.happen(edge[0], item=i, cell=edge[1])
            if pos[2] < -0.06 and not g.over:
                g.over = True
                g.tell("fell_off_counter", item=i)
        for i, gid in enumerate(self.caps):
            stroke = d.qpos[9 + i]
            hit = pressed(stroke, bool(self.fingers & contact.get(gid, set())))
            if self.buttons[i].step(interval, hit) == "began":
                g.happen("press", pot=i, stroke_mm=round(1000 * float(stroke), 2))

    def _step(self):
        mj.mj_step(self.m, self.d)
        self.ticks += 1
        self.game.tick(self.dt)
        # Refresh transforms and contacts for the integrated joint state before sensing.
        if self.ticks % self.interval == 0:
            mj.mj_fwdPosition(self.m, self.d)
            if not self.game.over:
                self._sample(self.dt * self.interval)
            self._record()

    def reference_layout(self):
        """Privileged reference-only interface."""
        return deepcopy(self.setup)

    def observe(self, camera="robot", size=(960, 540)):
        """Agents receive images, joint readings and visible game information."""
        mj.mj_fwdPosition(self.m, self.d)
        if self.visual is None:
            from env.mujoco_camera import Camera

            self.visual = Camera(self.m)
        return {
            "rgb": self.visual.draw(
                self.d, camera, size
            ),
            "joints": self.d.qpos[:9].copy(),
            "seconds": self.game.seconds,
            "over": self.game.over,
            **layout.public(self.game),
        }

    def wait(self, seconds):
        if not 0 <= seconds <= 150.0:
            raise ValueError("wait in seconds, between 0 and 150")
        self.action = "wait"
        for _ in range(round(seconds / self.dt)):
            if self.game.over:
                return
            self.arm.drive(self.arm.q, self.arm.opening)
            self._step()

    def move(self, dst, width, seconds=0.8, action="move"):
        """Linear tool-centre path in metres. Width is the requested full aperture."""
        if self.game.over:
            return
        if (
            not 0 <= width <= 0.08
            or not 0.05 <= seconds <= 10.0
            or len(dst) != 3
            or not 0.15 <= dst[0] <= 0.67
            or not -0.41 <= dst[1] <= 0.41
            or not 0.01 <= dst[2] <= 0.45
        ):
            raise ValueError("motion outside the station")
        self.action = action
        for _ in self.arm.segment(dst, width, seconds):
            self._step()
            if self.game.over:
                return

    def transfer(self, source, target):
        """Source and target are surface positions, with z at the foot of a sample."""
        x, y, z = source
        a, b, c = target
        grip_z = layout.HEIGHT * 0.56
        high = 0.20
        self.move((x, y, high), 0.077, 1.0, "approach")
        self.move((x, y, z + grip_z), 0.077, 0.8, "lower to sample")
        self.move((x, y, z + grip_z), 0.003, 0.65, "grasp")
        self.move((x, y, high), 0.003, 0.85, "lift")
        self.move((a, b, high), 0.003, 0.98, "transport")
        self.move((a, b, c + grip_z + 0.003), 0.003, 0.86, "place")
        self.move((a, b, c + grip_z + 0.003), 0.077, 0.64, "release")
        self.move((a, b, high), 0.077, 0.8, "withdraw")

    def press(self, surface):
        x, y, top = surface
        self.move((x, y, 0.20), 0.006, 1.0, "approach control")
        self.move((x, y, top + 0.031), 0.006, 0.7, "align control")
        self.move((x, y, top - 0.004), 0.006, 0.56, "press")
        self.move((x, y, top - 0.004), 0.006, 0.28, "hold control")
        self.move((x, y, 0.20), 0.006, 0.78, "release control")

    def stir(self, pot):
        """Stir one Crock Pot with the robot hand. The circular path is physical motion."""
        if not 0 <= pot < len(self.setup["trays"]):
            raise ValueError("unknown pot")
        x, y, z = self.setup["trays"][pot]
        radius = 0.024
        import math
        for i in range(9):
            a = 2 * math.pi * i / 8
            self.move((x + radius * math.cos(a), y + radius * math.sin(a), z + 0.055), 0.018, 0.16, "stir")
        self.game.happen("stir", pot=pot)

    def open_lid(self, pot):
        """Lift and replace the Crock Pot lid area before the ingredients are committed."""
        if not 0 <= pot < len(self.setup["trays"]):
            raise ValueError("unknown pot")
        x, y, z = self.setup["trays"][pot]
        self.move((x, y, z + 0.18), 0.077, 0.6, "approach lid")
        self.move((x, y, z + 0.13), 0.020, 0.45, "open lid")
        self.move((x, y, z + 0.18), 0.020, 0.45, "lift lid")
        self.game.happen("open_lid", pot=pot)

    def play(self, policy, name, directory=None):
        g = self.game
        condition = name + ("-" + "-".join(sorted(g.off)) if g.off else "")
        try:
            policy(self if name in ("win", "lose", "shortcut") else Tools(self))
            if not g.over:
                self.wait(150.0)
        finally:
            mj.mj_fwdPosition(self.m, self.d)
            self._record(True)
            if self.recorder:
                out = Path(directory) if directory else Path(__file__).resolve().parents[1] / "recordings"
                self.recorder.save(out / f"{condition}-{self.seed}.npz", g, condition, self.seed)
            if self.visual is not None:
                self.visual.close()
        return dict(
            completed=g.completed,
            timed_out=g.timed_out,
            seconds=g.seconds,
            source_score=g.score,
            benchmark_score=None,
            start=self.start,
            events=g.events,
            notes=f"layout v{self.setup['version']}, gravity and contacts enabled",
        )
