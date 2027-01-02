"""The farm and the robot, made of plain shapes, and the skills that all plans share.

Only this file imports the simulator. Everything moves by force and contact: nothing is attached to the
hand, and no object is moved by the script after the reset.
"""

import functools
import math
import random

import mujoco
import numpy as np

from env.detect import Coverage, Held
from env import arm
from env import look as looks
from env import real
from env.layout import ACCEL, BARREL, BIN, BIN_BACK, BIN_STAND, BUCKET, CAN_STAND, CRATE, FENCE, SPEED, STAND, TURN, TURN_ACCEL, layout, route
from env.rules import Game

STEP, CONTROL = 0.002, 5  # s, physics steps per control step
DT = STEP * CONTROL
SOIL = 0.04  # m, top of the soil
SET = -0.01  # m, height of the frame of a crop while it grows. Its shoulder is .06 higher, and its tip .06 lower
STEM = 0.105  # m, height of the middle of the stem above the frame of a crop
ROOT = ((-.06, .011), (.05, .035), (.06, .028))  # m, height in the frame of a crop, and radius there
HOLE, DEEP = 0.075, 0.13  # m, half the width of the loose earth around a root, and its depth below the ground
PRESS, GIVE = 20.0, 0.02  # N with which each of four clods presses on a root, and m until this is gone
CARRY = 0.62  # m, height of the finger pads while driving
TUCK = 0.45  # m, how far the hand is in front of the middle of the base while driving
REACH = 0.76  # m, the same when it reaches out as far as it may
OPEN = 0.04  # m, each finger
FORCE = 70  # N, each finger
GRIP = STEM + 0.013  # m above the frame of a crop. Lower, and the top of the stem hits the palm
FRICTION = 1.0  # of the finger pads
EARTH = 0.6  # friction of earth on a root
STIFF = ".9999 .9999 .001"  # of the contact between earth and root. With the usual softness, a root creeps out of the soil by itself
PULL = 0.15  # m/s, while a root comes out of the soil
OVER_BIN = 0.72  # m, height of the finger pads on the way over the wall of the bin
PRESS_TOP = 0.50  # m, top of the pump button
CAN_GRIP = 0.235  # m, height of the middle of the wooden grip above the bottom of the can
CAN_HIGH = 0.78  # m, height of the finger pads while the robot carries the can
ROSE, AIM = (0.262, 0, 0.17 - CAN_GRIP), (0.797, 0, 0.604)  # m from the grip to the rose, and where its water goes, in the frame of the can
HOLDER = (0.37, math.radians(-100), 0.25)  # m from the column, direction, and height of the holder on the base
MAST = (-0.14, -0.11, 1.46)  # m, where the mast stands on the base, and the height of the camera on it
STONE = 0.10  # m, top of the stone under the spout
POUR, FLOWS = 1.05, 0.7  # rad, tilt for watering, and the tilt from which water comes out
LEAD, POUR_HIGH = 0.225, 0.56  # m, how far the gripper stays behind the plot, and its height
DROP = 0.9  # m/s, speed of the water at the rose
CELLS, CELL = 4, 0.06  # the soil of a plot is split into 4 x 4 cells of 6 cm


class DayOver(Exception):
    pass


def bounds(lay):
    """What the robot can run into besides its work. Where the look is drawn, these plain shapes stay hidden behind it."""
    left, right, front, back = FENCE
    (px, py), (bx, by) = lay["pump"], lay["bin"]
    wide, deep, x, y = (right - left) / 2, (back - front) / 2, (left + right) / 2, (front + back) / 2
    shapes = [("fence", "box", (.045, deep, .27), (left, y, .27), ""), ("fence", "box", (.045, deep, .27), (right, y, .27), ""),
              ("fence", "box", (wide, .045, .27), (x, back, .27), ""), ("fence", "box", (wide, .045, .27), (x, front, .27), ""),
              ("bucket", "cylinder", (.14, .14), (px + BUCKET[0], py + BUCKET[1], .14), ""), ("barrel", "cylinder", (.265, .314), (*BARREL, .314), ""),
              ("crate", "box", (.305, .15, .128), (*CRATE[:2], .128), f'euler="0 0 {CRATE[2]}"'),
              ("lid", "box", (BIN[0] + .01, BIN[1] + .01, .016), (bx + BIN[0] + .135, by, BIN[2] + .30), 'euler="0 -1.2 0"'),
              ("pond", "ellipsoid", (.95, 1.19, .1), (px - .95, py, 0), "")]
    nums = lambda v: " ".join(f"{n:.4f}" for n in v)
    return "".join(f'<geom name="{name}{k}" type="{kind}" size="{nums(size)}" pos="{nums(pos)}" {more} group="3" rgba=".6 .6 .6 1"/>'
                   for k, (name, kind, size, pos, more) in enumerate(shapes))


