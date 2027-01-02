"""The running level: physics, the robot, and the detectors. The detectors tell the rules what happened."""

import math

import mujoco
import numpy as np

from env import arms
from env import layout as lay
from env import scene
from env.detect import Presses, Push
from env.manual import BUTTON_COLORS, KEYS, STAGES, STRIP
from env.robot import CONTROL_S, Robot

LOOK_S = 0.010  # the detectors look this often
CUT_N = 40.0  # N on each blade. Our own number: the game has none. NOTES.md says what 30 and 50 change
SEEN_AT, SEEN_FAR = math.radians(58), 0.75  # something can be read when the line of sight meets its face less slanted than this, and from no farther away, in m
STRIPS = (None, *STRIP)
CAMERAS = ("robot/wrist", "bench")


class World:
    def __init__(self, plan, game, seen=False, cut_n=CUT_N):
        self.plan, self.game, self.cut_n = plan, game, cut_n
        kind = arms.this_robot()
        self.model = scene.finish(scene.build(plan, seen, kind).compile())
        self.data = mujoco.MjData(self.model)
        m = self.model
        self.q = {m.joint(j).name: m.joint(j).qposadr[0] for j in range(m.njnt)}
        self.drive = arms.Drive(kind, m, stand=(*(lay.PARKED if kind.wheels else lay.FOOT), 0.0), floor=lay.FLOOR)
        names = [m.body(m.geom_bodyid[g]).name for g in range(m.ngeom)]
        # who owns each geom, as bits of `touch` in the recording: 1 the robot, 2 the cutters, 3 the keys of Memory, 4 the button, 5 the turntable and its bomb, 0 everything else
        own = {"cutters": 2, "cutters near": 2, "cutters far": 2, "button": 4, "turntable": 5, "bomb": 5, **{f"key {i}": 3 for i in range(1, KEYS + 1)}}
        self.owner = np.array([1 if n.startswith("robot/") else own.get(n, 0) for n in names])
        self.standing = np.array([n.startswith("thing ") or n == "stand" or m.geom(g).name.startswith("table") for g, n in enumerate(names)])
        self.pushed = np.array([m.geom(g).name.startswith(("post", "spoke")) for g in range(m.ngeom)])  # the parts of the turntable that a hand may push
        self.fingers = np.array([m.geom_bodyid[g] in self.drive.fingers for g in range(m.ngeom)])
        self.blade = {m.geom("blade near").id: 0, m.geom("blade far").id: 1}
        self.wire_of = [k // 2 + 1 for k in range(m.nflex)]  # the soft parts come in pairs, from the top wire down
        self.bond = {k: m.eq(f"wire {k} joint").id for k in range(1, len(plan["slots"]) + 1)}
        self.wrist = m.body("robot/" + self.drive.hand.body).id
        self.robot = Robot(self)
        if kind.wheels:
            self.drive.set_base(self.data, *lay.AWAY)
        mujoco.mj_forward(m, self.data)
        self.keys, self.push = Presses(lay.KEY_COUNTS, lay.KEY_UP), Push(lay.BUTTON_COUNTS, lay.BUTTON_TRAVEL - lay.BUTTON_COUNTS)
        self.signs = self.things_to_read()
        self.rows, self.looks = [], 0
        self.hardest = {k: 0.0 for k in self.bond}  # the strongest press of both blades on each wire, in N
        self.parted = []  # (wire, N), in the order in which they were cut
        self.bumps = {}  # what the robot or the cutters touched without a reason, and in how many looks
        self.shove = 0.0  # the hardest push of the fingers on the turntable, in N

    # what the skills and the plans may read

    def yaw(self):
        """How far the turntable stands turned to the left. 0 is the front toward the robot."""
        return self.plan["table"][2] + float(self.data.qpos[self.q["turntable"]])

    def wire_lies(self, wire):
        """Where the middle of a wire is now, on the front of the bomb. The camera beside the hand shows it, also after a cut that only bent the wire."""
        m, half = self.model, 2 * (wire - 1)
        return lay.on_bomb(self.plan, *self.data.flexvert_xpos[m.flex_vertadr[half] + m.flex_vertnum[half] - 1], self.yaw())

    def things_to_read(self):
        """Everything on the bomb that tells the player something: name, the body it is fixed to, its middle and its direction in the frame of the bomb."""
        cells, out = self.plan["cells"], [("clock", (*lay.CELLS[lay.CLOCK_CELL], 0.008), (0, 0, 1))]
        for name, cell in cells.items():
            out.append((name, (*lay.CELLS[cell], 0.020), (0, 0, 1)))
        u, v = lay.CELLS[cells["button"]]
        out.append(("strip", (u + lay.STRIP_AT[0], v + lay.STRIP_AT[1], 0.008), (0, 0, 1)))
        return out + [((side, slot), *lay.side_place(side, slot)) for side, slot, _, _ in self.plan["sides"]]

    def sees(self, at, facing):
        """Whether one of the two cameras sees a place on the bomb: near enough, not too slanted, inside its picture, and with nothing in between."""
        m, d, yaw = self.model, self.data, self.yaw()
        at, facing = np.array(lay.place(self.plan, *at, yaw)) + 0.006 * np.array(lay.turned(*facing, yaw)), np.array(lay.turned(*facing, yaw))
        for name in CAMERAS:
            camera = m.camera(name).id
            way = at - d.cam_xpos[camera]
            far = float(np.linalg.norm(way))
            x, y, z = d.cam_xmat[camera].reshape(3, 3).T @ way
            slope = math.tan(math.radians(m.cam_fovy[camera]) / 2)
            if z > 0 or abs(y) > -z * slope or abs(x) > -z * slope * 16 / 9 or -float(way @ facing) / far < math.cos(SEEN_AT) or name != "bench" and far > SEEN_FAR:
                continue
            hit = mujoco.mj_ray(m, d, d.cam_xpos[camera], way / far, None, 1, m.cam_bodyid[camera] or -1, np.zeros(1, np.int32))
            if hit < 0 or hit > far - 0.002:
                return True
        return False

    def look(self):
        """What a player would read right now. Something that is turned away, or that the arm hides, is missing. Nothing in it tells what was pressed before."""
        seen, bomb, game, out = {name for name, at, facing in self.signs if self.sees(at, facing)}, self.plan["bomb"], self.game, {}
        if "clock" in seen:
            out["clock"], out["strikes"] = game.clock(), game.strikes
        if "wires" in seen:
            out["wires"] = {"colors": list(bomb["wires"]), "cut": sorted(game.cuts), "solved": "wires" in game.solved}
        if "button" in seen:
            out["button"] = {**bomb["button"], "solved": "button" in game.solved}
        if "strip" in seen:
            out["strip"] = game.strip()
        if "memory" in seen:
            view = game.view()
            out["memory"] = {"solved": "memory" in game.solved, **({} if view is None else {"stage": view["stage"], "display": view["display"], "labels": list(view["labels"])})}
        out["sides"] = {(side, slot): (kind, what) for side, slot, kind, what in self.plan["sides"] if (side, slot) in seen}
        return out

    def shown(self):
        """Everything on the bomb that can light up or change, as whole numbers. The recording keeps them, and look/ draws them."""
        game, view = self.game, self.game.view()
        minutes, seconds = game.clock().split(":")
        digits = [0] * (KEYS + 1) if view is None else [view["display"], *view["labels"]]
        stages = STAGES if "memory" in game.solved else game.stage - 1
        return [int(minutes), int(seconds[0]), int(seconds[1]), game.strikes, *(int(name in game.solved) for name in ("wires", "button", "memory")), STRIPS.index(game.strip()), *digits, stages, int(game.over and not game.completed)]

    def start(self):
        """The start as plain numbers, rounded to 1 mm."""
        bomb = self.plan["bomb"]
        return {"table": [round(v, 3) for v in self.plan["table"]], "stand": [round(v, 3) for v in self.plan["stand"]], "cells": self.plan["cells"], "serial": bomb["serial"], "batteries": bomb["batteries"],
                "indicators": bomb["indicators"], "wires": bomb["wires"], "button": bomb["button"], "memory": [[v["display"], *v["labels"]] for v in bomb["memory"][0]]}

    # one control step

    def step(self):
        self.robot.advance()
        m, d = self.model, self.data
        for _ in range(round(CONTROL_S / LOOK_S)):
            if d.qpos[self.q["pivot"]] > 0.06:  # while the blades close, every step of the physics counts
                for _ in range(round(LOOK_S / scene.STEP_S)):
                    mujoco.mj_step(m, d)
                    self.blades()
            else:
                mujoco.mj_step(m, d, nstep=round(LOOK_S / scene.STEP_S))
            self.game.tick(LOOK_S)
            self.detect()
            self.watch()
            self.looks += 1
            if self.looks % 5 == 1 or self.game.over:
                self.rows.append(self.row())
            if self.game.over:
                break
        if d.warning.number.sum():
            raise RuntimeError("MuJoCo warns that the physics became unstable")

    def blades(self):
        """A wire parts where both blades press on its middle with enough force. Otherwise it only bends, and still holds together."""
        d = self.data
        if not d.ncon:
            return
        geom, soft = d.contact.geom, d.contact.flex
        rows = np.flatnonzero((soft.max(axis=1) >= 0) & np.isin(geom.max(axis=1), list(self.blade)))
        press, force = {}, np.zeros(6)
        for c in rows:
            if d.contact.elem[c].max() < scene.WIRE["parts"] - 1:
                continue
            mujoco.mj_contactForce(self.model, d, int(c), force)
            press.setdefault(self.wire_of[int(soft[c].max())], [0.0, 0.0])[self.blade[int(geom[c].max())]] += float(force[0])
        for wire, sides in press.items():
            self.hardest[wire] = max(self.hardest[wire], min(sides))
            if min(sides) > self.cut_n and d.eq_active[self.bond[wire]]:
                d.eq_active[self.bond[wire]] = 0
                self.parted.append((wire, round(min(sides), 1)))
                self.game.cut(wire)

    def touching(self):
        """The pairs of owners that touch."""
        contact = self.data.contact
        pairs = self.owner[contact.geom[(contact.dist < 0.0005) & (contact.geom.min(axis=1) >= 0)]] if self.data.ncon else ()
        return {frozenset((int(a), int(b))) for a, b in pairs}

    def detect(self):
        game, d = self.game, self.data
        depth = float(d.qpos[self.q["button"]])
        change = self.push.step(depth)
        if change == "down":
            game.button_down()
        elif change == "up":
            game.button_up()
        together = self.keys.step({i: float(d.qpos[self.q[f"key {i}"]]) for i in range(1, KEYS + 1)})
        if together:
            game.keys(together)

    def without_reason(self, pairs):
        """What the robot or the cutters touch without a reason, among the pairs of shapes that touch."""
        owner, other = self.owner[pairs], pairs[:, ::-1]
        robot, finger = owner[:, ::-1] == 1, self.fingers[other]
        found = {
            "robot and bomb": (owner == 5) & robot & ~(self.pushed[pairs] & finger),
            "hand on a key or the button": np.isin(owner, (3, 4)) & robot & ~finger,
            "cutters and bomb": (owner == 5) & (owner[:, ::-1] == 2),
            "robot and table, stand, or things": self.standing[pairs] & robot,
        }
        return [name for name, where in found.items() if where.any()]

    def watch(self):
        """Counts what the robot or the cutters touch without a reason, in every action, and keeps the hardest push of a finger on a post of the turntable."""
        contact = self.data.contact
        pairs = contact.geom[contact.geom.min(axis=1) >= 0] if self.data.ncon else ()
        if not len(pairs):
            return
        for name in self.without_reason(pairs):
            self.bumps[name] = self.bumps.get(name, 0) + 1
        if (self.pushed[pairs] & self.fingers[pairs[:, ::-1]]).any():
            force, total = np.zeros(6), 0.0
            for c in np.flatnonzero((self.pushed[contact.geom] & self.fingers[contact.geom[:, ::-1]]).any(axis=1) & (contact.geom.min(axis=1) >= 0)):
                mujoco.mj_contactForce(self.model, self.data, int(c), force)
                total += float(force[0])
            self.shove = max(self.shove, total)

    def row(self):
        """What the recording keeps, 20 times a second."""
        now = self.touching()
        touch = sum(1 << owner for owner in range(6) if frozenset((1, owner)) in now)
        return self.game.seconds, self.data.qpos.copy(), self.data.ctrl.copy(), self.shown(), touch, self.robot.doing
