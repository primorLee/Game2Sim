"""The running level: physics, motors, and detectors. It tells the rules what happened, and the rules decide what it means."""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from env.detect import Flight, Held, inside
from env.robot import CONTROL_S, Robot

LOOK_S = 0.010  # the detectors look this often. None of them follows a blow, and the shortest time that counts is 0.05 s
GATE_PACE = 0.35  # m/s
PRESSED_AT = 0.020  # m, of 0.03 m of travel
JOINTS = ["joint_x", "joint_y", "joint_th"] + [f"joint_{i}" for i in range(1, 8)]


class World:
    def __init__(self, plan, game):
        self.plan, self.game = plan, game
        self.model = scene.build(plan).compile()
        self.data = mujoco.MjData(self.model)
        m, d = self.model, self.data
        self.q = {c: [m.joint(f"{c}/{j}").qposadr[0] for j in JOINTS] for c in lay.COLOURS}
        self.motors = {c: [m.actuator(f"{c}/{j}").id for j in JOINTS] + [m.actuator(f"{c}/fingers_actuator").id] for c in lay.COLOURS}
        self.gate_q, self.gate_motor = m.joint("gate").qposadr[0], m.actuator("gate").id
        self.cap_q = {name: m.joint(f"{name} button").qposadr[0] for name in plan["buttons"]}
        self.gem_body = {name: m.body(name).id for name in plan["gems"]}
        # who owns each geom: 0 the scene, 1 and 2 the robots, 3 the gate, and from 4 on the gems. 10 and 20 are the fingers of the robots
        self.owner = np.zeros(m.ngeom, int)
        gems = {name: 4 + i for i, name in enumerate(plan["gems"])}
        self.gem_code = gems
        for g in range(m.ngeom):
            name = m.body(m.geom_bodyid[g]).name
            for i, colour in enumerate(lay.COLOURS, start=1):
                if name.startswith(colour + "/"):
                    self.owner[g] = i * 10 if any(part in name for part in ("follower", "pad", "driver", "coupler", "spring")) else i
            self.owner[g] = 3 if name == "gate" else gems.get(name, self.owner[g])
        self.robots = {colour: Robot(colour, self) for colour in lay.COLOURS}
        for colour, robot in self.robots.items():
            for at, value in zip(self.q[colour], [*robot.target, *robot.joints]):
                d.qpos[at] = value
            self.command(colour, robot.target, robot.joints, robot.fingers)
        mujoco.mj_forward(m, d)
        self.gate_target = 0.0
        self.pressed = {name: Held(0.05, 0.05) for name in plan["buttons"]}
        self.gate_open, self.gate_shut = Held(0.0, 0.0), Held(0.05, 0.0)
        self.gate_shut.on = True
        self.blocked = {c: Held(0.20, 0.10) for c in lay.COLOURS}
        self.binned = {name: Held(0.40, 0.40) for name in plan["gems"]}
        self.lifted = {(name, c): Held(0.20, 0.20) for name in plan["gems"] for c in lay.COLOURS}
        self.flight = {name: Flight(0.25) for name in plan["gems"]}
        self.docked = {c: Held(1.0, 0.0) for c in lay.COLOURS}
        self.far = dict.fromkeys(lay.COLOURS, False)
        self.loose = set()  # gems that count as collected and are not in their bin right now
        self.side = {name: -1 if d.xpos[body][0] < 0 else 1 for name, body in self.gem_body.items()}
        self.side.update(dict.fromkeys(lay.COLOURS, -1))
        self.slides = {c: [m.joint(f"{c}/{j}").dofadr[0] for j in JOINTS[:2]] for c in lay.COLOURS}
        self.touching = {}
        self.rows, self._looks = [], 0

    # what a robot and the plans read

    def base_of(self, colour):
        return [float(self.data.qpos[at]) for at in self.q[colour][:3]]

    def other(self, colour):
        return self.robots[lay.COLOURS[1 - lay.COLOURS.index(colour)]]

    def opening(self):
        """How wide the gate stands open, in m."""
        return min(lay.GATE_WIDE, max(0.0, float(self.data.qpos[self.gate_q])))

    def command(self, colour, base, joints, fingers):
        self.data.ctrl[self.motors[colour]] = [*base, *joints, fingers]

    def start(self):
        """The start as plain numbers, rounded to 1 mm."""
        out = {c: [round(v, 3) for v in self.base_of(c)] for c in lay.COLOURS}
        out.update({name: np.round(self.data.xpos[body], 3).tolist() for name, body in self.gem_body.items()})
        out.update({f"{name} button": [round(v, 3) for v in at[:2]] for name, at in self.plan["buttons"].items()})
        out.update({f"{c} exit": list(at) for c, at in self.plan["exits"].items()})
        out["gate"] = [self.plan["gate_y"], self.plan["pocket"]]
        return out

    # one control step

    def step(self):
        for robot in self.robots.values():
            robot.advance()
        for _ in range(round(CONTROL_S / LOOK_S)):
            goal = scene.GATE_SHIFT if self.game.gate_wants_open() else 0.0
            now, pace = float(self.data.qpos[self.gate_q]), GATE_PACE * LOOK_S
            self.gate_target += max(-pace, min(pace, goal - self.gate_target))
            self.gate_target = max(now - 0.05, min(now + 0.05, self.gate_target))  # a blocked gate pushes on and does not run ahead
            self.data.ctrl[self.gate_motor] = self.gate_target
            mujoco.mj_step(self.model, self.data, nstep=round(LOOK_S / scene.STEP_S))
            self.game.tick(LOOK_S)
            self.detect(LOOK_S)
            self._looks += 1
            if self._looks % 5 == 1 or self.game.over:
                self.rows.append(self.row())
            if self.game.over:
                break
        if self.data.warning.number.sum():
            raise RuntimeError("MuJoCo warns that the physics became unstable")

    def contacts(self):
        pairs = self.owner[self.data.contact.geom[self.data.contact.dist < 0.0005]] if self.data.ncon else ()
        touch = {}
        for a, b in {(int(a), int(b)) for a, b in pairs}:
            touch.setdefault(a, set()).add(b)
            touch.setdefault(b, set()).add(a)
        return touch

    def detect(self, dt):
        game, d, plan = self.game, self.data, self.plan
        touch = self.touching = self.contacts()
        for name, held in self.pressed.items():
            change = held.step(dt, d.qpos[self.cap_q[name]] > PRESSED_AT)
            if change:
                game.happen("button_pressed" if change == "began" else "button_released", button=name)
        wide = self.opening()
        if self.gate_open.step(dt, wide > lay.GATE_WIDE - 0.02) == "began":
            game.happen("gate_open")
        if self.gate_shut.step(dt, wide < 0.02) == "began":
            game.happen("gate_shut")
        # the gems come first, because an exit asks where they are at this very moment
        for name, body in self.gem_body.items():
            by = touch.get(self.gem_code[name], ())
            x, y, z = (float(v) for v in d.xpos[body])
            own = name.split("_")[0]
            for i, colour in enumerate(lay.COLOURS, start=1):
                if colour == own:
                    bx, by_, angle = self.base_of(colour)
                    dx, dy = x - bx, y - by_
                    place = (dx * math.cos(angle) + dy * math.sin(angle), dy * math.cos(angle) - dx * math.sin(angle), z)
                    hx, hy = scene.BIN_HALF
                    low, high = (scene.BIN_X - hx, -hy, scene.BIN_LOW), (scene.BIN_X + hx, hy, scene.BIN_TOP)
                    # the fingers have to let go of it first, and may touch it later when they bring the second one
                    held = self.binned[name]
                    here = inside(place, low, high)
                    change = held.step(dt, here and (held.on or 10 * i not in by))
                    if change:
                        game.happen("gem_collected" if change == "began" else "gem_lost", gem=name, robot=colour)
                    (self.loose.add if held.on and not here else self.loose.discard)(name)
                # lifted once nothing but these fingers touches it, and in the hand from then on until they let go
                lifted = self.lifted[name, colour]
                if lifted.step(dt, 10 * i in by if lifted.on else set(by) == {10 * i}) == "began":
                    game.happen("gem_lifted" if colour == own else "partner_gem_taken", gem=name, robot=colour)
            if self.flight[name].step(x, y, bool(by)):
                game.happen("gem_thrown", gem=name)
            self.passes(name, x, y)
        by_gate = touch.get(3, ())
        closing = not game.gate_wants_open() and wide > 0.02
        for i, colour in enumerate(lay.COLOURS, start=1):
            x, y, angle = self.base_of(colour)
            if self.blocked[colour].step(dt, closing and (i in by_gate or 10 * i in by_gate)) == "began":
                game.happen("gate_blocked", robot=colour, open_m=round(wide, 3))
            self.passes(colour, x, y)
            far = x > (0.40 if not self.far[colour] else -0.40)
            if far != self.far[colour]:
                self.far[colour] = far
                game.happen("crossed" if far else "went_back", robot=colour)
            ex, ey = plan["exits"][colour]
            slow = math.hypot(*(d.qvel[at] for at in self.slides[colour])) < 0.02 if far else False
            away = max(abs(x - ex), abs(y - ey))
            if colour in game.out:  # only driving out of the square ends it, and only if the exit does not keep the robot
                if away > 0.20 and not game.parked(colour):
                    self.docked[colour] = Held(1.0, 0.0)
                    game.happen("left_exit", robot=colour)
            elif self.docked[colour].step(dt, slow and away < 0.15 and game.may_dock(colour) and not self.loose & game.gems[colour]) == "began":
                game.happen("docked", robot=colour)
            self.robots[colour].parked = game.parked(colour)
        game.settle(shut=self.gate_shut.on, beyond={c for c in lay.COLOURS if self.base_of(c)[0] > 0}, loose=self.loose)

    def passes(self, name, x, y):
        """Whether something changed rooms, and whether it did so through the open gate."""
        side = self.side[name]
        if x * side < 0:
            self.side[name] = -side
            edge = self.plan["gate_y"] + self.plan["pocket"] * (lay.GATE_WIDE / 2)  # the edge that the panel leaves last
            first = edge - self.plan["pocket"] * lay.GATE_WIDE
            low, high = sorted((first, first + self.plan["pocket"] * self.opening()))
            if not low - 0.02 <= y <= high + 0.02:
                self.game.happen("through_the_wall", what=name)

    def row(self):
        """What the recording keeps, 20 times a second: everything that moves, the motors, and what happens."""
        d, touch = self.data, self.touching
        bits = [int(3 in touch.get(i, ()) or 3 in touch.get(10 * i, ())) for i in (1, 2)]
        bits += [bool({2, 20} & (touch.get(1, set()) | touch.get(10, set())))]
        bits += [(10 in touch.get(code, ())) + 2 * (20 in touch.get(code, ())) for code in self.gem_code.values()]
        bits += [held.on for held in self.pressed.values()]
        return self.game.seconds, d.qpos.copy(), d.ctrl.copy(), [int(b) for b in bits], self.game.score, [r.doing for r in self.robots.values()]