def ground(lay):
    """The ground with a hole under every ripe plot, as boxes, because nothing can be set into a plane."""
    holes, out, below = [lay["plots"][i] for i in lay["ripe"]], [], -6.0

    def slab(x0, x1, y0, y1):
        out.append(f'<geom name="ground{len(out)}" type="box" size="{(x1 - x0) / 2:.4f} {(y1 - y0) / 2:.4f} {DEEP / 2}" pos="{(x0 + x1) / 2:.4f} {(y0 + y1) / 2:.4f} {-DEEP / 2}" rgba=".55 .72 .42 1"/>')

    for y in sorted({y for _, y in holes}):
        slab(-6, 6, below, y - HOLE)
        left = -6.0
        for x in sorted(hx for hx, hy in holes if hy == y):
            slab(left, x - HOLE, y - HOLE, y + HOLE)
            left = x + HOLE
        slab(left, 6, y - HOLE, y + HOLE)
        below = y + HOLE
    slab(-6, 6, below, 6)
    return f'<geom name="floor" type="plane" size="6 6 .1" pos="0 0 {-DEEP}" rgba=".42 .28 .17 1"/>' + "".join(out)


def earth(i, x, y, yaw):
    """Four clods around the root of a crop. Springs press them on it, so friction holds it, and it has to be pulled out."""
    (z0, r0), (z1, r1), _ = ROOT
    lean, mid = math.atan((r1 - r0) / (z1 - z0)), (z0 + z1) / 2
    out = ""
    for k in range(4):
        a = yaw + k * math.pi / 2
        out += f'''<body name="clod{i}{k}" pos="{x} {y} {SET + mid}" euler="0 0 {a}"><joint type="slide" axis="-1 0 0" range="-.01 {GIVE}" limited="true" stiffness="{PRESS / GIVE}" springref="{GIVE}" damping="40"/>
          <geom name="clod{i}{k}" type="box" size=".015 .026 {(z1 - z0) / 2}" pos="{(r0 + r1) / 2 + .015 / math.cos(lean)} 0 0" euler="0 {lean} 0" mass=".3" priority="1" solimp="{STIFF}" friction="{EARTH} .005 .0001" rgba=".36 .24 .15 1"/></body>'''
    return out


def young(i, x, y, look):
    """A young plant. It stands in the soil, bends when something pushes it, and comes up again."""
    leaves = "".join(f'<geom type="capsule" size=".005" fromto="0 0 .03 {.045 * math.cos(a)} {.045 * math.sin(a)} .055" mass=".003" rgba=".35 .7 .3 1" group="1"/>' for a in (k * math.pi / 3 for k in range(6)))
    return f'''<body name="young{i}" pos="{x} {y} {SOIL}"><joint type="hinge" axis="1 0 0" stiffness=".25" damping=".006" range="-1.3 1.3" limited="true"/><joint type="hinge" axis="0 1 0" stiffness=".25" damping=".006" range="-1.3 1.3" limited="true"/>
      <geom type="capsule" size=".006" fromto="0 0 .008 0 0 .035" mass=".012" rgba=".35 .7 .3 1" group="1"/>{leaves}{real.young_parts(i)[1] if look else ""}</body>'''


