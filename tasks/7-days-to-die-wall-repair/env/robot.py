"""The robot and the skills that all plans share: a Franka Panda on an Omron LD-60 mobile base, as in the PandaOmron model of robosuite.

On the deck of the base behind the column stands a rack for six panels, beside the column hangs a holder for the hammer, and behind the rack stands a mast with a camera.
Everything moves by force and contact. Nothing is attached to the hand, and no object is moved by a script.
The gripper keeps its heading when the arm swings. It closes across the base for the handle of the hammer, and along the base for the cleat of a panel.
"""

import math

from env import arm
from env import look as looks
from env.layout import CLEAT, CLEAT_OFF, HOLD, PANEL

STEP, CONTROL = 0.002, 5  # s, physics steps per control step
DT = STEP * CONTROL
OPEN, FORCE, FRICTION = 0.04, 70, 1.0  # m each finger, N each finger, friction of the pads
SPEED, ACCEL, TURN, TURN_ACCEL = 0.6, 0.6, 1.2, 2.0  # m/s, m/s2, rad/s, rad/s2
CARRY, TUCK, REACH = 0.95, 0.50, 0.87  # m: height of the pads while driving, and how far they are in front of the base, drawn in and at most
BASE, BASE_KG = (0.35, 0.25, 0.1915), 62  # m and kg, half the size of the LD-60, and its weight
DECK = 0.395  # m, top of the rack for the panels on the base
WOOD = 500  # kg/m3
PANEL_KG, CLEAT_KG = (round(8 * a * b * c * WOOD, 3) for a, b, c in (PANEL, CLEAT))
# m, where the cleat of each panel stands in the rack, in the frame of the base. The inner ones first
SLOTS = ((-0.18, 0.115), (-0.18, -0.115), (-0.18, 0.19), (-0.18, -0.19), (-0.18, 0.265), (-0.18, -0.265))
HOLDER = (0.16, -0.345, 0.60)  # m, where the grip of the hammer lies in its holder, in the frame of the base
HEAD, HALF = 0.05, 0.085  # m from the grip to the middle of the head, and half the length of the head
STRIKE_FAR, BACK = 0.80, 0.55  # m and rad: the pads while striking, and how far the hammer swings back from where it meets its target
PAST, DRIVE = 0.10, 0.06  # rad, how far past the wall the hammer is told to go: with a panel that lies there already, and with one that it drives there or a bare ledge
LEAST = 0.4  # m/s, a slower touch is no blow
STAND_HIGH = DECK + PANEL[2] + HOLD  # m, the pads at a panel in the rack


def polar(x, y):
    """How far the hand reaches and how far the arm swings for a point in the frame of the base."""
    dx, dy = x - arm.MOUNT[0], y
    return math.hypot(dx, dy) + arm.MOUNT[0], math.atan2(dy, dx)


def along(y):
    """The turn of the gripper that closes its fingers along the base. Which of the two it is follows from the side of the rack, so that the last joint of the arm stays within its range."""
    return math.copysign(math.pi / 2, y)


def hammer(x, y, z, yaw=0.0, look=""):
    """The hammer, with its grip at this place. 0.53 kg. `look` is what is drawn of it."""
    steel = 'rgba=".3 .3 .33 1"'
    return f'''<body name="hammer" pos="{x} {y} {z}" euler="0 0 {yaw}"><freejoint/>
      <geom name="handle" type="box" size=".14 .011 .015" pos="-.11 0 0" mass=".12" rgba=".6 .4 .2 1"/>
      <geom type="box" size=".002 .02 .015" pos=".0165 0 0" mass=".005" {steel}/><geom type="box" size=".002 .02 .015" pos="-.0165 0 0" mass=".005" {steel}/>
      <geom name="head" type="box" size=".018 {HALF} .018" pos="{HEAD} 0 0" mass=".4" {steel}/>{look}</body>'''


def panel(name, x, y, z, yaw=0.0, look=""):
    """A panel that stands on a surface of height z, with the middle of its cleat at x, y. The planks are on its left side."""
    c, s = math.cos(yaw), math.sin(yaw)
    wood = 'rgba=".72 .55 .33 1"'
    nums = lambda *v: " ".join(f"{float(n):.5g}" for n in v)
    return f'''<body name="{name}" pos="{nums(x - s * CLEAT_OFF, y + c * CLEAT_OFF, z + PANEL[2])}" euler="0 0 {yaw}"><freejoint/>
      <geom name="{name}" type="box" size="{nums(*PANEL)}" mass="{PANEL_KG}" {wood}/>
      <geom name="cleat{name}" type="box" size="{nums(*CLEAT)}" pos="0 {-CLEAT_OFF} 0" mass="{CLEAT_KG}" {wood}/>{look}</body>'''


