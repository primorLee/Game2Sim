"""The kitchen and the robot as plain shapes, moved by force and contact.

Nothing is attached to the hand, and no pot is moved by the script after the reset. Cooking is a clock in rules.py.
What is seen of the kitchen is in look.py.
"""

import math
import re

import mujoco

from env import arm
from env.detect import Pot
from env.layout import ASIDE, BAR, BAR_Y, BAR_Z, BUTTON, CONTROL, DIAL, DT, FRONT, PASS, SLIDE, STEP, TOP, WALL, fridge, furniture, layout, props
from env.rules import Game
from env.skills import Over, Skills


def prop_bodies(lay, look=None):
    """The loose things as bodies. The contact shape is the box, the egg or the can around the scan."""
    import numpy as np
    from env.shapes import scans
    out, tops = [], {}
    for name, scan, x, y, on, turn, size, shape, kg in props(lay):
        v = np.concatenate([part[0] for part in scans(scan)]) * size
        lo, hi = v.min(0), v.max(0)
        half, mid = (hi - lo) / 2, (lo + hi) / 2
        if shape == "long" and half[1] > half[0]:
            turn += math.pi / 2  # it lies along the wall
        floor, c, t = tops[on] if isinstance(on, str) else on, math.cos(turn / 2), math.sin(turn / 2)
        if shape == "ellipsoid" and half[2] > half[:2].max():  # what is taller than wide lies on its side, because it would fall over
            x, y, z = x - mid[0] * math.cos(turn) - mid[2] * math.sin(turn), y - mid[0] * math.sin(turn) + mid[2] * math.cos(turn), floor - lo[1] + .001
            tops[name], turned = z + hi[1], [v * math.sqrt(.5) for v in (c, c, t, t)]
            half[0] = half[1]  # round across, so that it does not creep onto its flatter side
        else:
            z = floor - lo[2] + .001
            tops[name], turned = z + hi[2], (c, 0, 0, t)
        where = f'pos="{mid[0]:.4f} {mid[1]:.4f} {mid[2]:.4f}" mass="{kg}" friction="1 .01 .004" condim="6" rgba=".6 .45 .3 1"'
        if shape == "cylinder":
            touch = f'<geom type="cylinder" size="{min(half[0], half[1]):.4f} {half[2]:.4f}" {where}/>'
        else:
            touch = f'<geom type="{"ellipsoid" if shape == "ellipsoid" else "box"}" size="{half[0]:.4f} {half[1]:.4f} {half[2]:.4f}" {where}/>'
        out.append(f'<body name="{name}" pos="{x:.4f} {y:.4f} {z:.4f}" quat="{turned[0]:.5f} {turned[1]:.5f} {turned[2]:.5f} {turned[3]:.5f}"><freejoint/>{touch}{look.prop(name, scan) if look else ""}</body>')
    return "".join(out)


def camera(name, pos, target, fovy):
    """A camera at a place that looks at another place, with the horizon level."""
    f = [t - p for p, t in zip(pos, target)]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    r = (f[1], -f[0], 0.0)
    n = math.hypot(r[0], r[1])
    r = [v / n for v in r]
    u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0])
    nums = " ".join(f"{v:.4f}" for v in (*r, *u))
    return f'<camera name="{name}" pos="{pos[0]:.3f} {pos[1]:.3f} {pos[2]:.3f}" xyaxes="{nums}" fovy="{fovy}"/>'


def pot(i, x, more=""):
    return f'''<body name="pot{i}" pos="{x} 0 {TOP + .001}"><freejoint/>
      <geom name="pot{i}" type="cylinder" size=".065 .04" pos="0 0 .04" mass=".45" rgba=".8 .3 .25 1"/>
      <geom type="box" size=".004 .004 .037" pos="0 .044 .113" mass=".02"/><geom type="box" size=".004 .004 .037" pos="0 -.044 .113" mass=".02"/>
      <geom type="box" size=".011 .048 .011" pos="0 0 {BAR}" mass=".05" rgba=".12 .12 .12 1"/>
      <geom type="box" size=".014 .032 .014" pos="0 0 {BAR}" mass=".02" rgba=".12 .12 .12 1"/>{more}</body>'''