def xml(lay, look=False):
    """`look` adds what is only seen, see env/look.py and env/real.py."""
    out = [bounds(lay), ""]
    for i, (x, y) in enumerate(lay["plots"]):
        if i in lay["dry"]:
            out.append(f'<geom name="soil{i}" type="box" size=".15 .15 {SOIL/2}" pos="{x} {y} {SOIL/2}" rgba=".42 .28 .17 1"/>' + young(i, x, y, look))
            continue
        rim = (.15 - HOLE) / 2
        for k, (dx, dy, wide, long) in enumerate(((HOLE + rim, 0, rim, .15), (-HOLE - rim, 0, rim, .15), (0, HOLE + rim, HOLE, rim), (0, -HOLE - rim, HOLE, rim))):
            out.append(f'<geom name="soil{i}{"abcd"[k]}" type="box" size="{wide} {long} {SOIL/2}" pos="{x + dx} {y + dy} {SOIL/2}" rgba=".42 .28 .17 1"/>')
    for i, (x, y, yaw) in lay["crops"].items():
        out.append(earth(i, x, y, yaw) + f'''<body name="crop{i}" pos="{x} {y} {SET}" euler="0 0 {yaw}"><freejoint/>
          <geom type="mesh" mesh="taper" mass=".2" friction="{EARTH} .005 .0001" rgba=".95 .88 .68 1"/>
          <geom type="box" size=".015 .015 .045" pos="0 0 {STEM}" mass=".05" rgba=".3 .65 .25 1"/>{real.crop_parts()[1] if look else ""}</body>''')
    hx, hy = arm.MOUNT[0] + HOLDER[0] * math.cos(HOLDER[1]), HOLDER[0] * math.sin(HOLDER[1])
    steel = 'rgba=".62 .64 .67 1"'
    tray = f'<geom name="tray" type="cylinder" size=".121 .006" pos="{hx} {hy} {HOLDER[2] - .006}" mass=".3" {steel}/><geom type="box" size=".06 .06 .01" pos="{hx * .8} {hy * .7} {HOLDER[2] - .022}" mass=".2" {steel}/>'
    for k in range(8):  # a low rim around the can
        a = k * math.pi / 4
        tray += f'<geom type="box" size=".004 .04 .012" pos="{hx + .118 * math.cos(a)} {hy + .118 * math.sin(a)} {HOLDER[2] + .008}" euler="0 0 {a}" mass=".02" {steel}/>'
    sx, sy = lay["start"]
    tin = 'rgba=".55 .57 .6 1"'
    out.append(f'''<body name="can" pos="{sx - hy} {sy + hx} {HOLDER[2] + .001}" euler="0 0 {math.pi / 2}"><freejoint/>
      <geom type="cylinder" size=".094 .045" pos="0 0 .045" mass=".45" {tin}/><geom type="cylinder" size=".076 .038" pos="0 0 .127" mass=".2" {tin}/>
      <geom type="capsule" size=".013" fromto=".09 0 .045 .25 0 .16" mass=".05" {tin}/><geom type="sphere" size=".026" pos=".258 0 .168" mass=".02" {tin}/>{real.can_parts()[1] if look else ""}
      <geom type="capsule" size=".006" fromto="-.152 0 .05 -.152 0 .12" mass=".05" {tin}/><geom type="capsule" size=".006" fromto="-.152 0 .05 -.096 0 .025" mass=".025" {tin}/>
      <geom type="capsule" size=".006" fromto="-.152 0 .12 -.082 0 .15" mass=".025" {tin}/>
      <geom type="box" size=".003 .008 .036" pos=".052 0 .195" mass=".02" {tin}/><geom type="box" size=".003 .008 .036" pos="-.052 0 .195" mass=".02" {tin}/>
      <geom name="cangrip" type="box" size=".055 .011 .011" pos="0 0 {CAN_GRIP}" mass=".05" rgba=".5 .33 .18 1"/>
      <geom type="box" size=".005 .017 .015" pos=".022 0 {CAN_GRIP}" mass=".01" rgba=".5 .33 .18 1"/><geom type="box" size=".005 .017 .015" pos="-.022 0 {CAN_GRIP}" mass=".01" rgba=".5 .33 .18 1"/></body>''')
    cx, cy = lay["pump"][0] + CAN_STAND[0], lay["pump"][1] + CAN_STAND[1]
    out.append(f'<geom name="stone" type="box" size=".13 .13 {STONE / 2}" pos="{cx} {cy} {STONE / 2}" rgba=".6 .6 .58 1"/>')
    bx, by = lay["bin"]
    half, side, tall, low = BIN
    for dx, dy, wide, deep in ((.01 - half, 0, .01, side), (half - .01, 0, .01, side), (0, .01 - side, half, .01), (0, side - .01, half, .01)):
        out.append(f'<geom type="box" size="{wide} {deep} {tall / 2}" pos="{bx+dx} {by+dy} {tall / 2}" rgba=".55 .36 .2 1"/>')
    out.append(f'<geom name="binfloor" type="box" size="{half - .01} {side - .01} .01" pos="{bx} {by} {low - .01}" rgba=".5 .32 .18 1"/>')
    px, py = lay["pump"]
    out.append(f'''<geom type="box" size=".05 .05 .2" pos="{px} {py} .2" rgba=".5 .5 .55 1"/>
      <body name="button" pos="{px} {py} {PRESS_TOP-.01}"><joint name="button" type="slide" axis="0 0 -1" range="0 .04" limited="true" stiffness="250" damping="8"/>
      <geom type="box" size=".05 .05 .01" mass=".1" rgba=".85 .2 .2 1"/><geom type="cylinder" size=".018 .06" pos="0 0 -.06" rgba=".62 .64 .67 1" contype="0" conaffinity="0" group="2" mass="0"/>{looks.button() if look else ""}</body>''')
    sx, sy = lay["start"]
    sides = 16  # with a flat side for each clod
    taper = " ".join(f"{r / math.cos(math.pi / sides) * math.cos(a):.5f} {r / math.cos(math.pi / sides) * math.sin(a):.5f} {z:.5f}" for z, r in ROOT for a in (2 * math.pi * (k + .5) / sides for k in range(sides)))
    alone = "".join(f'<exclude body1="world" body2="clod{i}{k}"/>' + "".join(f'<exclude body1="clod{i}{k}" body2="clod{i}{n}"/>' for n in range(k)) for i in lay["ripe"] for k in range(4))
    defaults, assets, panda = arm.parts(look, '<camera name="hand" pos=".075 0 .02" xyaxes="0 1 0 .982 0 -.186" fovy="70"/>',
                                        f'solref="0.004 1" priority="1" friction="{FRICTION} .05 .001" rgba=".15 .15 .15 1"')
    return f'''<mujoco><compiler angle="radian"/><option timestep="{STEP}" cone="elliptic" impratio="10" integrator="implicitfast"/>
    <visual><global offwidth="1280" offheight="720"/><headlight ambient=".45 .45 .45" diffuse=".1 .1 .1" specular="0 0 0"/><quality shadowsize="8192"/></visual>
    <default>{defaults}</default><statistic center="0 1.5 .5" extent="7"/>
    <asset><texture name="sky" type="skybox" builtin="gradient" rgb1=".6 .8 1" rgb2=".95 .97 1" width="64" height="64"/><mesh name="taper" vertex="{taper}"/>{looks.assets() + real.crop_parts()[0] + real.can_parts()[0] + "".join(real.young_parts(i)[0] for i in lay["dry"]) if look else ""}{assets}</asset>
    <worldbody><light name="sun" pos="0 0 6" dir="0 0 -1" directional="true" diffuse=".5 .5 .5" specular="0 0 0"/>{ground(lay)}
    {"".join(out)}
    <camera name="farm" pos="0 -6.8 6.6" xyaxes="1 0 0 0 .602 .799" fovy="37"/>
    <body name="base" pos="{sx} {sy} 0">
      <joint name="x" type="slide" axis="1 0 0"/><joint name="y" type="slide" axis="0 1 0"/><joint name="yaw" type="hinge" axis="0 0 1"/>
      <geom type="cylinder" size=".25 .08" pos="0 0 .13" mass="45" rgba=".9 .9 .9 1"/>
      <geom type="cylinder" size=".085 .07" pos=".09 0 .28" mass="6" rgba=".7 .7 .72 1"/>
      <geom type="cylinder" size=".21 .02" pos="0 0 .03" mass="4" rgba=".1 .1 .1 1"/>
      {tray}
      <geom name="mast" type="capsule" size=".017" fromto="{MAST[0]} {MAST[1]} .22 {MAST[0]} {MAST[1]} {MAST[2] - .06}" mass="1.2" rgba=".1 .1 .1 1"/>
      <geom name="masthead" type="box" size=".03 .075 .026" pos="{MAST[0] + .03} {MAST[1]} {MAST[2]}" euler="0 .6 0" mass=".5" rgba=".1 .1 .1 1"/>
      <camera name="head" pos="{MAST[0] + .065} {MAST[1]} {MAST[2] - .024}" xyaxes="0 -1 0 .565 0 .825" fovy="70"/>
      {looks.robot((hx, hy, HOLDER[2]), MAST) if look else ""}
      {panda}
    </body></worldbody>
    <contact><exclude body1="link0" body2="link1"/>{alone}</contact>
    <equality><joint joint1="finger_joint1" joint2="finger_joint2" solimp="0.95 0.99 0.001" solref="0.005 1"/></equality>
    <actuator>
      <position name="x" joint="x" kp="20000" kv="2400" forcerange="-300 300"/><position name="y" joint="y" kp="20000" kv="2400" forcerange="-300 300"/>
      <position name="yaw" joint="yaw" kp="3000" kv="250" forcerange="-120 120"/>
      {arm.actuators()}
      <position name="left" joint="finger_joint1" kp="7000" kv="60" forcerange="-{FORCE} {FORCE}"/><position name="right" joint="finger_joint2" kp="7000" kv="60" forcerange="-{FORCE} {FORCE}"/>
    </actuator></mujoco>'''


