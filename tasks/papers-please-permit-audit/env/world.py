"""The running desk: physics, motors, detectors, and the traveller behind the glass, who pushes the drawer in and takes the papers out of it."""

import math

import mujoco
import numpy as np

from env import layout as lay
from env import scene
from env.detect import Held, in_visa
from env.robot import CONTROL_S, Robot

LOOK_S = 0.010  # the detectors look this often
PUSH, PUSH_PACE = 12.0, 0.18  # N and m/s, the hand of the traveller on the drawer
DIGIT = 0.006  # m, the height of the smallest printed letters that matter
SHARP = 8  # pixels that such a letter has to have in a picture of 1280 x 720
CONTACTS = ("fingers on passport", "fingers on permit", "fingers on red stamp", "fingers on green stamp", "fingers on drawer", "red stamp on passport", "green stamp on passport", "robot on something else")
STAND = {"permit": lay.PLATE + 0.001 + lay.PERMIT[2], "passport": lay.PLATE + 0.001 + 2 * lay.PERMIT[2] + lay.PASSPORT[2]}


class World:
    def __init__(self, plan, game, seen=False):
        self.plan, self.game = plan, game
        self.model = scene.build(seen).compile()
        self.data = mujoco.MjData(self.model)
        m = self.model
        self.arm_q = [m.joint(f"robot/joint{i}").qposadr[0] for i in range(1, 8)]
        self.finger_q = [m.joint(f"robot/finger_joint{i}").qposadr[0] for i in (1, 2)]
        self.motors = [m.actuator(f"robot/actuator{i}").id for i in range(1, 9)]
        self.q = {name: m.joint(name).qposadr[0] for name in ("drawer", "bar", "red", "green", "permit", "passport")}
        self.v = {name: m.joint(name).dofadr[0] for name in self.q}
        self.geom = {name: m.geom(name).id for name in ("passport", "permit", "drawer", "red pad", "green pad")}
        self.body_of = [m.body(m.geom_bodyid[g]).name for g in range(m.ngeom)]
        self.robot = Robot(self)
        for at, value in zip(self.arm_q, self.robot.joints):
            self.data.qpos[at] = value
        self.data.qpos[self.finger_q] = 0.04
        self.command(self.robot.joints, self.robot.fingers)
        self.state, self.since = "outside", 0.0  # outside, coming, desk
        self.pause = plan["drawer_first"]
        self.ink = []  # color, x, y on the passport, for the pictures
        self.down = {color: Held(0.05, 0.05) for color in lay.STAMPS}
        self.out = Held(0.30, 0.0)
        self.open = Held(0.30, 0.10)
        self.rows, self.looks = [], 0
        self.lay_down()
        mujoco.mj_forward(self.model, self.data)

    # what the skills and the plans read

    def command(self, joints, fingers):
        self.data.ctrl[self.motors] = [*joints, fingers]

    def pose_of(self, paper):
        """The true place of a paper: x, y, z of its middle, and its heading."""
        at = self.q[paper]
        x, y, z, w, a, b, c = self.data.qpos[at:at + 7]
        return float(x), float(y), float(z), math.atan2(2 * (w * c + a * b), 1 - 2 * (b * b + c * c))

    def drawer_out(self):
        return float(self.data.qpos[self.q["drawer"]])

    def bar_out(self):
        return float(self.data.qpos[self.q["bar"]])

    def at_desk(self):
        return self.state == "desk"

    def read(self, paper):
        """What is printed on a paper, and None unless a camera of the robot or of the desk can see all of it right now, sharp enough to read."""
        if self.state == "outside" or not any(self.sees(camera, paper) == 1.0 for camera in ("desk", "robot/wrist")):
            return None
        return self.game.travellers[self.game.turn][paper]

    def sees(self, camera, paper, sharp=SHARP):
        """The share of the printed places of a paper that a camera sees. A ray from the camera has to meet this paper first."""
        m, d = self.model, self.data
        cam, geom = m.camera(camera).id, self.geom[paper]
        eye, axes = d.cam_xpos[cam], d.cam_xmat[cam].reshape(3, 3)
        tall = math.tan(math.radians(m.cam_fovy[cam]) / 2)
        turned, middle, half = d.geom_xmat[geom].reshape(3, 3), d.geom_xpos[geom], m.geom_size[geom]
        places = lay.text_points(half)
        if turned[2, 2] < 0.5:  # it does not lie with its printed side up
            return 0.0
        first, count = np.zeros(1, np.int32), 0
        for a, b in places:
            way = middle + turned @ (a, b, half[2]) - eye
            right, up, back = axes.T @ way
            if back > -0.05 or abs(up / back) > tall or abs(right / back) > tall * 16 / 9 or 360 / tall * DIGIT / -back < sharp:
                continue
            far = mujoco.mj_ray(m, d, eye, way, np.array([1, 1, 1, 1, 0, 1], np.uint8), 1, -1, first)
            count += far >= 0 and first[0] == geom
        return count / len(places)

    def start(self):
        """The start as plain numbers, rounded to 1 mm."""
        out = {"today": self.plan["today"], "drawer_first": self.plan["drawer_first"]}
        out["travellers"] = [[t["passport"]["number"], t["permit"]["number"], *np.round(t["passport_at"], 3).tolist()] for t in self.plan["travellers"]]
        return out

    # the traveller

    def lay_down(self):
        """The next traveller lays two papers into the drawer on the far side of the glass. This is the only moment at which papers are placed."""
        d, traveller = self.data, self.plan["travellers"][self.game.turn]
        d.qpos[self.q["drawer"]], d.qvel[self.v["drawer"]] = lay.DRAWER_OUT, 0.0
        for paper in ("permit", "passport"):
            x, y, turn = traveller[f"{paper}_at"]
            at, v = self.q[paper], self.v[paper]
            d.qpos[at:at + 7] = [x + lay.DRAWER_OUT, y, STAND[paper], math.cos(turn / 2), 0, 0, math.sin(turn / 2)]
            d.qvel[v:v + 6] = 0.0
        self.ink = []

    def in_drawer(self, paper):
        x, y, z, _ = self.pose_of(paper)
        near, far, wide = lay.DRAWER
        return near < x - self.drawer_out() < far and abs(y) < wide and lay.PLATE < z < 0.05

    def traveller(self, dt):
        """Pushes the drawer in when the papers lie in it, and takes them when it comes back."""
        d, out = self.data, self.drawer_out()
        d.qfrc_applied[self.v["drawer"]] = 0.0
        self.since += dt
        if self.state == "outside" and self.since >= self.pause:
            self.state, self.since = "coming", 0.0
        if self.state == "coming":
            goal = -min(PUSH_PACE, 0.4 * self.since, 4.0 * out + 0.01)
            d.qfrc_applied[self.v["drawer"]] = max(-PUSH, min(PUSH, 60.0 * (goal - d.qvel[self.v["drawer"]]) - 1.2))
            if out < 0.0015:
                self.state, self.since = "desk", 0.0
                self.game.happen("papers_arrive")
        elif self.state == "desk" and self.out.step(dt, out > lay.DRAWER_OUT - 0.004) == "began":
            reason = self.game.takes(all(self.in_drawer(p) for p in ("passport", "permit")))
            if reason:
                self.game.happen("papers_refused", reason=reason)
            else:
                self.game.happen("handed_back")
                if not self.game.over:
                    self.lay_down()
            self.pause = 1.0
            self.state, self.since, self.out = "outside", 0.0, Held(0.30, 0.0)
            self.down = {color: Held(0.05, 0.05) for color in lay.STAMPS}
            self.open = Held(0.30, 0.10)

    # one control step

    def step(self):
        self.robot.advance()
        for _ in range(round(CONTROL_S / LOOK_S)):
            self.traveller(LOOK_S)
            if not self.game.over:
                mujoco.mj_step(self.model, self.data, nstep=round(LOOK_S / scene.STEP_S))
                self.game.tick(LOOK_S)
                self.detect(LOOK_S)
            self.looks += 1
            if self.looks % 5 == 1 or self.game.over:
                self.rows.append(self.row())
            if self.game.over:
                break
        if self.data.warning.number.sum():
            raise RuntimeError("MuJoCo warns that the physics became unstable")

    def touching(self):
        pairs = self.data.contact.geom[self.data.contact.dist < 0.0005] if self.data.ncon else ()
        return {frozenset((int(a), int(b))) for a, b in pairs}

    def met(self):
        """What touches what right now, for each name in CONTACTS."""
        out = dict.fromkeys(CONTACTS, False)
        short = lambda body: "fingers" if body.endswith("_finger") else "robot" if body.startswith("robot/") else f"{body} stamp" if body in lay.STAMPS else body
        for pair in self.touching():
            bodies = [self.body_of[g] for g in pair]
            first, second = sorted(map(short, bodies), key=lambda body: body not in ("fingers", "robot"))
            if first in ("fingers", "robot") and second in ("fingers", "robot"):
                continue
            name = next((name for name in (f"{first} on {second}", f"{second} on {first}") if name in out), None)
            if name:
                out[name] = True
            elif first in ("fingers", "robot"):
                out["robot on something else"] = True
        return out

    def detect(self, dt):
        pairs = self.touching()
        for color, held in self.down.items():
            pad = self.geom[f"{color} pad"]
            if held.step(dt, frozenset((pad, self.geom["passport"])) in pairs) == "began":
                turned = self.data.geom_xmat[self.geom["passport"]].reshape(3, 3)
                x, y, _ = turned.T @ (self.data.geom_xpos[pad] - self.data.geom_xpos[self.geom["passport"]])
                self.ink.append([color, round(float(x), 4), round(float(y), 4)])
                inside = in_visa(x, y, lay.VISA, lay.PAD)
                self.game.happen("stamped" if inside else "stamp_missed", color=color, x_mm=round(1000 * float(x), 1), y_mm=round(1000 * float(y), 1))
        if self.state == "desk":
            (px, py, pz, pt), (qx, qy, _, qt) = self.pose_of("passport"), self.pose_of("permit")
            change = self.open.step(dt, lay.covered((px, py, pt), (qx, qy, qt)) == 0)
            if change:
                self.game.happen("permit_uncovered" if change == "began" else "passport_back")

    def row(self):
        """What the recording keeps, 20 times a second."""
        d = self.data
        met = self.met()
        return [met[name] for name in CONTACTS], self.game.seconds, d.qpos.copy(), d.ctrl.copy(), self.game.turn, [list(mark) for mark in self.ink], self.robot.doing, self.game.score, self.game.right
