"""What comes at 22:00: the horde, played on from the last moment of an evening. Only for films. It changes no score and no result.

It is a model of its own, which starts from the wall as the evening left it. A zombie is a puppet: its hips are driven over the
ground by a force with a limit, its limbs by motors with a limit, and it cannot fall over. What is real contact: a hand that
hits a board, a body that is stopped by what stands, and boards that fall. A hit that lands takes points from the block. When
a board is out of points, its nails let go, and physics does the rest. Nothing is set to a place.

The numbers of this file are ours, see RULES.md. That zombies go for blocks with holes first is our assumption.
"""
import json
import math
from pathlib import Path

import mujoco
import numpy as np

from env.layout import LEDGE, LEDGE_DEEP, PANEL, PITCH, WALL_Y, YARD, boards, stakes

FILES = Path(__file__).resolve().parent / "zombies"
ABOUT = json.loads((FILES / "zombies.json").read_text(encoding="utf-8"))
STEP = 0.002  # s
HIT, EVERY = 20.0, 1.15  # points that a hit takes from a block, and s between two hits of one zombie
WHOLE = 500.0  # points of a block, as in rules.py
WALK, PUSH, TURN = 1.05, 420.0, 90.0  # m/s, N, Nm
LEAST = 0.5  # m/s, how fast a hand must be to count as a hit
PARENT = {"pelvis": None, "chest": "pelvis", "head": "chest", **{f"{a}.{s}": (f"{b}.{s}" if b not in ("chest", "pelvis") else b) for s in "LR" for a, b in
          (("upperarm", "chest"), ("lowerarm", "upperarm"), ("hand", "lowerarm"), ("thigh", "pelvis"), ("shin", "thigh"), ("foot", "shin"))}}
MASS = {"pelvis": 11, "chest": 28, "head": 5, "upperarm": 2.2, "lowerarm": 1.4, "hand": .6, "thigh": 8, "shin": 3.6, "foot": 1.1}
FORCE = {"chest": 160, "head": 25, "upperarm": 75, "lowerarm": 45, "hand": 12, "thigh": 190, "shin": 130, "foot": 50}  # Nm
KP = {"chest": 900, "head": 90, "upperarm": 260, "lowerarm": 150, "hand": 25, "thigh": 1400, "shin": 800, "foot": 160}
KINDS = tuple(ABOUT)
GRAIN = 'friction=".7 .01 .001"'