def door(lay, look=None):
    """The sliding door of the fridge, 9 kg, with an upright handle. It moves by contact alone, and its rails hold it with 6 N."""
    lo, hi = fridge(lay)
    half, mid = (hi - lo) / 4, (lo + hi) / 2
    x, z, high = mid - lay["away"] * half, (TOP + 1.72) / 2, (1.72 - TOP) / 2 - .004
    bar, low, top = lay["bar"] - x, BAR_Z[0] - z, BAR_Z[1] - z
    y = BAR_Y - (FRONT - .016)
    return f'''<body name="fridge_door" pos="{x:.4f} {FRONT - .016:.4f} {z:.4f}"><joint name="fridge_door" type="slide" axis="{lay["away"]} 0 0" range="0 {SLIDE + .03}" limited="true" frictionloss="6" damping="20"/>
      <geom type="box" size="{half:.4f} .011 {high:.4f}" mass="8.5" rgba=".7 .8 .8 .35"/>
      <geom name="fridge_bar" type="capsule" size=".011" fromto="{bar:.4f} {y:.4f} {low:.4f} {bar:.4f} {y:.4f} {top:.4f}" mass=".4" rgba=".5 .5 .5 1"/>
      <geom type="capsule" size=".007" fromto="{bar:.4f} {y:.4f} {low:.4f} {bar:.4f} 0 {low:.4f}" mass=".05"/><geom type="capsule" size=".007" fromto="{bar:.4f} {y:.4f} {top:.4f} {bar:.4f} 0 {top:.4f}" mass=".05"/>
      {look.door(half, high, bar, y, low, top) if look else ""}</body>'''


def xml(lay, look=None):
    """`look` is env.look when the pictures should look real. It adds only what is seen."""
    out = [f'<geom name="{name}" type="box" size="{a:.3f} {b:.3f} {c:.3f}" pos="{x:.3f} {y:.3f} {z:.3f}" rgba=".7 .7 .72 1"/>' for name, (a, b, c), (x, y, z) in furniture(lay)]
    for s, x in enumerate(lay["stoves"]):
        lamp = look.lamp(s, lay) if look else f'<geom name="lamp{s}" type="sphere" size=".025" pos="{x + .18} .22 {TOP + .03}" rgba=".9 .9 .9 1" contype="0" conaffinity="0"/>'
        out.append(lamp)
        out.append(f'''<body name="button{s}" pos="{x} {BUTTON[0]} {TOP + BUTTON[1] - .01}"><joint name="button{s}" type="slide" axis="0 0 -1" range="0 .015" limited="true" stiffness="400" damping="10"/>
          <geom type="box" size=".03 .03 .01" mass=".1" rgba=".85 .2 .2 1"/>{look.button() if look else ""}</body>''')
    for i, x in enumerate(lay["rack"]):
        out.append(pot(i, x, look.pot(i, lay["dishes"][i]) if look else ""))
    out.append(prop_bodies(lay, look))
    out.append(door(lay, look))
    sx, sy = lay["start"]
    bot = arm.parts()
    body = bot["body"].replace('<body name="base">', f'<body name="base" pos="{sx} {sy} 0">')
    return f'''<mujoco><compiler angle="radian"/><option timestep="{STEP}" cone="elliptic" impratio="10" integrator="implicitfast"/>
    <visual><global offwidth="1280" offheight="720"/><headlight ambient=".45 .45 .45" diffuse=".35 .35 .35" specular="0 0 0"/><map znear=".004"/></visual>
    <default>{bot['defaults']}</default><statistic center="0 -.5 .6" extent="4"/>
    <asset>{bot["meshes"]}{look.assets(lay) if look else arm.materials()}</asset>
    <worldbody><light pos="0 -1 4" dir="0 .2 -1" directional="true" diffuse=".5 .5 .5" specular="0 0 0"/>
    <geom name="floor" type="plane" size="6 6 .1" rgba=".78 .78 .74 1"/>
    {"".join(out)}
    {camera("room", (2.88 * lay["side"], -.66, 2.52), (-.10 * lay["side"], -.50, .55), 64)}
    {camera("front", (-.85 * lay["side"], -3.0, 1.97), (-.3 * lay["side"], -.5, .88), 55)}
    {body}</worldbody>
    <contact>{bot["contact"]}</contact><tendon>{bot["tendon"]}</tendon><equality>{bot["equality"]}</equality>
    <actuator>
      <position name="x" joint="x" kp="20000" kv="2400" forcerange="-300 300"/><position name="y" joint="y" kp="20000" kv="2400" forcerange="-300 300"/>
      <position name="yaw" joint="yaw" kp="3000" kv="250" forcerange="-120 120"/>
      {bot['actuators']}
    </actuator></mujoco>'''