def deck():
    """The rack for the panels and the holder of the hammer, as parts of the base."""
    steel, out = 'rgba=".45 .47 .5 1"', []
    a, b, _ = PANEL
    top = BASE[2] * 2
    for k, (x, y) in enumerate(SLOTS):  # a shelf, and low rails on both sides of the planks and at their ends
        middle = y + CLEAT_OFF
        out.append(f'<geom name="slot{k}" type="box" size="{a + .018} .036 {(DECK - top) / 2:.5f}" pos="{x} {y + .01:.4f} {(DECK + top) / 2:.5f}" mass=".3" {steel}/>')
        for end in (-1, 1):
            out.append(f'<geom type="box" size=".003 {b + .008} .02" pos="{x + end * (a + .015):.4f} {middle:.4f} {DECK + .02}" mass=".03" {steel}/>')
            for side in (-1, 1):
                at = f"{x + end * (a - .03):.4f} {middle + side * (b + .008):.4f}"
                out.append(f'<geom type="box" size=".025 .002 .02" pos="{at} {DECK + .02}" mass=".02" {steel}/>')
                lead = .018  # the upper part leans outward, so that a panel that hangs a little askew slides in
                out.append(f'<geom type="box" size=".025 .0015 {lead}" pos="{x + end * (a - .03):.4f} {middle + side * (b + .008 + lead * math.sin(.5)):.4f} {DECK + .04 + lead * math.cos(.5):.4f}" euler="{-side * .5} 0 0" mass=".01" {steel}/>')
    x, y, z = HOLDER
    out.append(f'<geom type="box" size=".012 .025 .005" pos="{x - .2} {y} {z - .02}" mass=".05" {steel}/>')  # under the handle
    for side in (-1, 1):
        out.append(f'<geom type="box" size=".012 .003 .012" pos="{x - .2} {y + side * .017} {z - .008}" mass=".01" {steel}/>')
        out.append(f'<geom type="box" size=".024 .003 .014" pos="{x + HEAD} {y + side * (HALF + .006)} {z - .009}" mass=".01" {steel}/>')  # beside the head
        out.append(f'<geom type="box" size=".003 .02 .014" pos="{x + HEAD - .024} {y + side * .045} {z - .009}" mass=".01" {steel}/>')  # behind the head
    out.append(f'<geom type="box" size=".024 {HALF + .009} .005" pos="{x + HEAD} {y} {z - .023}" mass=".08" {steel}/>')  # under the head
    out.append(f'<geom type="box" size=".003 {HALF + .009} .014" pos="{x + HEAD + .024} {y} {z - .009}" mass=".02" {steel}/>')  # in front of the head
    return "".join(out)


def xml(world, start=(0.0, 0.0), look=False, camera="", more="", seen="", mast=None):
    """The whole model: what the caller puts into the world, and the robot at its start."""
    defaults, assets, panda = arm.parts(look, camera, f'solref="0.004 1" priority="1" friction="{FRICTION} .05 .001" rgba=".15 .15 .15 1"')
    return f'''<mujoco><compiler angle="radian"/><option timestep="{STEP}" cone="elliptic" impratio="10" integrator="implicitfast"/>
    <visual><global offwidth="1280" offheight="720"/><headlight ambient=".4 .4 .4" diffuse=".5 .5 .5"/></visual>
    <default>{defaults}</default><asset>{looks.assets() + seen if look else ""}{assets}</asset>
    <worldbody><light pos="0 0 5" dir="0 0 -1" directional="true" diffuse=".4 .4 .4"/><geom name="floor" type="plane" size="8 8 .1" rgba=".5 .5 .48 1"/>
    {world}
    <body name="base" pos="{start[0]} {start[1]} 0">
      <joint name="x" type="slide" axis="1 0 0"/><joint name="y" type="slide" axis="0 1 0"/><joint name="yaw" type="hinge" axis="0 0 1"/>
      <geom name="chassis" type="box" size="{BASE[0]} {BASE[1]} {BASE[2] - .015}" pos="0 0 {BASE[2] + .015}" mass="{BASE_KG}" rgba=".9 .9 .9 1"/>
      <geom name="column" type="cylinder" size=".12 {(arm.MOUNT[1] - 2 * BASE[2]) / 2}" pos="{arm.MOUNT[0] - .05} 0 {arm.MOUNT[1] / 2 + BASE[2]}" mass="10" rgba=".7 .7 .72 1"/>
      {deck()}
      {more}
      {looks.twin(deck()) + looks.robot(HOLDER, mast) if look else ""}
      {panda}
    </body></worldbody>
    <contact><exclude body1="link0" body2="link1"/></contact>
    <equality><joint joint1="finger_joint1" joint2="finger_joint2" solimp="0.95 0.99 0.001" solref="0.005 1"/></equality>
    <actuator>
      <position name="x" joint="x" kp="20000" kv="2400" forcerange="-400 400"/><position name="y" joint="y" kp="20000" kv="2400" forcerange="-400 400"/>
      <position name="yaw" joint="yaw" kp="6000" kv="600" forcerange="-200 200"/>
      {arm.actuators()}
      <position name="left" joint="finger_joint1" kp="7000" kv="60" forcerange="-{FORCE} {FORCE}"/><position name="right" joint="finger_joint2" kp="7000" kv="60" forcerange="-{FORCE} {FORCE}"/>
    </actuator></mujoco>'''