def between(a, b):
    """The smallest turn that takes direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / max(1 + c, 1e-6)


def angles(r):
    """A turn as angles about y, then x, then z, as the three hinges of a joint stand."""
    return math.atan2(r[0, 2], r[2, 2]), math.asin(max(-1, min(1, -r[1, 2]))), math.atan2(r[1, 0], r[1, 1])


def tilt(pitch=0.0, roll=0.0, yaw=0.0):
    a, b, c, d, e, f = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll), math.cos(yaw), math.sin(yaw)
    return np.array([[a, 0, b], [0, 1, 0], [-b, 0, a]]) @ np.array([[1, 0, 0], [0, c, -d], [0, d, c]]) @ np.array([[e, -f, 0], [f, e, 0], [0, 0, 1]])


def skin(kind, part, name, prefix):
    """A file with one skin, as MuJoCo reads it. Its bones are the bodies of one zombie."""
    z = np.load(FILES / f"{kind}.npz")
    v, t, f, w = (z[f"{part}:{k}"] for k in "vtfw")
    out = [np.array([len(v), len(t), len(f), sum(w[:, b].max() > 1e-4 for b in range(w.shape[1]))], "<i4").tobytes(), v.astype("<f4").tobytes(), t.astype("<f4").tobytes(), f.astype("<i4").tobytes()]
    for b, bone in enumerate(ABOUT[kind]["joints"]):
        on = np.flatnonzero(w[:, b] > 1e-4)
        if len(on):
            out += [(prefix + bone).encode().ljust(40, b"\0"), np.array([*ABOUT[kind]["joints"][bone], 1, 0, 0, 0], "<f4").tobytes(), np.array([len(on)], "<i4").tobytes(), on.astype("<i4").tobytes(), w[on, b].astype("<f4").tobytes()]
    return b"".join(out)


class Zombie:
    """One puppet: where it goes, how it walks, and how it strikes."""
    def __init__(self, k, kind, start, goal, rng, block=None):
        self.k, self.kind, self.p = k, kind, f"z{k}_"
        a = ABOUT[kind]
        self.j = {b: np.array(q) for b, q in a["joints"].items()}
        self.ends = {b: np.array(q) for b, q in a["ends"].items()}
        self.start, self.way, self.block = np.array(start, float), [np.array(q, float) for q in goal], block
        self.heading = math.atan2(*(self.way[0] - self.start)[::-1])
        self.phase, self.pace = rng.uniform(0, 1), rng.uniform(.85, 1.15)
        self.limp, self.reach, self.lean, self.droop = rng.uniform(.25, .8), rng.uniform(-.1, .25), rng.uniform(.10, .24), rng.uniform(-.25, .25)
        self.side, self.clock, self.hits, self.mode = int(rng.integers(2)), rng.uniform(0, EVERY), 0, "walk"
        self.drop = .035 + .02 * rng.random()  # m, how far the knees are bent at all times
        self.armed, self.aim, self.gap = False, None, None  # the blow is not spent yet, the place it goes to (along the wall, height), and the middle of the gap

    # --- the body --------------------------------------------------------------
    def xml(self):
        j, p = self.j, self.p
        skins = f'contype="0" conaffinity="0" group="3"'
        limb = lambda a, b, r, more: f'<geom type="capsule" size="{r}" fromto="{" ".join(f"{q:.4f}" for q in (*a, *b))}" mass="0" {more}/>'
        solid = f'contype="2" conaffinity="1" group="3" {GRAIN}'

        def body(name):
            kind, at = name.split(".")[0], j[name] - (j[PARENT[name]] if PARENT[name] else np.array([0, 0, 0]))
            kids = "".join(body(c) for c in PARENT if PARENT[c] == name)
            m = MASS[kind]
            out = f'<inertial pos="0 0 0" mass="{m}" diaginertia="{.012 * m} {.012 * m} {.012 * m}"/>'
            if name == "pelvis":
                x, y = self.start
                out = (f'<joint name="{p}x" type="slide" axis="1 0 0"/><joint name="{p}y" type="slide" axis="0 1 0"/><joint name="{p}z" type="slide" axis="0 0 1"/><joint name="{p}yaw" axis="0 0 1"/>' + out
                       + f'<geom name="{p}hip" type="sphere" size=".125" mass="0" {solid}/>')
                return f'<body name="{p}pelvis" pos="{x} {y} {j[name][2]}" gravcomp="1">{out}{kids}</body>'
            for axis, v in (("y", "0 1 0"), ("x", "1 0 0"), ("z", "0 0 1")):
                out += f'<joint name="{p}{name}:{axis}" axis="{v}" damping="1.5" armature=".05"/>'
            tip = {"upperarm": "lowerarm", "lowerarm": "hand", "thigh": "shin", "shin": "foot"}.get(kind)
            if tip:
                end = j[f"{tip}.{name[-1]}"] - j[name]
                out += limb(end * .1, end * .95, {"upperarm": .042, "lowerarm": .034, "thigh": .06, "shin": .045}[kind], solid if kind in ("upperarm", "lowerarm", "shin") else skins)
            elif kind == "hand":
                out += f'<geom name="{p}{name}" type="capsule" size=".042" fromto="0 0 0 {" ".join(f"{q:.4f}" for q in (self.ends[name] - j[name]) * .75)}" mass="0" {solid}/>'
            elif kind == "foot":
                out += limb(np.array([0, 0, -.03]), np.array([.12, 0, -.045]), .03, solid)
            elif kind == "chest":
                out += f'<geom name="{p}trunk" type="capsule" size=".115" fromto="0 -.05 {j["upperarm.L"][2] - j[name][2] - .08:.3f} 0 .05 {j["upperarm.L"][2] - j[name][2] - .08:.3f}" mass="0" {solid}/>'
            elif kind == "head":
                out += f'<geom type="sphere" size=".10" pos=".03 0 .17" mass="0" {solid}/>'
            return f'<body name="{p}{name}" pos="{" ".join(f"{q:.5f}" for q in at)}" gravcomp="1">{out}{kids}</body>'
        return body("pelvis")

    def motors(self):
        p = self.p
        out = [f'<motor name="{p}x" joint="{p}x"/><motor name="{p}y" joint="{p}y"/><position name="{p}z" joint="{p}z" kp="60000" kv="4000"/><motor name="{p}yaw" joint="{p}yaw"/>']
        for b in PARENT:
            kind = b.split(".")[0]
            if kind != "pelvis":
                out += [f'<position name="{p}{b}:{a}" joint="{p}{b}:{a}" kp="{KP[kind]}" kv="{KP[kind] * .09:.1f}" forcerange="{-FORCE[kind]} {FORCE[kind]}"/>' for a in "yxz"]
        return "".join(out)

    def deformable(self):
        return "".join(f'<skin name="{self.p}{q}" file="{self.kind}_{q}_{self.k}.skn" material="{self.kind}_{"eye" if q.startswith("eye") else q}"/>' for q in ABOUT[self.kind]["parts"])

    def files(self):
        return {f"{self.kind}_{q}_{self.k}.skn": skin(self.kind, q, q, self.p) for q in ABOUT[self.kind]["parts"]}

    def bind(self, m):
        self.a = {n: m.actuator(f"{self.p}{n}").id for n in ("x", "y", "z", "yaw")}
        self.ab = {b: [m.actuator(f"{self.p}{b}:{a}").id for a in "yxz"] for b in PARENT if b != "pelvis"}
        self.qa = {n: int(m.joint(f"{self.p}{n}").qposadr[0]) for n in ("x", "y", "z", "yaw")}
        self.va = {n: int(m.joint(f"{self.p}{n}").dofadr[0]) for n in ("x", "y", "z", "yaw")}
        self.hands = {m.geom(f"{self.p}hand.{s}").id: m.body(f"{self.p}hand.{s}").id for s in "LR"}

    # --- what it does -----------------------------------------------------------
    def leg(self, side, phase, stride, lift):
        """Turns of thigh, shin, and foot, so that the foot rests on the ground while the body moves over it."""
        s, j = ".L" if side == 0 else ".R", self.j
        phase %= 1.0
        if phase < .6:  # the foot stands
            ahead, up = stride * (.5 - phase / .6), 0.0
        else:
            q = (phase - .6) / .4
            ahead, up = stride * (-.5 + q * q * (3 - 2 * q)), lift * math.sin(math.pi * q)
        hip, knee, ankle = j["thigh" + s], j["shin" + s], j["foot" + s]
        a, b = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
        goal = np.array([ahead + .02, (ankle - hip)[1] * .55, ankle[2] - hip[2] + up + self.drop])
        far = min(np.linalg.norm(goal), (a + b) * .9995)
        goal = goal / np.linalg.norm(goal)
        bend = math.acos(max(-1, min(1, (a * a + far * far - b * b) / (2 * a * far))))
        front = np.array([1.0, 0, 0]) - goal[0] * goal
        front /= np.linalg.norm(front)
        upper = goal * math.cos(bend) + front * math.sin(bend)
        lower = goal * far - upper * a
        ru, rl = between(knee - hip, upper), between(ankle - knee, lower)
        foot = tilt(.45 * max(0, math.sin(math.pi * (phase - .55) / .45)) if phase > .55 else 0)
        return {"thigh" + s: ru, "shin" + s: ru.T @ rl, "foot" + s: rl.T @ foot}

    def arm(self, side, chest, upper, lower, hand=None):
        """Turns of one arm from the directions of its two parts, seen from the hips."""
        s, j = ".L" if side == 0 else ".R", self.j
        flip = np.array([1, 1 if side == 0 else -1, 1])
        ru = between(j["lowerarm" + s] - j["upperarm" + s], np.array(upper, float) * flip)
        rl = between(j["hand" + s] - j["lowerarm" + s], np.array(lower, float) * flip)
        return {"upperarm" + s: chest.T @ ru, "lowerarm" + s: ru.T @ rl, "hand" + s: tilt(pitch=hand or 0)}

    def act(self, d, dt, ground, crowd):
        """Sets the motors for the next moment."""
        at = np.array([self.start[0] + d.qpos[self.qa["x"]], self.start[1] + d.qpos[self.qa["y"]]])
        yaw, v = d.qpos[self.qa["yaw"]], np.array([d.qvel[self.va["x"]], d.qvel[self.va["y"]]])
        to = self.way[0] - at if self.way else np.zeros(2)
        far = float(np.hypot(*to))
        if self.mode == "walk" and self.way and far < (.25 if len(self.way) > 1 else .10):
            self.way.pop(0)
            if not self.way and self.block is not None and self.front:
                self.mode = "strike"
        want = to / max(far, 1e-6) * WALK * self.pace * min(1, far / .25) if self.way else np.zeros(2)
        if self.mode == "strike" and self.aim is not None:  # a step to the side, to the next board that still hangs
            want = np.clip(2.0 * (np.array([self.aim[0], WALL_Y + .60]) - at), -.5, .5)
        if self.mode == "walk" and self.way:
            for q in crowd:  # room for the others
                gap = at - q
                n = float(np.hypot(*gap))
                if 1e-6 < n < .75:
                    want = want + gap / n * 1.1 * (.75 - n)
            if self.block is None and abs(at[1] - WALL_Y) < .8:  # in the gap: to the middle of it
                want[0] = np.clip(3 * (self.gap - at[0]), -.8, .8)
        turn = math.atan2(-1, 0) if self.mode == "strike" else math.atan2(want[1], want[0]) if np.hypot(*want) > .2 else self.heading
        self.heading = turn
        off = (turn - yaw + math.pi) % (2 * math.pi) - math.pi
        push = np.clip(900 * (want - v), -PUSH, PUSH)
        d.ctrl[self.a["x"]], d.ctrl[self.a["y"]] = push
        d.ctrl[self.a["yaw"]] = float(np.clip(160 * off - 32 * d.qvel[self.va["yaw"]], -TURN, TURN))
        ahead = float(v @ [math.cos(yaw), math.sin(yaw)])
        stride = .62 * min(1, abs(ahead) / .7)
        self.phase += ahead * dt * .6 / max(stride, .25) if stride > .05 else 0
        swing = 2 * math.pi * self.phase
        d.ctrl[self.a["z"]] = ground(*at) - self.drop + .012 * math.cos(2 * swing)
        pose = {**self.leg(0, self.phase, stride, .09 * min(1, stride / .3)), **self.leg(1, self.phase + .5, stride, .09 * (1 - self.limp) * min(1, stride / .3) + .01)}
        if self.mode == "strike":
            self.clock += dt
            q = self.clock / EVERY
            if q >= 1:
                self.clock, self.side, q, self.armed = 0.0, 1 - self.side, 0.0, True
            blow = q * q * (3 - 2 * q) if q < .55 else 1 - min(1, (q - .55) / .13) if q < .8 else 0  # slowly up, and fast down
            twist = (1 if self.side == 0 else -1) * (.30 * blow - .22 * (q >= .6))
            chest = tilt(.16 + .10 * (q >= .6) - .14 * blow, 0, twist)
            up, low = np.array([.35, .30, .88]), np.array([.10, .05, .99])  # the arm drawn back
            low_by = np.clip((1.22 if self.aim is None else self.aim[1]) - 1.30, -.60, .0) / .62
            down, out = np.array([.93, .10, -.05 + low_by]), np.array([.97, -.06, -.12 + low_by])  # the arm at the wall
            rest, flat = np.array([.72, .25, -.60]), np.array([.90, -.08, .42])  # the other hand leans on the boards
            hitting = self.arm(self.side, chest, down + (up - down) * blow, out + (low - out) * blow, .2)
            pose.update(hitting | self.arm(1 - self.side, chest, rest, flat, -.9))
            head = chest.T @ tilt(.12 + .1 * math.sin(3 * self.clock), self.droop, 0)
        else:
            chest = tilt(self.lean + .03 * math.sin(2 * swing), .06 * math.sin(swing) + .3 * self.droop, .10 * math.sin(swing))
            sway = .10 * math.sin(swing)
            pose.update(self.arm(0, chest, (.86, .28, -.35 + self.reach + sway), (.97, -.05, .02 + self.reach - sway), .35))
            pose.update(self.arm(1, chest, (.80, .30, -.52 - self.reach - sway), (.95, -.02, -.12 + sway), .5))
            head = chest.T @ tilt(.04 + .05 * math.sin(swing), self.droop, .12 * math.sin(.5 * swing))
        pose["chest"], pose["head"] = chest, head
        for b, r in pose.items():
            d.ctrl[self.ab[b]] = angles(r)


class Paths:
    """Ways around what stands in the yard and in front of it, on a grid of 0.1 m."""
    CELL, ROOM = 0.1, 0.32  # m, m: half as wide as a zombie, and a little more

    def __init__(self, m, d):
        self.x, self.y = np.arange(-7, 7.01, self.CELL), np.arange(-3, 12.01, self.CELL)
        only, hit = np.array([0, 0, 0, 0, 1, 0], np.uint8), np.zeros(1, np.int32)
        full = np.array([[mujoco.mj_ray(m, d, np.array([x, y, 1.45]), np.array([0, 0, -1.0]), only, 1, -1, hit) >= 0 for y in self.y] for x in self.x])
        r = math.ceil(self.ROOM / self.CELL)
        self.shut = full.copy()
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                if math.hypot(i, j) * self.CELL <= self.ROOM:
                    self.shut |= np.roll(full, (i, j), (0, 1))

    def cell(self, p):
        """The open cell next to a place."""
        gx, gy = np.meshgrid(self.x, self.y, indexing="ij")
        far = np.hypot(gx - p[0], gy - p[1]) + 1e3 * self.shut
        return tuple(int(q) for q in np.unravel_index(far.argmin(), far.shape))

    def way(self, a, b):
        """Places to walk through from a to b, without those that lie on a straight line."""
        from heapq import heappop, heappush
        start, goal = self.cell(a), self.cell(b)
        open_, came, cost = [(0.0, start)], {start: None}, {start: 0.0}
        while open_:
            _, c = heappop(open_)
            if c == goal:
                break
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = (c[0] + i, c[1] + j)
                if not (0 <= n[0] < len(self.x) and 0 <= n[1] < len(self.y)) or self.shut[n]:
                    continue
                new = cost[c] + math.hypot(i, j)
                if new < cost.get(n, 1e9):
                    cost[n], came[n] = new, c
                    heappush(open_, (new + math.hypot(n[0] - goal[0], n[1] - goal[1]), n))
        if goal not in came:
            return [np.array(b, float)]
        line, c = [], goal
        while c:
            line.append(np.array([self.x[c[0]], self.y[c[1]]]))
            c = came[c]
        line.reverse()
        free = lambda p, q: not any(self.shut[int(round((u[0] - self.x[0]) / self.CELL)), int(round((u[1] - self.y[0]) / self.CELL))] for u in np.linspace(p, q, max(2, int(np.hypot(*(q - p)) / .05))))
        out, k = [], 0
        while k < len(line) - 1:
            far = max((n for n in range(k + 1, len(line)) if free(line[k], line[n])), default=k + 1)
            out.append(line[far])
            k = far
        return out


class Horde:
    """The wall at 22:00 and those who come. `missing` are the points that each damaged block still lacks."""
    def __init__(self, lay, missing, robot, seed=0, count=7, ground=None, solids=()):
        rng = np.random.default_rng([11, seed])
        self.lay, self.spots = lay, [lay["modules"][k] for k in lay["damaged"]]
        self.points = [WHOLE - q for q in missing]
        self.start_points = list(self.points)
        self.ground = ground or (lambda x, y: 0.0)
        self.seconds, self.events = 0.0, []
        weak = sorted((n for n, q in enumerate(missing) if q > 0), key=lambda n: self.points[n]) or list(range(len(missing)))
        whole = not any(missing)
        # who goes where: two at a block, at the weakest blocks first
        first = weak if not whole else [2, 3]
        near = sorted((n for n in range(len(missing)) if n not in first), key=lambda n: min(abs(self.spots[n] - self.spots[k]) for k in first))
        order = [n for n in [*first, *near] for _ in range(2)][:count]
        self.zombies, seats = [], {}
        for k, n in enumerate(order):
            seat = seats[n] = seats.get(n, -1) + 1
            x, off = self.spots[n], (-.24, .24, 0)[seat % 3]
            start = (x + off * 2 + rng.uniform(-.5, .5), WALL_Y + 4.2 + .9 * seat + rng.uniform(0, 1.2))
            inside = (-.6 + (k % 4 - 1.5) * .8, -1.2 - .6 * (k % 2))  # the door of the house
            z = Zombie(k, KINDS[k % len(KINDS)], start, [(x + off, WALL_Y + .62 + .8 * (seat // 2))], rng, n)
            z.front, z.inside, z.side_of = seat < 2, inside, off
            self.zombies.append(z)
        self.robot = robot
        text, files = self.xml(solids)
        self.m = mujoco.MjModel.from_xml_string(text, files)
        fill(self.m)
        self.d = mujoco.MjData(self.m)
        for z in self.zombies:
            z.bind(self.m)
            self.d.qpos[z.qa["yaw"]] = z.heading
            self.d.qpos[z.qa["z"]] = self.ground(*z.start)
        m = self.m
        self.held = {n: [(m.equality(f"hold:{name}").id, m.body(name).id, name) for name in names] for n, names in self.names.items()}
        self.block_of = {b: n for n, rows in self.held.items() for _, b, _ in rows}
        self.hand_of = {g: (z, b) for z in self.zombies for g, b in z.hands.items()}
        mujoco.mj_forward(self.m, self.d)
        self.paths = Paths(self.m, self.d)
        for z in self.zombies:
            i, j = self.paths.cell(z.start)
            self.d.qpos[z.qa["x"]], self.d.qpos[z.qa["y"]] = np.array([self.paths.x[i], self.paths.y[j]]) - z.start  # not in a tree
            z.way = self.paths.way(z.start, z.way[0])
        for _ in range(150):  # the limbs take their places before the first picture
            self.step(settle=True)

    def xml(self, solids):
        lay, out, self.names = self.lay, [], {}
        hard, wood = f'contype="1" conaffinity="2" group="4"', f'contype="1" conaffinity="7" group="3" {GRAIN}'
        west, east = YARD[0] - .4, YARD[1] + .4
        edges = sorted([west, east] + [x + s * PITCH / 2 for x in self.spots for s in (-1, 1)])
        for a, b in zip(edges[::2], edges[1::2]):  # the sound parts of the wall, with its posts
            if b - a > .01:
                out.append(f'<geom type="box" size="{(b - a) / 2 + .05} .06 .9" pos="{(a + b) / 2} {WALL_Y + .05} .9" {hard}/>')
        for x in self.spots:
            out += [f'<geom type="box" size=".05 .05 .95" pos="{x + s * PITCH / 2} {WALL_Y + .072} .95" {hard}/>' for s in (-1, 1)]
        for a, b, thick in stakes(lay):
            out.append(f'<geom type="capsule" size="{thick}" fromto="{" ".join(map(str, (*a, *b)))}" {hard}/>')
        sx, sy = lay["store"]
        out.append(f'<geom type="box" size=".42 .24 .3" pos="{sx} {sy} .3" {hard}/><geom type="cylinder" size=".27 .8" pos="{self.robot[0]} {self.robot[1]} .8" {hard}/>')
        for s in solids:
            where = f'fromto="{" ".join(map(str, s["ends"]))}"' if "ends" in s else f'pos="{" ".join(map(str, s["pos"]))}" xyaxes="{" ".join(map(str, s["axes"]))}"'
            out.append(f'<geom type="{s["kind"]}" size="{" ".join(map(str, s["size"]))}" {where} {hard}/>')
        holds = []

        def loose(name, pos, half, n, mass):
            out.append(f'<body name="{name}" pos="{pos[0]:.4f} {pos[1]:.4f} {pos[2]:.4f}"><freejoint/><geom type="box" size="{half[0]:.4f} {half[1]:.4f} {half[2]:.4f}" mass="{mass:.2f}" {wood}/></body>')
            holds.append(f'<weld name="hold:{name}" body1="world" body2="{name}" solref=".01 1" torquescale="1"/>')
            self.names.setdefault(n, []).append(name)
        for n, x in enumerate(self.spots):
            if n not in {z.block for z in self.zombies}:  # nobody comes for this block
                out.append(f'<geom type="box" size="{PITCH / 2} .035 .9" pos="{x} {WALL_Y + .035} .9" {hard}/>')
                continue
            for name, a, b, edge in boards(lay, n):
                low, high = min(q[0] for q in edge), max(q[1] for q in edge)
                loose(f"board{name}", ((a + b) / 2, WALL_Y + .011, (low + high) / 2), ((b - a) / 2 - .005, .0105, (high - low) / 2 - .002), n, max(.25, 520 * (b - a) * .022 * (high - low)))
            for k, z in enumerate((.30, 1.38)):
                loose(f"rail{n}_{k}", (x, WALL_Y + .048, z), (PITCH / 2 - .06, .024, .044), n, 2.4)
            loose(f"shelf{n}", (x, WALL_Y - LEDGE_DEEP / 2 - .002, LEDGE - .03), (PANEL[0] + .024, LEDGE_DEEP / 2 - .002, .032), n, 2.6)
        kinds = sorted({z.kind for z in self.zombies})
        files = {k: v for z in self.zombies for k, v in z.files().items()} | {f.name: f.read_bytes() for k in kinds for f in FILES.glob(f"{k}_*.png")}
        xml = f'''<mujoco><compiler angle="radian"/><option timestep="{STEP}" integrator="implicitfast" cone="elliptic" impratio="3"/><size memory="200M"/><visual><global offwidth="1920" offheight="1080"/></visual>
          <asset>{"".join(materials(k) for k in kinds)}</asset><worldbody><geom name="floor" type="plane" size="30 30 .1" contype="4" conaffinity="0" group="5"/>{"".join(out)}{"".join(z.xml() for z in self.zombies)}</worldbody>
          <deformable>{"".join(z.deformable() for z in self.zombies)}</deformable><equality>{"".join(holds)}</equality><actuator>{"".join(z.motors() for z in self.zombies)}</actuator></mujoco>'''
        return xml, files

    def step(self, settle=False):
        """One step of physics, and the hits that landed in it."""
        m, d = self.m, self.d
        if round(d.time / STEP) % 5 == 0:
            at = [np.array([z.start[0] + d.qpos[z.qa["x"]], z.start[1] + d.qpos[z.qa["y"]]]) for z in self.zombies]
            for k, z in enumerate(self.zombies):
                if z.mode == "strike":
                    z.aim = self.next_board(z, at[k][0])
                z.act(d, 5 * STEP, self.ground, [q for i, q in enumerate(at) if i != k])
                if settle:
                    d.ctrl[z.a["x"]] = d.ctrl[z.a["y"]] = 0
                    for n in "xy":
                        d.qvel[z.va[n]] = 0
        before = d.cvel.copy()
        mujoco.mj_step(m, d)
        if settle:
            return
        self.seconds += STEP
        for (a, b), far in zip(d.contact.geom.tolist(), d.contact.dist.tolist()):
            for g, other in ((a, b), (b, a)):
                if g in self.hand_of and far < 0:
                    z, hand = self.hand_of[g]
                    n = self.block_of.get(m.geom_bodyid[other])
                    if n is None or not z.armed or z.mode != "strike" or not .58 < z.clock / EVERY < .95 or np.linalg.norm(before[hand, 3:]) < LEAST or self.points[n] <= 0:
                        continue
                    z.armed, z.hits = False, z.hits + 1
                    self.hit(n, int(m.geom_bodyid[other]), d.xpos[hand].copy())

    def next_board(self, z, x):
        """Where the next blow goes: the piece of the block that still hangs and is nearest, and not where the neighbor stands."""
        best = None
        for e, b, name in self.held[z.block]:
            if self.d.eq_active[e] and name.startswith("board"):
                half = self.m.geom_size[self.m.body_geomadr[b]]
                px, top = self.d.xpos[b][0], self.d.xpos[b][2] + half[2]
                side = .12 if (px - self.spots[z.block]) * z.side_of < -.05 else 0  # each keeps to its half of the block
                cost = abs(px - x) + side + .3 * (top < 1.0)
                if best is None or cost < best[0]:
                    best = (cost, px, min(top - .08, 1.22))
        return best and (best[1], best[2])

    def hit(self, n, board, where):
        """Takes points from a block. Its boards come off one after the other, those next to the hit first, and at zero all the rest."""
        self.points[n] = max(0.0, self.points[n] - HIT)
        self.events.append({"t": round(self.seconds, 3), "event": "zombie_hit", "block": n, "points": self.points[n]})
        on = [(e, b, name) for e, b, name in self.held[n] if self.d.eq_active[e]]
        planks = [q for q in on if q[2].startswith("board")]
        total = sum(name.startswith("board") for _, _, name in self.held[n])
        keep = math.ceil(total * min(1.0, self.points[n] / max(min(self.start_points[n], WHOLE / 2), 1)))  # a block with more than half its points keeps all its boards
        planks.sort(key=lambda q: np.linalg.norm(self.d.xpos[q[1]] - where) - (.5 if q[1] == board else 0))
        off = planks[:max(0, len(planks) - keep)] if self.points[n] > 0 else on
        for e, b, name in off:
            self.d.eq_active[e] = 0
            self.events.append({"t": round(self.seconds, 3), "event": "board_off", "block": n, "board": name})
        if self.points[n] <= 0:
            self.events.append({"t": round(self.seconds, 3), "event": "block_broken", "block": n})
            x = self.spots[n]
            for z in self.zombies:
                if z.block is not None:  # all go in through this gap now
                    at = self.d.xpos[self.m.body(z.p + "pelvis").id][:2]
                    off = z.side_of * .2
                    there = [] if z.block == n else self.paths.way(at, (x + off, WALL_Y + .9))
                    z.block, z.mode, z.gap = None, "walk", x
                    z.way = [*there, np.array([x + off, WALL_Y + .5]), np.array([x + off, WALL_Y - 1.0]), *self.paths.way((x + off, WALL_Y - 1.0), z.inside)]

    def inside(self):
        """How many zombies stand in the yard."""
        return sum(self.d.xpos[self.m.body(z.p + "pelvis").id][1] < WALL_Y - .3 for z in self.zombies)

    def parts(self):
        """Place and turn of everything that can come off the wall, by name."""
        return {name: (self.d.xpos[b], self.d.xquat[b]) for rows in self.held.values() for _, b, name in rows}


def materials(kind):
    """Pictures of skin and cloth. They are written by fill(), because MuJoCo itself does not read JPG files."""
    out = [f'<material name="{kind}_eye" rgba=".55 .53 .44 1" roughness=".25"/>']
    for q in ABOUT[kind]["parts"]:
        if q.startswith("eye"):
            continue
        name = f"{kind}_{q}"
        png, bump = (FILES / f"{name}.png").exists(), (FILES / f"{name}_normal.jpg").exists()
        from PIL import Image
        wide, high = Image.open(FILES / (name + (".png" if png else ".jpg"))).size
        out.append(f'<texture name="{name}" type="2d" file="{name}.png" colorspace="sRGB"/>' if png else f'<texture name="{name}" type="2d" builtin="flat" width="{wide}" height="{high}" colorspace="sRGB"/>')
        layers = f'<layer role="{"rgba" if png else "rgb"}" texture="{name}"/>'
        if bump:
            out.append(f'<texture name="{name}_normal" type="2d" builtin="flat" width="1024" height="1024" colorspace="linear"/>')
            layers += f'<layer role="normal" texture="{name}_normal"/>'
        out.append(f'<material name="{name}" roughness="{.62 if q == "skin" else .3 if q.startswith("teeth") else .95}" metallic="0" specular="{.25 if q == "skin" else .08}">{layers}</material>')
    return "".join(out)


def fill(m):
    from PIL import Image
    for t in range(m.ntex):
        name, n = m.texture(t).name, int(m.tex_nchannel[t])
        path = FILES / (name + (".png" if n == 4 else ".jpg"))
        if path.exists():
            p = np.asarray(Image.open(path).convert("RGBA" if n == 4 else "RGB"))
            m.tex_data[m.tex_adr[t]:m.tex_adr[t] + p.size] = p.ravel()
