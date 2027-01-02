"""Headless simulation and state recording. No viewer or networking."""

import json
import os
from pathlib import Path

import mujoco as mj
import numpy as np

from . import arms, detect, fixture, fleet, optics, rules, scene
from .operator import Operator, Port
from .scene import PADS, PARK


class End(Exception):
    """End at a measured event, even if the controller still has waypoints."""


class Run:
    def __init__(
        self,
        robot,
        seed,
        plan,
        off=(),
        record=True,
        visual=True,
        *,
        manual_seed=0,
        profile="shifted",
    ):
        self.profile = profile
        self.robot = robot
        self.seed = seed
        self.plan = plan
        self.condition = "lose_rule_off" if plan == "lose" and off else plan
        self.manual_seed = manual_seed
        self.game = rules.Game(seed, off, rules.RATE, manual_seed=manual_seed)
        self.select_insert(False)  # Default fixture until A receives the observed mounting.
        self.m = m = scene.model_for(
            robot, seed, detail=visual, manual_seed=manual_seed, profile=profile
        )
        self.d = d = mj.MjData(m)
        self.mixed = robot == "mixed"
        self.model = "panda" if self.mixed else robot
        self.goal = {r: np.array(p) for r, p in PARK.items()}
        self.arm = {}
        for r, p in self.goal.items():
            if self.mixed and r != "A":
                self.arm[r] = (fleet.ObserverBase if r == "B" else fleet.Signer)(m, d)
                self.arm[r].reset()
            else:
                self.arm[r] = arms.Arm(m, d, r, self.model)
                if r == "A":
                    self.arm[r].origin[:] = scene.MOUNTS["A"][0]
                self.arm[r].reset(self.arm[r].ik(p))
        self.circuit = fixture.Circuit(m, d)
        self.circuit.show(self.game)
        self.distance = 0.0
        self.current_pose = "stow"
        self.corner = "centre"
        mj.mj_forward(m, d)
        self.start = {
            "robot": robot,
            "joint_pos": d.qpos.round(5).tolist(),
            "layout": self.game.layout,
            "fixture": fixture.fit(seed, profile).meta(),
            "profile": profile,
        }
        self.edges = detect.Edges(m)
        self.lid, self.drift = self.edges.q[:2]
        self.f_lid = m.joint("lid").dofadr[0]
        self.f_drift = m.joint("drift").dofadr[0]
        self.action = "Home"
        self.role = "A"
        self.message = "Ready"
        self.record = record
        self.rows = []
        self.step = 0
        self.period = m.opt.timestep * 4
        self.renderer = None
        self.watcher = None
        self.auto = False
        self.pending = []
        self.a_lock = False
        self.seq_no = 0
        self.gesture = "rest"
        self.step_name = ""
        self.report = {"A": "", "B": "", "C": ""}
        self.gaze = "home"
        self.exposures = []
        # Analog pixel centroids, like joint positions, are measurement data.
        # Discrete decoded signs and their observation times stay in the trace.
        self.cuff_tracks = []
        self.tactile = []
        self.controls_100 = []
        self.encoders_100 = []
        # Physical role actions only. Never export the six cue-drive commands
        # into the action tape consumed by the low-level controller.
        self.motor_ids = np.array(
            [k for k in range(m.nu) if m.actuator(k).name.startswith(("A_", "B_", "C_"))]
        )
        self.encoder_ids = m.jnt_qposadr[m.actuator_trnid[self.motor_ids, 0]]
        self.pad_codes = {name: j for j, name in enumerate(PADS)}
        self.phase_codes = {"": 0, "scan": 1, "approach": 2, "press": 3, "deepen": 4, "release": 5}
        self.aim_log = []
        self.hand = Operator(
            Port(
                lambda pt, dt: self.move("A", pt, dt),
                self.hold,
                lambda: self.camera("wrist"),
                self.rebase,
                self.force,
                lambda: (self.game.color, self.game.direction, self.game.strikes),
                lambda label: self.set("A", label),
                self.game.tell,
            )
        )
        self.force_id = int(self.m.sensor("probe_N").adr[0])
        self._force = 0.0
        self.logframe()

    def rebase(self, offset):
        """Change the controller's estimated frame only. No writes to the simulated body."""
        v = np.r_[offset, 0.0]
        self.arm["A"].origin -= v
        self.goal["A"] -= v

    def force(self):
        return self._force

    def state(self):
        g = self.game
        return dict(
            g.state(),
            role=self.role,
            case_open=bool(g.opened),
            action=self.action,
            message=self.message,
            clue=g.layout["clues"][min(3, g.direction)],
            facing_chart=bool(self.facing_chart()),
            corner=self.corner,
            rate=g.rate,
            odom=self.arm["B"].estimate.tolist() if self.mixed else None,
            gauge=self.gauge(),
            distance=round(self.distance, 4),
            live_return=bool(self.pending),
            signal=self.gesture,
            dot=self.hand.dot,
            bits=self.hand.bits.copy(),
            pressing=self.hand.pressing,
            mode=self.hand.phase,
            force_N=round(self.force(), 5),
            aligned=self.hand.aligned,
            correction_mm=np.round(self.hand.offset * 1000, 3).tolist(),
            seq=self.seq_no,
            subtask=self.step_name,
            reports=self.report.copy(),
            gaze=self.gaze,
            reason=g.events[-1]["event"] if g.over else "",
        )

    def select_insert(self, swapped):
        self.slots, self.service_x = scene.insert(swapped)

    def facing_chart(self):
        # Indexed reader aperture. C has to move into the reading pose.
        if self.mixed:
            return (
                self.d.joint("C_waist_yaw_joint").qpos[0] < -0.95
                and self.d.joint("C_waist_pitch_joint").qpos[0] > 0.12
            )
        return np.linalg.norm(self.arm["C"].tcp() - [-0.366, 0.408, 0.240]) < 0.032

    def gauge(self):
        # Public ten-lamp meter, quantized in exactly the same steps as the faceplate.
        return min(10, max(0, int(self.d.qpos[self.drift] * 10 / 0.166)))

    def camera(self, name):
        if self.renderer is None:
            self.renderer = optics.Offscreen(self.m)
        mj.mj_forward(self.m, self.d)
        state = self.state()
        if self.record:
            self.exposures.append(
                (
                    round(self.d.time, 6),
                    name,
                    self.d.qpos.copy(),
                    self.d.qvel.copy(),
                    json.dumps(state),
                )
            )
        return self.renderer.observe(self.d, name, state, self.mixed)

    def logframe(self):
        if not self.record:
            return
        d = self.d
        mj.mj_forward(self.m, d)
        contact = []
        f = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]
            mj.mj_contactForce(self.m, d, i, f)
            contact.append([int(c.geom1), int(c.geom2), *np.round(c.pos, 6), *np.round(f, 6)])
        self.rows.append(
            (
                d.time,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                d.xpos.copy(),
                d.xquat.copy(),
                d.cam_xpos.copy(),
                d.cam_xmat.copy(),
                d.qfrc_applied.copy(),
                json.dumps(contact),
                json.dumps(self.state()),
            )
        )

    def finish(self, output=None):
        if self.renderer is not None:
            self.renderer.close()
            self.renderer = None
        if not self.record:
            return
        g = self.game
        if abs(self.rows[-1][0] - self.d.time) > 1e-8:
            self.logframe()
        else:
            self.rows[-1] = (*self.rows[-1][:-1], json.dumps(self.state()))
        base = Path(
            os.environ.get("RECORDINGS", Path(__file__).resolve().parents[1] / "recordings")
        )
        base.mkdir(exist_ok=True, parents=True)
        dst = output or base / (
            (self.profile + "-" if self.profile != "shifted" else "")
            + ("chart" + str(self.manual_seed) + "-" if self.manual_seed else "")
            + self.condition
            + "-"
            + str(self.seed)
            + (".npz" if not g.off or self.condition == "lose_rule_off" else "-off.npz")
        )
        meta = {
            "manual_seed": self.manual_seed,
            "profile": self.profile,
            "pads": list(PADS),
            "phases": self.phase_codes,
            "tactile_fields": ["time_s", "probe_N", "dot", "color", "direction", "key", "phase"],
            "robot": self.robot,
            "seed": self.seed,
            "plan": self.plan,
            "condition": self.condition,
            "off": sorted(g.off),
            "rate": self.game.rate,
            "version": mj.mj_versionString(),
            "start": self.start,
            "joints": [self.m.joint(i).name for i in range(self.m.njnt)],
            "qposadr": self.m.jnt_qposadr.tolist(),
            "dofadr": self.m.jnt_dofadr.tolist(),
            "qpos_size": np.diff(np.r_[self.m.jnt_qposadr, self.m.nq]).tolist(),
            "dof_size": np.diff(np.r_[self.m.jnt_dofadr, self.m.nv]).tolist(),
            "joint_type": self.m.jnt_type.tolist(),
            "actuators": [self.m.actuator(i).name for i in range(self.m.nu)],
            "robot_motors": [self.m.actuator(i).name for i in self.motor_ids],
            "encoder_joints": [
                self.m.joint(int(self.m.actuator_trnid[i, 0])).name for i in self.motor_ids
            ],
            "geoms": [self.m.geom(i).name for i in range(self.m.ngeom)],
            "body": [self.m.body(i).name for i in range(self.m.nbody)],
            "camera": [self.m.camera(i).name for i in range(self.m.ncam)],
        }
        cols = dict(
            zip(
                (
                    "t",
                    "qpos",
                    "qvel",
                    "ctrl",
                    "xpos",
                    "xquat",
                    "cam_xpos",
                    "cam_xmat",
                    "qfrc_applied",
                    "contacts",
                    "states",
                ),
                zip(*self.rows),
            )
        )
        if self.exposures:
            cols.update(
                zip(
                    (
                        "capture_t",
                        "capture_camera",
                        "capture_qpos",
                        "capture_qvel",
                        "capture_state",
                    ),
                    zip(*self.exposures),
                )
            )
        np.savez_compressed(
            dst,
            metadata=json.dumps(meta),
            events=json.dumps(g.events),
            cuff_tracks=json.dumps(self.cuff_tracks),
            tactile=np.asarray(self.tactile),
            controller_hz=100,
            motor_commands=np.asarray(self.controls_100),
            encoder_before=np.asarray(self.encoders_100),
            aim_log=np.asarray(self.aim_log),
            registration=json.dumps(self.hand.registrations),
            **cols,
        )

    def advance(self):
        d = self.d
        m = self.m
        if (
            self.auto
            and not self.a_lock
            and self.game.opened
            and not self.pending
            and self.gauge() >= 5
        ):
            self.queue_return()
        if self.pending:
            self._asynchronous_return()
        # A passive over-centre hinge: no torque aid until the tab actually moves.
        q = d.qpos[self.lid]
        d.qfrc_applied[self.f_lid] = min(1.60, 5.0 * (1.73 - q)) if q > 0.059 else -2.0 * q
        d.qfrc_applied[self.f_drift] = (
            0.166 * 3.6 * self.game.rate / 24
            if self.game.opened and "slider_drift" not in self.game.off
            else 0
        )
        if self.record:
            self.controls_100.append(d.ctrl[self.motor_ids].copy())
            self.encoders_100.append(d.qpos[self.encoder_ids].copy())
        mj.mj_step(m, d, nstep=4)
        self._force = float(d.sensordata[self.force_id])
        if self.mixed:
            self.arm["B"].observe_motion(self.period)
            self.distance += float(np.linalg.norm(d.joint("B_chassis").qvel[:2])) * self.period
            if d.body("C_pelvis").xpos[2] < 0.155:
                raise RuntimeError("reader fell")
        self.step += 1
        self.game.tick(self.period)
        before = self.game.direction
        self.edges.poll(d, self.game)
        if before != self.game.direction:
            self.circuit.show(self.game)
        if self.record:
            self.tactile.append(
                [
                    self.game.seconds,
                    self.force(),
                    self.hand.dot,
                    self.game.color,
                    self.game.direction,
                    self.pad_codes.get(self.hand.pressing, -1),
                    self.phase_codes[self.hand.phase],
                ]
            )
        if self.watcher is not None:
            self.watcher()
        if self.step % 5 == 0:
            if np.any(d.warning.number):
                raise RuntimeError("MuJoCo warning " + str(d.warning.number))
            self.logframe()
        if self.game.over:
            raise End()

    def set(self, role, action):
        self.role = role
        self.action = action

    def hold(self, seconds):
        for _ in range(round(seconds / self.period)):
            self.advance()

    # The standoff keeps the palm outside the hinged cover during a return.
    def queue_return(self):
        if self.pending:
            return
        p = self.goal["A"].copy()
        self.game.tell(
            "pause_for_service", gauge=self.gauge(), simultaneous=self.role != "A", seq=self.seq_no
        )
        for dest, seconds in [
            ((self.service_x, 0.065, 0.171), 0.81),
            ((self.service_x, 0.065, 0.078), 0.38),
            ((self.service_x, -0.054, 0.078), 0.52),
            ((self.service_x, -0.054, 0.078), 0.08),
            ((self.service_x, -0.054, 0.164), 0.30),
            ((self.service_x, -0.054, 0.164), 0.08),
        ]:
            target = np.array(dest)
            self.pending.append([p, target, 0, self.duration("A", p, target, seconds)])
            p = target
        self.goal["A"] = p

    def _asynchronous_return(self):
        a = self.pending[0]
        a[2] += 1
        self.arm["A"].command(self.arm["A"].ik(a[0] + (a[1] - a[0]) * self.blend(a[2] / a[3])))
        if a[2] >= a[3]:
            self.pending.pop(0)
            if not self.pending:
                self.game.tell("resume", gauge=self.gauge(), seq=self.seq_no)

    def free_hand(self):
        while self.pending:
            self.advance()

    def duration(self, r, p, dest, seconds):
        """Time-scale the path by its fastest joint, including the return from a prop."""
        reach = self.arm[r].ik
        rads = {"panda": 2.04, "ur5e": 2.74, "xarm7": 2.55}[self.model]
        waypoints = np.array([reach(p + (dest - p) * self.blend(f / 32)) for f in range(33)])
        omega = 32 * np.abs(np.diff(waypoints, axis=0)).max()
        seconds = max(seconds, omega / rads, 1.875 * np.linalg.norm(dest - p) / 0.88)
        return max(1, int(np.ceil(seconds / self.period)))

    def move(self, r, p, duration):
        if r == "A":
            self.free_hand()
        arm = self.arm[r]
        pos = self.goal[r]
        dest = np.asarray(p, dtype=float)
        delta = dest - pos
        n = self.duration(r, pos, dest, duration)
        for j in range(1, n + 1):
            f = j / n
            q = arm.ik(pos + delta * self.blend(f))
            arm.command(q)
            self.advance()
        self.goal[r] = dest

    def open(self):
        self.hand.align()
        self.set("A", "Lift the assisted cover")
        self.move("A", (0, -0.179, 0.22), 0.48)
        self.move("A", (0, -0.174, 0.167), 0.28)
        self.move("A", (0, -0.102, 0.206), 0.39)
        self.move("A", (0, -0.19, 0.27), 0.32)
        self.hold(0.38)

    def bank(self, slot, direction):
        x = self.slots[slot]
        s = 1 if direction == "up" else -1
        self.set("A", f"Channel {slot + 1} / {direction}")
        self.move("A", (x, -s * 0.052, 0.166), 0.55)
        self.move("A", (x, -s * 0.052, 0.078), 0.31)
        edge = {"panda": 0.013, "xarm7": 0.005, "ur5e": 0.010}[self.model]
        self.move("A", (x, s * edge, 0.078), 0.36)
        self.hold(0.06)
        self.move("A", (x, s * edge, 0.159), 0.27)
        self.hold(0.04)

    def press(self, direction, r="A"):
        if r == "A":
            self.free_hand()
            return self.hand.press(PADS[direction], direction)
        self.set(r, "Direction / " + direction)
        if self.mixed and r == "B":
            return self.mobile_press(direction)
        x, y = PADS[direction]
        if r == "B":
            self.move(r, (0.278, -0.046, 0.238), 0.65)
        self.move(r, (x, y, 0.155), 0.58)
        before = (self.game.direction, self.game.strikes)
        self.move(r, (x, y, 0.087), 0.27)
        self.hold(0.10)
        # Same helper controller on either side of the permission control.
        # It only observes the visible stage lamps and strike display.
        for z in (0.086, 0.085, 0.084, 0.0835):
            if (self.game.direction, self.game.strikes) != before:
                break
            self.move(r, (x, y, z), 0.07)
            self.hold(0.04)
        self.hold(0.06)
        self.move(r, (x, y, 0.163), 0.29)
        if r == "B":
            self.move(r, (0.278, -0.046, 0.238), 0.59)
            self.move(r, PARK[r], 0.65)
        self.hold(0.07)

    def service(self):
        self.set("A", "Return the rising slider")
        x = self.service_x
        self.move("A", (x, 0.065, 0.171), 0.78)
        self.move("A", (x, 0.065, 0.078), 0.35)
        self.move("A", (x, -0.054, 0.078), 0.48)
        self.hold(0.07)
        self.move("A", (x, -0.054, 0.164), 0.30)
        self.hold(0.06)

    def cue(self):
        self.free_hand()
        return self.hand.read()

    @staticmethod
    def blend(f):
        f = min(1.0, max(0.0, f))
        return f * f * f * (10.0 + f * (-15.0 + 6.0 * f))

    def mobile_press(self, direction):
        x, y = PADS[direction]
        pos = (y + (-0.060 if direction == "left" else 0.007), -1.81, -0.52)
        self.look(pos, 1.88, 0.965, 0.0)
        self.look(pos, 1.41, 0.949, 0.39 - x)
        before = (self.game.direction, self.game.strikes)
        self.look(pos, 0.88, 0.841, 0.39 - x)
        for level in (0.839, 0.837, 0.835, 0.833):
            if (self.game.direction, self.game.strikes) != before:
                break
            self.look(pos, 0.22, level, 0.39 - x)
        self.look(pos, 0.82, 0.96, 0.39 - x)
        self.look(pos, 1.33, 0.925, 0.0)

    def correct_view(self, error):
        self.set("B", "Re-centre from the lamp bearing")
        self.game.tell("realign_view", epoch=self.seq_no)
        self.aim_log.append((self.game.seconds, error))
        self.arm["B"].estimate[1] = fleet.DRIVE_STOPS["panel"] + 0.001 * error
        self.look("panel", 0.85)

    def look(self, name, duration=1.62, lift=0.92, extension=0.0):
        b = self.arm["B"]
        if not self.mixed:
            p = PARK["B"] if name == "signal" else (0.357, 0.169, 0.264)
            self.move("B", p, 0.48)
            self.hold(0.13)
        else:
            origin = b.q()
            current = self.d.ctrl[b.lift_id]
            ext = self.d.ctrl[b.ext_ids].copy()
            n = round(duration / self.period)
            for i in range(n):
                f = self.blend((i + 1) / (n * 0.73))
                b.command(b.track(name, (i + 1) / (n * 0.74), origin))
                self.d.ctrl[b.lift_id] = current + (lift - current) * f
                self.d.ctrl[b.ext_ids] = ext + (extension / 4 - ext) * f
                self.advance()
            while np.max(abs(self.d.ctrl[b.ids[:2]])) > 0.001:
                b.command([0.0, 0.0, *self.d.ctrl[b.ids][2:]])
                self.advance()
            self.hold(0.11)
        self.current_pose = name
        self.gaze = name if isinstance(name, str) else "side"

    def sign(self, name, duration):
        if self.mixed:
            c = self.arm["C"]
            q = c.posture(name)
            q0 = self.d.ctrl[c.ids].copy()
            n = round(duration / self.period)
            for j in range(n):
                c.command(q0 + (q - q0) * self.blend((j + 1) / n))
                self.advance()
        else:
            delta = {
                "left": (0, -0.074, 0),
                "right": (0, 0.074, 0),
                "down": (0, 0, -0.075),
                "up": (0, 0, 0.075),
                "read": (-0.076, 0.011, -0.064),
                "centre": (0, 0, 0),
                "check": (0, 0, 0.044),
            }
            self.move("C", np.add(PARK["C"], delta[name]), duration)
        self.corner = name

    def recover(self, kind):
        sign = 1 if kind == "lamp" else -1
        self.set("B", "Flick the ball at the " + kind)
        if self.mixed:
            here = 0.123 if sign > 0 else -0.152
            station = (here, -1.24 if sign > 0 else -1.89, -0.82)
            self.look(
                station,
                0.93 if sign > 0 and self.current_pose == "signal" else 1.78 if sign > 0 else 2.18,
            )
            # Returning across the bench brings the opposite finger housing
            # into play. Raise its strike 3 mm and allow a longer follow-through.
            strike = 0.849 if sign > 0 else 0.852
            follow = (0.305 if sign > 0 else -0.410, station[1], -0.80)
            self.look(station, 0.63, lift=strike)
            self.look(follow, 1.16, lift=strike)
            self.look(follow, 0.72, lift=0.92)
        else:
            if self.current_pose in ("lamp", "radio"):
                self.move("B", (0.333, 0.02, 0.27), 0.65)
            self.move("B", (0.39, 0.147 * sign, 0.184), 0.74)
            self.move("B", (0.39, 0.147 * sign, 0.083), 0.50)
            self.hold(0.06)
            self.move("B", (0.39, 0.324 * sign, 0.083), 0.50)
            self.hold(0.07)
            self.move("B", (0.39, 0.324 * sign, 0.178), 0.4)
        self.hold(0.12)
        self.current_pose = kind
        self.gaze = kind

    def warning(self, name):
        # Visible red fault-indicator telemetry, identical to the observer's HUD.
        return self.game.faults[name]