class World(Skills):
    def __init__(self, seed, off=(), limit=600.0, on_frame=None, look=None):
        """`look` is env.look for real-looking pictures. `limit` is our own, for a round without the opening clock."""
        self.lay = layout(seed)
        scene = xml(self.lay, look)
        self.m = arm.build(scene, arm.meshes(scene) | (look.files(self.lay) if look else {}))
        if look:
            look.fill(self.m)
        self.d = mujoco.MjData(self.m)
        self.game = Game(self.lay["dishes"], off)
        self.ready()
        self.joints = arm.Follow()
        self.limit, self.on_frame = limit, on_frame
        self.pads = {g for g in range(self.m.ngeom) if re.fullmatch(arm.PADS, self.m.geom(g).name)}
        self.pot = [self.m.body(f"pot{i}").id for i in range(self.n)]
        self.of_body = {b: i for i, b in enumerate(self.pot)}
        self.robot = {b for b in range(self.m.nbody) if self.m.body_rootid[b] == self.m.body("base").id}
        self.body_of = self.m.geom_bodyid.tolist()
        self.floor, self.bar = self.m.geom("floor").id, self.m.geom("fridge_bar").id
        self.slide = self.m.joint("fridge_door").qposadr[0]
        stoves = range(len(self.lay["stoves"]))
        self.button = [self.m.joint(f"button{s}").qposadr[0] for s in stoves]
        self.buttons = {self.m.body(f"button{s}").id for s in stoves}
        self.lamp = [self.m.geom(f"lamp{s}").id for s in stoves]
        self.hand = [self.m.geom(f"hand{s}").id for s in stoves] if look else []
        self.rest = []  # where the hands of the clocks are at zero: the middle of the clock, and the offset and the turn of the mesh
        for s, g in enumerate(self.hand):
            pin = (self.lay["stoves"][s], DIAL[0], DIAL[1])
            self.rest.append((pin, self.m.geom_pos[g] - pin, self.m.geom_quat[g].copy()))
        counter = self.lay["counter"]
        window = (min(counter) - .25, max(counter) + .25, PASS - .12, PASS + .12)
        self.follow = [Pot([(x, 0.0) for x in self.lay["stoves"]], window, TOP) for _ in range(self.n)]
        self.bumps = 0  # steps in which the robot touches something that it has no business to touch
        names = dict(zip(arm.MOTORS, arm.JOINTS))
        for name, value in self.targets().items():
            if name != arm.FINGERS:
                self.d.qpos[self.m.joint(names.get(name, name)).qposadr[0]] = value
        mujoco.mj_forward(self.m, self.d)
        loose = [self.m.body(p[0]).id for p in props(self.lay)]
        self.start = {"dishes": self.lay["dishes"], "robot": [round(v, 3) for v in self.lay["start"]], "stoves": [round(v, 3) for v in self.lay["stoves"]],
                      "pots": [[round(float(v), 3) for v in self.d.xpos[b]] for b in self.pot], "loose": [[round(float(v), 3) for v in self.d.xpos[b]] for b in loose]}
        self.wait(0.5)

    @property
    def on_stove(self):
        """The stove on which each pot stands, or None."""
        return [pot.stove for pot in self.follow]

    # --- one control step -------------------------------------------------
    def targets(self):
        r = self.ref
        return {"x": r["x"], "y": r["y"], "yaw": r["yaw"], **dict(zip(arm.MOTORS, self.joints(r["far"], r["high"], r["pitch"]))), arm.FINGERS: arm.fingers(r["fingers"])}

    def step(self):
        for name, value in self.targets().items():
            self.d.actuator(name).ctrl[0] = value
        for _ in range(CONTROL):
            mujoco.mj_step(self.m, self.d)
            self.game.tick(STEP)
        self.detect()
        if self.on_frame:
            self.on_frame(self)
        if self.game.over or self.game.seconds > self.limit:
            raise Over

    def detect(self):
        touched = [False] * self.n
        for one, two in self.d.contact.geom.tolist():
            a, b = self.body_of[one], self.body_of[two]
            for p, q, mine, other in ((a, b, one, two), (b, a, two, one)):
                if p not in self.robot or q in self.robot:
                    continue
                if q in self.of_body:
                    touched[self.of_body[q]] = True
                    self.bumps += mine not in self.pads  # something other than a finger pad touches a pot
                elif q not in self.buttons and other != self.floor and not (other == self.bar and mine in self.pads):
                    self.bumps += 1  # the robot runs into the furniture, a wall, or a loose thing
        self.touched = touched
        for i, b in enumerate(self.pot):
            still = abs(self.d.cvel[b][3:]).max() < 0.05
            for event in self.follow[i].step(DT, self.d.xpos[b], self.d.xmat[b][8], still, touched[i]):
                self.game.happen(event, i)
            s = self.follow[i].stove
            if s is not None and self.game.start[i] is None and self.d.qpos[self.button[s]] > 0.008:
                self.game.happen("started", i)
        if self.d.qpos[self.slide] > SLIDE - .03:
            self.game.opened_fridge()
        self.show([self.cooking(s) for s in range(len(self.button))], self.game)

    def show(self, pots, game):
        """Sets the light, the clock and the sign of each stove, for the pot that runs on it or None. They are only seen."""
        self.signs = []
        self.portions = [(i, game.dishes[i].capitalize(), what, game.gives(i, what)) for i, what in enumerate(game.served) if what]  # what stands in the window
        for s, i in enumerate(pots):
            state = None if i is None else game.state(i)
            self.signs.append(None if i is None else (game.dishes[i].capitalize(), state, (game.ready_at(i) if state == "raw" else game.cold_at(i)) - game.seconds))
            if self.hand:
                turn = 0 if i is None else math.pi * game.share(i)
                (pin, off, quat), g, a = self.rest[s], self.hand[s], self.lay["side"] * ASIDE
                now = [math.cos(turn), -math.sin(a) * math.sin(turn), math.cos(a) * math.sin(turn), 0]  # about the axis of the clock
                moved = off.copy()
                mujoco.mju_rotVecQuat(moved, off, now)
                mujoco.mju_mulQuat(self.m.geom_quat[g], now, quat)
                self.m.geom_pos[g] = moved + pin
            color = {None: (.25, .25, .25, 1), "raw": (.15, .35, 1, 1), "warm": (.15, .9, .25, 1), "cold": (.45, .45, .5, 1)}[state]
            self.m.geom_rgba[self.lamp[s]] = color
            k = self.m.geom_matid[self.lamp[s]]
            if k >= 0:
                self.m.mat_rgba[k], self.m.mat_emission[k] = color, 0 if state in (None, "cold") else .5

    def cooking(self, s):
        """The pot that runs on stove s, or None."""
        return next((i for i in range(self.n) if self.follow[i].stove == s and self.game.start[i] is not None), None)

    def lamps(self):
        """What the light of each stove shows: None for off, or raw, warm, cold."""
        return [None if (i := self.cooking(s)) is None else self.game.state(i) for s in range(len(self.button))]
