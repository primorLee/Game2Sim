"""CPU contact simulation. All motion after reset is actuator-driven."""

import math

import mujoco as mj
import numpy as np

from env.arm import FINGERS, PALM, PRESS_HEIGHT, SLIDE_X, TCP, TURN_Y, N, ik
from env.layout import DECK, HEIGHT, SLOTS, SWITCH
from env.r5 import kin
from env.scene import build

OPEN = 0.0345
CLOSE = 0.0173
UP = 0.136
STEP = 0.010


class Bench:
    def __init__(self, L, game, hook=None):
        self.layout, self.game, self.hook = L, game, hook
        self.m = build(L)
        self.d = mj.MjData(self.m)
        self.d.qpos[:N] = ik(0.28, -0.238, UP)
        self.d.qpos[N : N + 2] = OPEN
        self.d.ctrl[:] = self.d.qpos[: N + 2]
        self.cups = np.array([self.m.body("cup" + str(i)).id for i in range(6)])
        self.cupnames = {j: i for i, j in enumerate(self.cups)}
        self.fingers = {self.m.body(name).id for name in FINGERS}
        self.handle, self.knob = [self.m.geom(key).id for key in ("handle", "knob")]
        self.touched_controls = set()
        self.seats = {self.m.geom("seat" + str(i)).id: i for i in range(4)}
        self.cap = self.m.geom("cap").id
        self.hold = np.zeros((4, 6), int)
        self.contacts = set()
        self.press_contact = False
        self.peak_stroke = 0.0
        self.track = None
        self.action = "idle"
        self.sample_rows = []
        kin()
        from robot_tasks.tasks.pick_place_scene import InteractionSettings

        self.settings = InteractionSettings(
            cube_size_m=HEIGHT,
            stability_s=0.15,
            open_width_m=2 * OPEN,
            placement_tolerance_m=0.009,
            placement_height_tolerance_m=0.002,
        )
        self.tool = self.m.body(PALM).id
        mj.mj_step(self.m, self.d, nstep=150)
        self.start = dict(
            request=L["request"], colors=L["colors"], qpos=self.d.qpos.round(3).tolist()
        )
        self.game.tell("start", colors=L["colors"])
        self.target = self.d.ctrl.copy()
        self._sense()
        if self.hook:
            self.hook(self)

    def _sense(self):
        d, m = self.d, self.m
        if not np.isfinite(d.qpos).all():
            raise ArithmeticError("nonfinite physics state")
        mj.mj_forward(m, d)
        c = d.contact
        bodies = m.geom_bodyid[c.geom]
        loads = [0.0, 0.0]
        touched = set()
        self.contacts = set()
        self.press_contact = False
        seated = np.zeros((4, 6), bool)
        relevant = np.flatnonzero(
            (c.geom[:, 0] == self.cap)
            | (c.geom[:, 1] == self.cap)
            | (bodies[:, 0] != 0) & (bodies[:, 1] != 0)
            | np.isin(c.geom, list(self.seats)).any(axis=1)
        )
        for j in relevant:
            if c.efc_address[j] < 0 or d.efc_force[c.efc_address[j]] < 0.005:
                continue
            for a, b in ((0, 1), (1, 0)):
                finger = bodies[j, a] in self.fingers
                g = c.geom[j, b]
                if finger and g in (self.handle, self.knob):
                    self.touched_controls.add(g)
                if finger and g == self.cap:
                    self.press_contact = True
                if bodies[j, a] in self.cupnames:
                    i = self.cupnames[bodies[j, a]]
                    if bodies[j, b] in self.fingers:
                        self.contacts.add((i, bodies[j, b]))
                        touched.add(i)
                        if self.track == i:
                            loads[int(bodies[j, b] == max(self.fingers))] += float(
                                d.efc_force[c.efc_address[j]]
                            )
                    if g in self.seats:
                        seated[self.seats[g], i] = True
        if self.track is not None:
            body = self.cups[self.track]
            pt = d.xpos[body].copy()
            pt[2] -= DECK
            tcp = d.xpos[self.tool] + d.xmat[self.tool].reshape(3, 3) @ TCP
            tcp[2] -= DECK
            self.sample_rows.append(
                dict(
                    time_s=self.game.seconds,
                    tcp_pose_world_wxyz=tcp,
                    gripper_width_m=float(d.qpos[N] + d.qpos[N + 1]),
                    object=dict(
                        position_m=pt,
                        finger_normal_force_n=loads,
                        linear_velocity_m_s=d.cvel[body, 3:].copy(),
                        angular_velocity_rad_s=d.cvel[body, :3].copy(),
                    ),
                )
            )
            if len(self.sample_rows) > 16:
                self.sample_rows.pop(0)
        for i in touched:
            seated[:, i] = False
        for slot, i in zip(*np.nonzero(seated)):
            body = self.cups[i]
            p = d.xpos[body]
            seated[slot, i] = (
                math.dist(p[:2], SLOTS[slot]) < 0.009
                and abs(p[2] - DECK - HEIGHT / 2) < 0.002
                and d.xmat[body, 8] > 0.985
                and np.linalg.norm(d.cvel[body, 3:]) < 0.015
                and np.linalg.norm(d.cvel[body, :3]) < 0.18
            )
        self.hold = np.where(seated, self.hold + 1, 0)
        now = [
            int(row.argmax()) if (row >= 25).sum() == 1 else None for row in self.hold
        ]
        if now != self.game.slots:
            self.game.happen("tray", ids=now)
        self.game.happen(
            "controls",
            travel=float(d.qpos[-3]),
            angle=float(d.qpos[-2]),
            handle_contact=self.handle in self.touched_controls,
            knob_contact=self.knob in self.touched_controls,
        )
        stroke = float(d.qpos[-1])
        self.peak_stroke = max(self.peak_stroke, stroke)
        if self.press_contact:
            self.game.happen("switch", travel_m=stroke, finger_contact=True)

    def step(self, ctrl):
        if self.game.over:
            return
        self.d.ctrl[:] = ctrl
        mj.mj_step(self.m, self.d, nstep=5)
        self.game.tick(STEP)
        if not self.game.over:
            self._sense()
        if self.hook:
            self.hook(self)

    def aim(self, xy, z=UP, width=OPEN, min_s=0.36):
        if self.game.over:
            return
        self.action = ("aim", *map(float, xy), float(z), float(2 * width))
        target = np.r_[ik(*xy, z), width, width]
        dif = target - self.target
        t = max(min_s, 1.5 * max(abs(dif[:N])) / 0.49, 1.5 * max(abs(dif[N:])) / 0.029)
        n = math.ceil(t / STEP)
        for i in range(1, n + 1):
            u = i / n
            self.step(self.target + dif * (u * u * (3.0 - 2.0 * u)))
            if self.game.over:
                return
        self.target = target
        self.stay(0.20)

    def stay(self, seconds):
        self.action = "hold"
        for _ in range(round(seconds / STEP)):
            self.step(self.target)
            if self.game.over:
                return

    def transfer(self, cup, slot):
        if self.game.over:
            return
        self.track = cup
        self.sample_rows.clear()
        p = self.d.xpos[self.cups[cup]].copy()
        src = tuple(p[:2])
        h = float(p[2] + 0.006)
        self.carry(src, h, slot)

    def carry(self, src, h, slot):
        """Shared trajectory. Diagnostics are available only when tracking a reference cup."""
        from robot_tasks.tasks.pick_place_metrics import lifted, placed

        dest = SLOTS[slot]
        cup = self.track
        self.aim(src)
        self.aim(src, h)
        self.aim(src, h, CLOSE)
        self.aim(src, UP, CLOSE)
        if cup is not None and not self.game.over:
            initial_z = h - 0.006
            # Require both pads at the diagnostic instant AND the full Bench
            # lift window. A transient force dropout can end during a short
            # stationary hold. Do not change the thresholds or reseat the tin.
            for attempt in range(21):
                if attempt:
                    self.stay(STEP)
                held = all((cup, f) in self.contacts for f in self.fingers)
                lift_check = lifted(self.sample_rows, initial_z - DECK, self.settings)
                if (held and lift_check["passed"]) or self.game.over:
                    break
            dz = self.d.xpos[self.cups[cup], 2] - initial_z
            if held and lift_check["passed"]:
                self.game.tell("grasp", portion=cup, lift_m=round(float(dz), 4))
            else:
                self.game.tell("grasp_missed", portion=cup, lift_m=round(float(dz), 4))
        self.aim(dest, UP, CLOSE)
        end_z = DECK + HEIGHT / 2 + 0.007
        self.aim(dest, end_z, CLOSE)
        self.aim(dest, end_z, OPEN)
        self.aim(dest)
        if cup is None or self.game.over:
            return
        release = placed(self.sample_rows, dest, self.settings)
        self.game.tell(
            "place_attempt",
            portion=cup,
            slot=slot,
            pattern=self.game.pattern,
            bench_release=bool(release["passed"]),
            offset_mm=round(float(release["max_xy_error_m"] * 1000), 2),
        )
        self.track = None

    def open_lid(self):
        self.aim((0.342, 0.0), UP, 0.006)
        self.aim((0.342, 0.0), 0.045, 0.006)
        self.aim((SLIDE_X, 0.0), 0.045, 0.006, 1.4)
        self.aim((SLIDE_X, 0.0), 0.084, 0.006)
        self.aim((0.399, 0.0), UP, 0.006)

    def select(self, product):
        if product not in ("ore", "wood"):
            raise ValueError(product)
        sign = 1 if product == "wood" else -1
        start = (0.222, -0.21 - sign * 0.034)
        self.aim(start, UP, 0.004)
        self.aim(start, 0.039, 0.004)
        self.aim((0.216, -0.21 + sign * TURN_Y), 0.039, 0.004, 0.92)
        self.aim((0.218, -0.21 - sign * 0.02), 0.039, 0.004)
        self.aim((0.218, -0.21 - sign * 0.02), UP, 0.004)

    def press(self):
        self.aim(SWITCH, UP, 0.009)
        self.aim(SWITCH, 0.051, 0.009)
        self.aim(SWITCH, PRESS_HEIGHT, 0.009, 0.65)
        if self.game.ready_at is not None:
            self.aim(SWITCH, UP, 0.009)

    def wait_for_end(self):
        self.action = "hold"
        for _ in range(math.ceil(self.game.number["limit_s"] / STEP) + 1):
            if self.game.over:
                return
            self.step(self.target)
        raise RuntimeError("Clock did not terminate within the episode limit")