class World:
    def __init__(self, seed, off=(), day_seconds=None, aim_error=0.0, limit=900.0, on_frame=None, look=False):
        self.lay = layout(seed)
        scene = xml(self.lay, look)
        self.m = mujoco.MjModel.from_xml_string(scene, arm.meshes(scene) | (functools.reduce(dict.__or__, (real.young_parts(i)[2] for i in self.lay["dry"]), real.crop_parts()[2] | real.can_parts()[2]) if look else {}))
        if look:
            real.fill(self.m)
        self.d = mujoco.MjData(self.m)
        self.game = Game(self.lay["dry"], self.lay["ripe"], off, day_seconds)
        self.limit, self.on_frame = limit, on_frame
        self.rng, self.aim_error = random.Random(f"aim-{seed}"), aim_error
        self.q = {n: self.m.joint(n).qposadr[0] for n in ("x", "y", "yaw", "button", *arm.JOINTS, "finger_joint1", "finger_joint2")}
        self.pads = {self.m.geom(side).id: side for side in ("left", "right")}
        self.fingers = {self.m.body(f"{side}_finger").id for side in ("left", "right")}
        self.soil = {g: int(name[4]) for g in range(self.m.ngeom) if (name := self.m.geom(g).name).startswith(("soil", "clod"))}
        self.crop = {i: self.m.body(f"crop{i}").id for i in self.lay["ripe"]}
        self.of_body = {b: i for i, b in self.crop.items()}
        self.robot = {b for b in range(self.m.nbody) if self.m.body_rootid[b] == self.m.body("base").id}
        self.body_of = self.m.geom_bodyid.tolist()
        self.held = {i: Held(0.1, 0.1) for i in self.crop}
        self.stored = {i: Held(0.5, 0.1) for i in self.crop}
        self.can, self.stone = self.m.body("can").id, self.m.geom("stone").id
        self.pressed = Held(0.5, 0.1)
        self.cover = {i: Coverage([(a, b) for a in range(CELLS) for b in range(CELLS)], 0.1) for i in range(9)}
        self.wet, self.ticks, self.bumps, self.own = set(), 0, 0, 0
        self.ref = {"x": 0.0, "y": 0.0, "yaw": math.pi / 2, "far": TUCK, "high": CARRY, "wrist": 0.0, "swing": 0.0, "tilt": 0.0, "fingers": OPEN}
        for name, value in self.targets().items():
            self.d.qpos[self.q[{"left": "finger_joint1", "right": "finger_joint2"}.get(name, name)]] = value
        mujoco.mj_forward(self.m, self.d)
        self.start = {i: self.d.body(b).xpos.round(3).tolist() for i, b in self.crop.items()}
        self.wait(0.5)

    # --- one control step -------------------------------------------------
    def targets(self):
        """Where every motor is told to go."""
        r = self.ref
        return {"x": r["x"], "y": r["y"], "yaw": r["yaw"], **dict(zip(arm.JOINTS, arm.joints(r["far"], r["high"], r["wrist"], r["swing"], r["tilt"]))), "left": r["fingers"], "right": r["fingers"]}

    def step(self):
        for name, value in self.targets().items():
            self.d.actuator(name).ctrl[0] = value
        for _ in range(CONTROL):
            mujoco.mj_step(self.m, self.d)
            self.detect()
            self.game.tick(STEP)
            if self.game.over:
                raise DayOver
        if self.game.seconds > self.limit:
            raise DayOver
        if self.on_frame:
            self.on_frame(self)

    def detect(self):
        touch, rest = {}, set()
        for one, two in self.d.contact.geom.tolist():
            for g, h in ((one, two), (two, one)):
                b, o = self.body_of[g], self.body_of[h]
                if b in self.of_body:
                    if h in self.pads:
                        touch.setdefault(self.of_body[b], set()).add(self.pads[h])
                    elif o not in self.robot:
                        rest.add(self.of_body[b])
                elif b in self.robot and o not in self.robot and o != self.can and b not in self.fingers or b == self.can and o not in self.robot and h != self.stone:
                    self.bumps += 1
            if self.body_of[one] in self.robot and self.body_of[two] in self.robot and not {one, two} & self.pads.keys():
                self.own += 1  # the arm touches another part of the robot
        bx, by = self.lay["bin"]
        for i, b in self.crop.items():
            if self.held[i].step(STEP, len(touch.get(i, ())) == 2 and i not in rest) == "began":
                self.game.happen("harvested", crop=i)
            p = self.d.xpos[b]
            still = abs(self.d.cvel[b][3:]).max() < 0.05
            if self.stored[i].step(STEP, abs(p[0] - bx) < BIN[0] and abs(p[1] - by) < BIN[1] and p[2] < BIN[3] + .15 and i not in touch and still) == "began":
                self.game.happen("shipped", crop=i)
        if self.pressed.step(STEP, self.d.qpos[self.q["button"]] > 0.025 and self.under_spout()) == "began":
            self.game.happen("refilled")
        self.ticks = (self.ticks + 1) % CONTROL
        if self.ticks == 0 and self.flows():
            self.spray()

    def under_spout(self):
        """Whether the can stands upright on the stone, where the water of the pump falls."""
        p, (px, py) = self.d.xpos[self.can], self.lay["pump"]
        return math.hypot(p[0] - px - CAN_STAND[0], p[1] - py - CAN_STAND[1]) < .04 and abs(p[2] - STONE) < .02 and self.d.xmat[self.can][8] > .99

    def drops(self):
        """Where the water leaves the tilted can, and the speed of each drop, in a cone."""
        mat = self.d.xmat[self.can].reshape(3, 3)
        eye = self.d.xpos[self.can] + mat @ (np.array(ROSE) + [0.02, 0, CAN_GRIP])
        aim, side = mat @ np.array(AIM), mat @ np.array([0, 1.0, 0])
        up, out = np.cross(aim, side), []
        for ring, count in ((0, 1), (.15, 6), (.30, 10), (.45, 14)):
            for k in range(count):
                a = 2 * math.pi * k / count
                out.append(DROP * (aim + ring * (math.cos(a) * side + math.sin(a) * up)))
        return eye, out

    def flows(self):
        return self.d.xmat[self.can][8] < math.cos(FLOWS)

    def spray(self):
        """Water falls from the rose of the tilted can. Only the first thing in the way of a drop gets wet."""
        eye, drops = self.drops()
        reached, hit = {}, np.zeros(1, dtype=np.int32)
        for v in drops:
            t = (v[2] + math.sqrt(v[2] ** 2 + 2 * 9.81 * max(eye[2] - SOIL, 0))) / 9.81  # s until it is at the height of the soil
            way = np.array([v[0] * t, v[1] * t, SOIL - .002 - eye[2]])
            way /= np.linalg.norm(way)
            far = mujoco.mj_ray(self.m, self.d, eye, way, np.array([1, 0, 0, 1, 1, 1], dtype=np.uint8), 1, self.can, hit)  # water runs off a young plant onto its soil
            if far < 0 or hit[0] not in self.soil:
                continue
            i = self.soil[int(hit[0])]
            x, y = (eye + far * way)[:2] - self.lay["plots"][i]
            cell = (int((x + .12) // CELL), int((y + .12) // CELL))
            if 0 <= cell[0] < CELLS and 0 <= cell[1] < CELLS:
                reached.setdefault(i, []).append(cell)
        for i, cells in reached.items():
            self.cover[i].step(DT, cells)
            if self.cover[i].share() >= 0.8 and i not in self.wet:
                before = len(self.game.dry)
                self.wet.add(i)
                self.game.happen("sprayed", plot=i)
                if i in self.lay["dry"] and len(self.game.dry) < before:
                    self.m.geom(f"soil{i}").rgba[:] = .2, .13, .09, 1

    # --- skills -----------------------------------------------------------
    def wait(self, seconds):
        for _ in range(round(seconds / DT)):
            self.step()

    def glide(self, goals, speed, accel):
        """Moves the references together along a line, with a limited speed and change of speed."""
        start = {n: self.ref[n] for n in goals}
        far = math.sqrt(sum((goals[n] - start[n]) ** 2 for n in goals))
        if far < 1e-6:
            return
        top = min(speed, math.sqrt(far * accel))
        ramp = top / accel
        total = 2 * ramp + (far - top * ramp) / top
        for k in range(1, math.ceil(total / DT) + 1):
            t = min(k * DT, total)
            s = .5 * accel * t * t if t < ramp else far - .5 * accel * (total - t) ** 2 if t > total - ramp else top * (t - ramp / 2)
            for n in goals:
                self.ref[n] = start[n] + (goals[n] - start[n]) * s / far
            self.step()

    def turn(self, heading):
        off = (heading - self.ref["yaw"] + math.pi) % (2 * math.pi) - math.pi
        self.glide({"yaw": self.ref["yaw"] + off}, TURN, TURN_ACCEL)

    def drive(self, x, y):
        x0, y0 = self.at()
        if math.hypot(x - x0, y - y0) < 0.01:
            return
        self.turn(math.atan2(y - y0, x - x0))
        self.glide({"x": x - self.lay["start"][0], "y": y - self.lay["start"][1]}, SPEED, ACCEL)

    def at(self):
        return self.ref["x"] + self.lay["start"][0], self.ref["y"] + self.lay["start"][1]

    def go(self, x, y):
        for point in route(self.at(), (x, y)):
            self.drive(*point)

    def face(self, x, y, error=0.0):
        """Turns to a point and returns how far the hand has to reach out."""
        x0, y0 = self.at()
        far = math.hypot(x - x0, y - y0)
        self.turn(math.atan2(y - y0, x - x0) + error / far)
        self.wait(0.3)
        return far

    def hand(self, height):
        self.glide({"high": height}, 0.4, 1.0)
        self.wait(0.2)

    def grip(self, close):
        self.ref["fingers"] = 0.0 if close else OPEN
        self.wait(0.5)

    def reach(self, speed=0.5, **goals):
        """Moves the arm, each part at its own pace so that all arrive together. The swing and the tilt count as half a meter per radian."""
        start, weight = {n: self.ref[n] for n in goals}, {"swing": .45, "tilt": .35, "wrist": .25}
        far = math.sqrt(sum(((goals[n] - start[n]) * weight.get(n, 1)) ** 2 for n in goals))
        if far < 1e-6:
            return
        accel = 1.6 * speed
        total = max(far / speed + speed / accel, 2 * math.sqrt(far / accel))
        for k in range(1, math.ceil(total / DT) + 1):
            s = min(k * DT / total, 1)
            s = s * s * s * (10 - 15 * s + 6 * s * s)
            for n in goals:
                self.ref[n] = start[n] + (goals[n] - start[n]) * s
            self.step()

    def seize(self, far, swing, wrist, height):
        """Grips the can, which stands at this height, and lifts it."""
        self.reach(far=far, swing=swing, wrist=wrist, high=height + CAN_GRIP + .13)
        self.reach(.3, high=height + CAN_GRIP)
        self.grip(True)
        self.reach(.4, high=CAN_HIGH)

    def set_down(self, far, swing, wrist, height):
        self.reach(far=far, swing=swing, wrist=wrist, high=max(self.ref["high"], height + CAN_GRIP + .13))
        self.reach(.3, high=height + CAN_GRIP + .003)
        self.wait(0.2)
        self.grip(False)
        self.reach(.4, high=max(height + CAN_GRIP + .13, CARRY))

    def take_can(self):
        """Off its holder on the base, into the gripper."""
        self.seize(HOLDER[0] + arm.MOUNT[0], HOLDER[1], 0.0, HOLDER[2])
        self.reach(far=TUCK, swing=0.0)

    def stow_can(self):
        self.set_down(HOLDER[0] + arm.MOUNT[0], HOLDER[1], 0.0, HOLDER[2])
        self.reach(far=TUCK, swing=0.0, wrist=0.0, high=CARRY)

    def press(self, px, py):
        """Stands the can under the spout, pushes the button down, and takes the can back."""
        self.go(px + STAND, py)
        out = min(max(self.face(px, py), TUCK), REACH)
        x, y = STAND - arm.MOUNT[0] - CAN_STAND[0], -CAN_STAND[1]
        there = (math.hypot(x, y) + arm.MOUNT[0], math.atan2(y, x), math.pi / 2, STONE)
        self.set_down(*there)
        self.ref["fingers"] = 0.0
        self.reach(far=out, swing=0.0, wrist=0.0, high=CARRY)
        self.reach(.4, high=PRESS_TOP - .01)
        self.wait(0.6)
        self.reach(.4, high=CARRY)
        self.grip(False)
        self.seize(*there)
        self.reach(far=TUCK, swing=0.0, wrist=0.0)

    def sprinkle(self, x, y):
        """Tilts the can over a point and moves it to and fro."""
        self.go(x, y - STAND)
        out = min(max(self.face(x, y), TUCK), REACH)
        mid = self.ref["yaw"]
        self.reach(far=out - LEAD, high=POUR_HIGH)
        self.reach(tilt=POUR)
        for off, more in ((.13, -.075), (-.13, -.075), (-.13, .04), (.13, .04)):  # a loop over the whole plot
            self.reach(yaw=mid + off, far=out - LEAD + more)
        self.reach(tilt=0.0)
        self.reach(far=TUCK, high=CAN_HIGH)

    def pluck(self, x, y, angle, error=(0.0, 0.0)):
        """Grips the stem at a point in front of the robot. The angle is that of one side of the stem."""
        out = self.face(x, y, error[0]) + error[1]
        quarter = math.pi / 2
        self.ref["wrist"] = (angle - self.ref["yaw"] + quarter / 2) % quarter - quarter / 2
        self.glide({"far": min(max(out, TUCK), REACH)}, 0.3, 0.8)
        self.hand(SET + GRIP)
        self.grip(True)
        self.glide({"high": SET + GRIP - ROOT[0][0] + SOIL + .02}, PULL, .5)
        self.hand(CARRY)
        self.glide({"far": TUCK}, 0.3, 0.8)
        self.ref["wrist"] = 0.0
        self.wait(0.3)

    def put(self, x, y, middle=None):
        """Lifts a crop over the wall of the bin and lets go just above the floor. The robot drives up to the bin in a straight line and back again, because it has no room to turn beside it. `middle` is the x of the bin, if it was measured."""
        out = self.face(x, y)
        self.hand(OVER_BIN)
        near = (self.lay["bin"][0] if middle is None else middle) - BIN_STAND - self.at()[0]
        self.glide({"x": self.ref["x"] + near}, SPEED, ACCEL)
        self.glide({"far": min(max(out - near, TUCK), REACH)}, 0.3, 0.8)
        self.hand(BIN[3] - ROOT[0][0] + GRIP + 0.01)
        self.grip(False)
        self.hand(OVER_BIN)
        self.glide({"far": TUCK}, 0.3, 0.8)
        self.glide({"x": self.ref["x"] - near}, SPEED, ACCEL)
        self.hand(CARRY)

    # --- the same skills for the plans, which know where everything is ------
    def refill(self):
        self.press(*self.lay["pump"])

    def water(self, plot):
        self.sprinkle(*self.lay["plots"][plot])

    def harvest(self, crop):
        px, py = self.lay["plots"][crop]
        self.go(px, py - STAND)
        b = self.crop[crop]
        x, y = self.d.xpos[b][:2]
        mat = self.d.xmat[b].reshape(3, 3)
        error = [self.rng.choice((-1, 1)) * self.aim_error for _ in range(2)]
        self.pluck(x, y, math.atan2(mat[1, 0], mat[0, 0]), error)
        return self.held[crop].on

    def ship(self, slot):
        bx, by = self.lay["bin"]
        self.go(bx - BIN_BACK, by)
        self.put(bx + (slot - 1) * 0.1 - 0.03, by)  # side by side along the arm, because the hand is wide

    def in_hand(self, crop):
        """Where the crop is in the frame of the hand, to measure how far it slips."""
        b, w = self.crop[crop], self.m.body("hand").id
        return self.d.xmat[w].reshape(3, 3).T @ (self.d.xpos[b] - self.d.xpos[w])