class Robot:
    """The skills. A world gives it the model and its data, and a function that runs after every step of physics."""

    def __init__(self, mujoco, model, data, start=(0.0, 0.0), after_step=None):
        self.mj, self.m, self.d, self.origin, self.after_step = mujoco, model, data, start, after_step
        self.ref = {"x": 0.0, "y": 0.0, "yaw": 0.0, "far": TUCK, "high": CARRY, "wrist": 0.0, "swing": 0.0, "tilt": 0.0, "fingers": OPEN}
        self.q = {n: model.joint(n).qposadr[0] for n in ("x", "y", "yaw", *arm.JOINTS, "finger_joint1", "finger_joint2")}
        for name, value in self.targets().items():
            data.qpos[self.q[{"left": "finger_joint1", "right": "finger_joint2"}.get(name, name)]] = value
        mujoco.mj_forward(model, data)
        self.seconds = 0.0

    def targets(self):
        """Where every motor is told to go."""
        r = self.ref
        return {"x": r["x"], "y": r["y"], "yaw": r["yaw"], **dict(zip(arm.JOINTS, arm.joints(r["far"], r["high"], r["wrist"], r["swing"], r["tilt"]))), "left": r["fingers"], "right": r["fingers"]}

    def step(self):
        for name, value in self.targets().items():
            self.d.actuator(name).ctrl[0] = value
        for _ in range(CONTROL):
            self.mj.mj_step(self.m, self.d)
            self.seconds += STEP
            if self.after_step:
                self.after_step()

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

    def reach(self, speed=0.5, **goals):
        """Moves the arm, each part at its own pace so that all arrive together. The swing counts as 0.45 m per radian."""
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

    def at(self):
        return self.ref["x"] + self.origin[0], self.ref["y"] + self.origin[1]

    def turn(self, heading):
        off = (heading - self.ref["yaw"] + math.pi) % (2 * math.pi) - math.pi
        self.glide({"yaw": self.ref["yaw"] + off}, TURN, TURN_ACCEL)

    def drive(self, x, y, heading=None):
        """Turns to the way, drives along a straight line, and turns to the work."""
        x0, y0 = self.at()
        if math.hypot(x - x0, y - y0) >= 0.01:
            self.turn(math.atan2(y - y0, x - x0))
            self.glide({"x": x - self.origin[0], "y": y - self.origin[1]}, SPEED, ACCEL)
        if heading is not None:
            self.turn(heading)
            self.wait(0.3)

    def grip(self, close):
        self.ref["fingers"] = 0.0 if close else OPEN
        self.wait(0.5)

    def pick(self, x, y, z, turn=0.0):
        """Takes what stands or lies at a point in the frame of the base, z being the height of the place for the pads."""
        far, swing = polar(x, y)
        self.reach(far=far, swing=swing, wrist=turn, high=max(z + .13, self.ref["high"]))
        self.reach(.3, high=z)
        self.grip(True)
        self.reach(.4, high=max(z + .13, CARRY))

    def place(self, x, y, z):
        """Sets down what the gripper holds, and keeps the turn of the gripper."""
        far, swing = polar(x, y)
        self.reach(far=far, swing=swing, high=max(z + .13, self.ref["high"]))
        self.reach(.3, high=z + .003)
        self.wait(0.2)
        self.grip(False)
        self.reach(.4, high=max(z + .13, CARRY))

    def home(self):
        """Draws the arm in. The gripper keeps its turn."""
        self.reach(far=TUCK, swing=0.0, high=CARRY)

    # --- the hammer ---------------------------------------------------------
    def take_hammer(self):
        self.pick(*HOLDER)
        self.home()

    def stow_hammer(self):
        self.place(*HOLDER)
        self.home()

    def ready(self, meet, high):
        """The hammer drawn back. `meet` is the swing at which its head will meet what it strikes, `high` the height of that."""
        self.reach(far=STRIKE_FAR, swing=meet - BACK, high=high + .003)  # the head hangs 3 mm lower in the hand

    def blow(self, meet, home, bare=False):
        """Swings the head into its target and takes it back. `meet` is the swing at which it meets the target, `home` the one at which the target can go no further. 1.5 s."""
        self._swing(0.45, home + (DRIVE if bare or home - meet > .03 else PAST))
        self.wait(0.25)  # the head presses until the clips have snapped down
        self._swing(0.6, meet - BACK)
        self.wait(0.2)

    def _swing(self, seconds, goal):
        start, count = self.ref["swing"], max(1, round(seconds / DT))
        for k in range(1, count + 1):
            s = k / count
            self.ref["swing"] = start + (goal - start) * s * s * s * (10 - 15 * s + 6 * s * s)
            self.step()


def meet(off):
    """The swing at which the head of the hammer meets a face that is `off` m to the left of the middle of the base."""
    return math.asin((off - HALF) / (STRIKE_FAR - arm.MOUNT[0]))
