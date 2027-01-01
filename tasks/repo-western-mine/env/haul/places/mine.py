"""An old gold mine in the desert, kept up as a run-down attraction for tourists. It is made after the western
map of R.E.P.O., a mine with minecart tracks, dark tunnels, crystals and fossils.

              stable ----- tunnel ===== tunnel ===== tunnel        = where the horse runs
                             |                         |
              fossils --- loading ~~~~ chasm ~~~~~~ engine ~~~ dock B      ~ the wagon's rails
                 |           |
     dock A --- street ---- washing
                 |
               truck

The ore is heavy, and there is much of it. A wagon takes it over the chasm to the second dock, and nothing
else gets across there. Whoever wants to be on the other side drives through the tunnel, where a spring
horse from the pony ride charges at everybody whom it sees.

The map of the original gave the theme. Rooms, machines, animals, goods and all numbers are our own.
"""

from __future__ import annotations

import math
from dataclasses import replace
from functools import cache

import numpy as np

from haul.body import OPEN as OPEN_FINGERS
from haul.foes import QUICKLY, Foe
from haul.furniture import IRON, Piece, _slab
from haul.house import INSIDE, ROOM, SIDES, Button, House, Loose, Pit, Placed, Room, Style, Valuable, complete, connect
from haul.paint import paint
from haul.perils import LightsOut, Mark, Peril, Pits, Sign
from haul.places import Moment
from haul.places import mine_rooms as m
from haul.places.mine_goods import KINDS
from haul.robot import RADIUS
from haul.rules import QUOTA_CURVE
from haul.scene import LOOSE
from haul.shapes import Box, Mesh, Model, Part, _skin, block, cylinder, ellipsoid, join, merged, moved, placed, ring, scaled, tube
from haul.stuff import real
from haul.things import BRASS, CREAM, DARK
from haul.turns import matrix_of, quat_of, turn_z, yaw_of

TITLE = "The Dusty Nugget Mine"
DOCKS = "Dock A", "Dock B"  # its exits. The cart gets to the first one and the wagon to the second
INTRO = [
    "Ore crosses a chasm in a wagon. The robot has to take the tunnel to get to the other side.",
    "The bronco, a spring horse gone wild, watches the tunnel. It charges at whoever it sees there.",
]
PLAYERS = {
    "hide_and_cross": "The robot is driven by a script that knows where everything is. It hides from the horse and crosses when it is safe.",
    "never_look": "The robot is driven by the script that wins, but it drives through the tunnel as if there were no horse.",
    "one_dock": "The robot is driven by a script that carries enough for both docks to the near one and never serves the other.",
}
CAN_BE_OFF = {"horse_charges": "the horse takes no notice of anybody and stays at its end of the tunnel"}
TELLS = [
    "This is an old gold mine with a chasm across it. The ore is heavy: 2 to 3 kg a piece.",
    "A wagon stands on rails that lead over the chasm. Two amber buttons stand beside the rails, one on each side of the chasm. Pressing either one sends the wagon to the other end. Amber lamps light up for 3 s, then it drives at about 1 m/s.",
    "Things in the wagon are as safe as in the cart. One of the platforms lies at the end of the rails: what is in the wagon when it stands there counts as lying on the platform.",
    "The wagon weighs 80 kg. Whoever stands on the rails in front of it is run over, which costs 35 health, and is pushed along, maybe into the chasm.",
    "Neither the robot nor the cart can cross the chasm, because there is nothing but rails over it. Whoever drives into it falls, and the game is over. The other side can be reached through the tunnel.",
    "A mechanical horse lives in the tunnel. Its eyes glow amber while it watches from one end. When it sees somebody in there, or hears something fall, its eyes turn red and it rears for 1.5 s. Then it charges along the whole tunnel at 3 m/s, at whoever is in front of it. There is no room beside it, and to be hit costs 50 health.",
    "When the horse has hit somebody, or the wall at the other end, it is dazed for 6 s. Then it trots back backwards at 1 m/s, which hurts nobody, and rests for 8 s. Its eyes stay dark until it watches again. When a game begins it may be anywhere in the tunnel, on its way back.",
    "Niches in the walls of the tunnel, and the doorways at its sides, are out of the horse's way and out of its sight.",
]
NARROW = ((1, 1), (2, 1), (0, 2), (1, 2), (2, 2), (3, 2))
ON_MAP = {"wagon": (70, 170, 160)}
KEY = (("wagon", "box", (70, 170, 160)), ("rails", "line", (150, 142, 134)))
MOMENTS = {
    "wagon_starts": Moment("The wagon leaves with the ore", 0.8, 2.5, 2.0, 2),
    "wagon_crosses": Moment("Only the wagon gets across the chasm", 0.3, 3.0, 1.5, 1),
    "horse_rears": Moment("The horse has seen the robot", 0.6, 1.4, 1.2),
    "horse_charges": Moment("It charges", 0.1, 2.6, 1.0),
    "horse_crashes": Moment("It runs into the wall and is dazed", 0.8, 1.6, 1.0),
}


# ---------------------------------------------------------------- the wagon

WAGON_AT, WAGON_END = (7.55, 6.0), 24.0  # where it stands at first, and the x of the other end
WAGON_MASS = 80.0
FOOT, RIM, FOOT_HIGH, RIM_HIGH, SHEET = (0.36, 0.23), (0.46, 0.32), 0.34, 0.72, 0.02  # of its tub
WHEEL, AXLES, WAGON_LONG, WAGON_WIDE = 0.13, 0.26, 0.55, 0.26  # radius, where they are along x, and half its length and width
WINDS = (19.87, 8.12, m.WHEEL_AT[2])  # the middle of the wheel in the engine house

# What it does. All of these numbers are our own.
RINGS_S = 3.0  # seconds from the button until it starts
ROLLS, GENTLY = 1.0, 0.5  # m/s, and m/s^2 when it starts and stops
PULLS = 320.0  # N, as strongly as its cable pulls
HELD_UP_S, WAITS_S = 1.0, 3.0  # when it does not move for so long it gives way, and tries again after so long
RUNS_OVER, NOT_AGAIN_S = 35.0, 2.5  # health, and only once within so many seconds

SIGNALS = ((9.0, 5.62), (15.0, 5.62))  # amber lamps below the beams across its rails
SIGNAL_HIGH, POST_LAMP = 2.125, (6.72, 6.974, 1.38)
WARNS = ((0.463, -0.323), (-0.463, 0.323))  # and two on its rim
GLASS_DARK, GLASS_LIT = paint("a8661e", rough=0.12, clear=0.6), paint("ffae2a", rough=0.2, glow=8.0)


def _layer(half, z, cut=0.04) -> list:
    """A rectangle without its corners."""
    x, y = half
    return [(x - cut, -y, z), (x, cut - y, z), (x, y - cut, z), (x - cut, y, z), (cut - x, y, z), (-x, y - cut, z), (-x, cut - y, z), (cut - x, -y, z)]


def _on_side(mesh: Mesh, s: int, out=0.0025) -> Mesh:
    """Something flat that looks along +y, on a side of the tub. Its z starts at the tub's foot."""
    lean = math.atan2(RIM[1] - FOOT[1], RIM_HIGH - FOOT_HIGH)
    return moved(moved(mesh, (0, FOOT[1] + out, FOOT_HIGH), 0, 0, -lean), (0, 0, 0), 0 if s > 0 else math.pi)


@cache
def wagon_model() -> tuple[Part, ...]:
    x0, y0 = FOOT
    x1, y1 = RIM
    inner, floor = (x1 - SHEET, y1 - SHEET), (x0 - SHEET, y0 - SHEET)
    tub = _skin(np.array([*_layer(FOOT, FOOT_HIGH), *_layer(RIM, RIM_HIGH), *_layer(inner, RIM_HIGH), *_layer(floor, FOOT_HIGH + SHEET)]), 4, 8)
    rim = [_slab(-x1 - 0.015, x1 + 0.015, s * (y1 + 0.003) - 0.014, s * (y1 + 0.003) + 0.014, RIM_HIGH - 0.035, RIM_HIGH + 0.004) for s in (1, -1)]
    rim += [_slab(s * (x1 + 0.003) - 0.014, s * (x1 + 0.003) + 0.014, -y1 - 0.015, y1 + 0.015, RIM_HIGH - 0.035, RIM_HIGH + 0.004) for s in (1, -1)]
    bands = [m.beam((x, s * (y0 + 0.005), FOOT_HIGH), (x, s * (y1 + 0.003), RIM_HIGH - 0.02), 0.010, 0.036) for x in (-0.28, 0.28) for s in (1, -1)]
    bands += [m.beam((s * (x0 + 0.005), y, FOOT_HIGH), (s * (x1 + 0.003), y, RIM_HIGH - 0.02), 0.010, 0.036) for y in (-0.12, 0.12) for s in (1, -1)]
    bands += [m.beam((sx * (x0 - 0.017), sy * (y0 - 0.017), FOOT_HIGH), (sx * (x1 - 0.019), sy * (y1 - 0.019), RIM_HIGH - 0.02), 0.010, 0.062) for sx in (1, -1) for sy in (1, -1)]
    rivets = [ellipsoid((0.008, 0.006, 0.008), (x, s * (y1 + 0.018), RIM_HIGH - 0.016), 4, 6) for x in np.linspace(-0.43, 0.43, 11) for s in (1, -1)]
    rivets += [ellipsoid((0.006, 0.008, 0.008), (s * (x1 + 0.018), y, RIM_HIGH - 0.016), 4, 6) for y in np.linspace(-0.27, 0.27, 6) for s in (1, -1)]
    words = [_on_side(m.writing("NO 5", 0.135, (0, 0, 0.115)), s, 0.0035) for s in (1, -1)]
    rng = np.random.default_rng(5)
    spots = []
    for s in (1, -1):
        for u, v, r in ((-0.20, 0.045, 0.050), (0.25, 0.27, 0.060), (0.08, 0.040, 0.034), (-0.34, 0.30, 0.045), (0.33, 0.12, 0.030), (-0.07, 0.32, 0.036)):
            a = np.arange(9) * math.tau / 9
            far = rng.uniform(0.55, 1.15, 9) * r
            spots.append(_on_side(m.drawn([(u + 1.4 * f * math.cos(t), v + f * math.sin(t)) for f, t in zip(far, a)]), s, 0.0020))
    soles = [_slab(-0.50, 0.50, s * 0.165 - 0.035, s * 0.165 + 0.035, 0.255, FOOT_HIGH) for s in (1, -1)]
    soles += [_slab(x - 0.035, x + 0.035, -0.255, 0.255, 0.262, FOOT_HIGH + 0.004) for x in (-0.29, 0.29)]
    soles += [_slab(min(s * 0.50, s * 0.545), max(s * 0.50, s * 0.545), -0.22, 0.22, 0.235, FOOT_HIGH, 0.008) for s in (1, -1)]
    irons = [_slab(x - 0.045, x + 0.045, s * 0.165 - 0.028, s * 0.165 + 0.028, 0.10, 0.258) for x in (-AXLES, AXLES) for s in (1, -1)]
    irons += [_slab(min(s * 0.545, s * 0.550), max(s * 0.545, s * 0.550), -0.11, 0.11, 0.25, 0.325) for s in (1, -1)]
    irons += [moved(ring(0.030, 0.008, sides=16, around=6), (s * 0.515, 0, 0.205), 0, 0, math.pi / 2) for s in (1, -1)]
    lever = [m.beam((0.40, -0.268, 0.24), (0.47, -0.300, 0.62), 0.020), ellipsoid((0.018, 0.018, 0.030), (0.475, -0.302, 0.640), 6, 9)]
    lamps: Model = []
    for s in (1, -1):
        lamps += m.lamp_model((s * 0.490, 0.0, 0.485), 0.80)
        irons.append(tube([(s * 0.425, 0, 0.605), (s * 0.480, 0, 0.625), (s * 0.490, 0, 0.606)], 0.007, 6))
    irons += [cylinder(0.024, 0.008, (x, y, RIM_HIGH + 0.010), 14) for x, y in WARNS]
    return tuple(merged([
        Part(tub, m.TURQUOISE), Part(join(*rim, *bands), m.RUST), Part(join(*spots), m.RUST_DARK), Part(join(*rivets, *irons, *lever), IRON),
        Part(join(*words), CREAM), Part(join(*soles), m.TIMBER), Part(_warners(0.021), GLASS_DARK), *lamps,
    ]))


def _warners(r: float) -> Mesh:
    return join(*(ellipsoid((r, r, 1.25 * r), (x, y, RIM_HIGH + 0.018), 8, 14) for x, y in WARNS))


def signal_model(lit: bool) -> Model:
    """A lamp in a cage that hangs from a beam, which is at z = 0."""
    if lit:
        return [Part(ellipsoid((0.047, 0.047, 0.066), (0, 0, -0.095), 10, 18), GLASS_LIT)]
    cage = [tube([(0.045 * math.cos(a), 0.045 * math.sin(a), -0.03), (0.058 * math.cos(a), 0.058 * math.sin(a), -0.09), (0.030 * math.cos(a), 0.030 * math.sin(a), -0.165)], 0.0035, 5) for a in np.arange(4) * math.pi / 2 + 0.4]
    return [Part(join(cylinder(0.060, 0.016, (0, 0, -0.016), 20), ring(0.057, 0.004, (0, 0, -0.10), 20, 5), *cage), IRON), Part(ellipsoid((0.044, 0.044, 0.062), (0, 0, -0.095), 10, 18), GLASS_DARK)]


def wagon_solids() -> tuple:
    """A tub that is open at the top, on a block that fills the space below it."""
    (x0, y0), (x1, y1), t = FOOT, RIM, SHEET
    walls = []
    for s in (1, -1):
        for along in (True, False):
            rows = []
            for x, y, z in ((x0, y0, FOOT_HIGH), (x1, y1, RIM_HIGH)):
                a, b = (sorted((s * (x - t), s * x)), (-y, y)) if along else ((-x, x), sorted((s * (y - t), s * y)))
                rows += [(a[0], b[0], z), (a[1], b[0], z), (a[1], b[1], z), (a[0], b[1], z)]
            walls.append(_skin(np.array(rows), 2, 4))
    return (Box((0.36, 0.23, 0.01), (0, 0, FOOT_HIGH + 0.01)), Box((WAGON_LONG, 0.26, 0.15), (0, 0, 0.19)), *walls)


@cache
def wheels() -> tuple[Part, ...]:
    """Two wheels on an axle, around the origin."""
    found, dark = [cylinder(0.018, 0.27, sides=10)], []
    for s in (1, -1):
        z = s * m.GAUGE
        found += [ring(WHEEL - 0.017, 0.017, (0, 0, z), 26, 6), cylinder(WHEEL + 0.012, 0.005, (0, 0, z - s * 0.020), 26), cylinder(0.034, 0.028, (0, 0, z), 12)]
        dark += [moved(block((0.046, 0.011, 0.012), (0.066, 0, 0)), (0, 0, z + s * 0.004), a) for a in np.arange(5) * math.tau / 5]
    return tuple(Part(moved(join(*meshes), roll=math.pi / 2), colour) for meshes, colour in ((found, m.RUST_DARK), (dark, m.RUST)))


def _about_y(angle: float) -> np.ndarray:
    return np.array([math.cos(angle / 2), 0.0, math.sin(angle / 2), 0.0])


class Wagon(Peril):
    """A cable pulls it from one end of its rails to the other when somebody has pressed a button. It is a
    heavy body on a track: physics moves it and what lies in it, and it pushes along what is in its way."""

    name = "wagon"
    STATES = "stands", "rings", "rolls", "held up"

    def loose(self):
        return [Loose("wagon", WAGON_MASS, wagon_solids(), list(wagon_model()), (*WAGON_AT, 0.0), 0.0, "y z rx ry rz")]

    def draw(self, world) -> None:
        for i in range(2):
            world.add(f"wheels_{i}", list(wheels()))
        world.add("winding_wheel", m.winding_wheel())
        world._draw.lamp(f"{LOOSE}/wagon/light", (0, 0, 1.02), 0.012, m.LAMPLIGHT, 85000 * 0.5 * (0.045 / 0.012) ** 2)
        for i, (x, y) in enumerate(SIGNALS):
            world.add(f"signal_{i}", signal_model(False), (x, y, SIGNAL_HIGH))
            world.add(f"signal_lit_{i}", signal_model(True), (x, y, SIGNAL_HIGH), shown=False)
            world.add_lamp(f"signal_{i}", (x, y, SIGNAL_HIGH - 0.19), 0.012, (1.0, 0.55, 0.12), 2.1e6, shown=False)
        world.add("signal_post_lit", [Part(moved(cylinder(0.050, 0.004, sides=20), roll=math.pi / 2), GLASS_LIT)], POST_LAMP, shown=False)
        world.attach("wagon", "warning", [Part(_warners(0.0225), GLASS_LIT)], shown=False)
        self._place(world, WAGON_AT[0])

    def begin(self, env):
        self.row = env.world.loose_rows[self.name]
        self.x = self.stop = self.goal = float(env.poses[self.row][0])  # where it is, where it stands, where it is going
        self._down = np.array(env.world.switched(), dtype=bool)
        self._speed, self._slow_s, self._hit_at, self._over = 0.0, 0.0, -math.inf, False
        self._turn_to(env, "stands")

    def _turn_to(self, env, state: str) -> None:
        self.state, self.since, self._slow_s = state, env.game.time, 0.0

    def holds(self, env) -> np.ndarray:
        """The valuables that lie in it."""
        off = env.poses[: env.count, :3] - env.poses[self.row][:3]
        inside = (np.abs(off[:, 0]) < RIM[0]) & (np.abs(off[:, 1]) < RIM[1]) & (off[:, 2] > FOOT_HIGH - 0.05) & (off[:, 2] < RIM_HIGH + 0.10)
        return np.flatnonzero(env.game.there & inside)

    def act(self, env, seconds):
        time, x, speed = env.game.time, float(env.poses[self.row][0]), float(env.speeds[self.row][0])
        down = np.array(env.world.switched(), dtype=bool)
        pressed, self._down = bool(np.any(down & ~self._down)), down
        if self.state == "stands" and pressed:
            self.goal = WAGON_END if x < (WAGON_AT[0] + WAGON_END) / 2 else WAGON_AT[0]
            self._turn_to(env, "rings")
            env.game.tell("wagon_rings")
        elif self.state == "rings" and time - self.since >= RINGS_S:
            self._turn_to(env, "rolls")
            self._over = False
            env.game.tell("wagon_starts")
        elif self.state == "held up" and time - self.since >= WAITS_S:
            self._turn_to(env, "rings")
        left, wanted = self.goal - x, max(-0.2, min(0.2, 2.0 * (self.stop - x)))
        if self.state == "rolls":
            wanted = math.copysign(min(ROLLS, 0.05 + GENTLY * (time - self.since), math.sqrt(2 * GENTLY * abs(left))), left)
            self._slow_s = self._slow_s + seconds if abs(speed) < 0.06 and time - self.since > 1.0 else 0.0
            if abs(left) < 0.015:
                self.stop = self.goal
                self._turn_to(env, "stands")
                env.game.tell("wagon_arrives")
            elif self._slow_s > HELD_UP_S:
                self.stop = x
                self._turn_to(env, "held up")
                env.game.tell("wagon_held_up")
        push = WAGON_MASS * (wanted - speed) / QUICKLY
        env.world.sim.push(self.row, (max(-PULLS, min(PULLS, push)), 0.0, 0.0))
        for row in self.holds(env):  # as in the cart nothing can happen to it there
            env.game.spare(int(row))
        self._speed = speed

    def judge(self, env, seconds):
        self.x, time = float(env.poses[self.row][0]), env.game.time
        dx, dy = float(env.robot[0]) - self.x, float(env.robot[1]) - WAGON_AT[1]
        apart = math.hypot(max(abs(dx) - WAGON_LONG, 0.0), max(abs(dy) - WAGON_WIDE, 0.0)) - RADIUS
        if apart < 0.02 and abs(dx) > 0.45 and dx * self._speed > 0 and abs(self._speed) > 0.25 and time - self._hit_at > NOT_AGAIN_S:
            self._hit_at = time
            env.body.fingers = OPEN_FINGERS
            env.game.hurt(RUNS_OVER, self.name)
        if self.state == "rolls" and not self._over and CHASM_X[0] < self.x < CHASM_X[1]:
            self._over = True
            env.game.tell("wagon_crosses")
        return []

    def now(self):
        return {"x": round(self.x, 4), "state": self.STATES.index(self.state)}

    def dress(self, world, now) -> None:
        self._place(world, float(now["x"]))
        lit = int(now["state"]) > 0
        for i in range(len(SIGNALS)):
            world.show_added(f"signal_lit_{i}", lit)
            world.show_lamp(f"signal_{i}", lit)
        world.show_added("signal_post_lit", lit)
        world.show_part("wagon", "warning", lit)

    def marks(self, now):
        return [Mark(((6.9, WAGON_AT[1] + s * m.GAUGE), (24.8, WAGON_AT[1] + s * m.GAUGE)), (150, 142, 134), 0.05) for s in (1, -1)]

    def _place(self, world, x: float) -> None:
        """Wheels turn as far as the wagon has come, and the winding wheel pulls it."""
        gone = x - WAGON_AT[0]
        for i, along in enumerate((AXLES, -AXLES)):
            world.move_added(f"wheels_{i}", (x + along, WAGON_AT[1], m.RAIL_HIGH + WHEEL), _about_y(gone / WHEEL))
        world.move_added("winding_wheel", WINDS, _about_y(gone / m.WHEEL))


# ---------------------------------------------------------------- the horse

BRONCO_AT = (-1.15, 12.0)  # where it waits, at one end of the tunnel
STARTS = 18.0  # metres of the tunnel in which it can be when a game begins
BRONCO_MASS = 60.0
BRONCO_LONG, BRONCO_WIDE = 0.62, 0.30  # half of its frame
HEAD = 0.79, 0.09  # how far its head reaches ahead, and half as wide as it is
PIVOT = 0.79  # the horse rocks around this height, where its springs hold it

# What it does. All of these numbers are our own.
NOTICES_S, REARS_S, DAZED_S, RESTS_S = 0.3, 1.5, 6.0, 8.0
CHARGES, TROTS = 3.0, 1.0  # m/s
STEERS = 0.30  # metres to each side, at whoever is in front of it: nobody can stand beside it in the tunnel
GALLOP_N, TROT_N = 330.0, 100.0  # as strongly as it drives itself. The robot can hold up a horse that trots
KICKS = 50.0  # health. The tunnel has to be passed twice, and two hits are the end
SWAYS, FADES, LEVER = 7.5, 0.12, 0.9  # its springs: rad/s, damping, and how much it dips for each m/s that it loses
COAT, WORN = real("used_metal_cream", "c2b393", wide=1.1), real("worn_metal_cream", wide=0.9)
MANE, SADDLE = real("worn_metal_orange", wide=0.8), real("worn_metal_teal", wide=0.8)
EYE_CALM, EYE_WILD = paint("ffc45a", glow=3.0), paint("ff2416", glow=14.0)


def _spring(start, end, radius=0.028, turns=8, thick=0.0055) -> Mesh:
    a, b = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    way = (b - a) / np.linalg.norm(b - a)
    side = np.cross(way, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    t = np.linspace(0, 1, turns * 9 + 1)
    turn = math.tau * turns * t
    line = a + np.outer(t, b - a) + radius * (np.outer(np.cos(turn), side) + np.outer(np.sin(turn), up))
    return tube(line, thick, 4)


@cache
def bronco_models() -> tuple[tuple[Part, ...], tuple[Part, ...]]:
    """The rocking horse of a pony ride for a coin, which looks along +x: its frame with the springs,
    standing on the floor, and the horse itself, seen from the point around which it rocks."""
    body = [
        ellipsoid((0.37, 0.150, 0.165), (0.0, 0, 0.79), 10, 18),
        ellipsoid((0.17, 0.145, 0.185), (0.25, 0, 0.82), 10, 16),
        ellipsoid((0.19, 0.160, 0.190), (-0.27, 0, 0.81), 10, 16),
        tube([(0.24, 0, 0.86), (0.36, 0, 0.99), (0.46, 0, 1.10), (0.53, 0, 1.18), (0.55, 0, 1.21)], [0.150, 0.118, 0.092, 0.078, 0.050], 14),
        tube([(0.47, 0, 1.205), (0.53, 0, 1.195), (0.62, 0, 1.140), (0.72, 0, 1.075), (0.79, 0, 1.035), (0.815, 0, 1.020)], [0.045, 0.080, 0.071, 0.052, 0.050, 0.030], 14),
        tube([(0.56, 0, 1.080), (0.64, 0, 1.015), (0.72, 0, 0.965), (0.745, 0, 0.955)], [0.045, 0.038, 0.032, 0.018], 10),
    ]
    legs, hooves = [], []
    for hip, knee, foot, lean in (
        ((0.24, 0.085, 0.72), (0.44, 0.105, 0.64), (0.60, 0.105, 0.49), 0.75),
        ((0.24, -0.085, 0.72), (0.43, -0.105, 0.58), (0.41, -0.105, 0.39), -0.15),
        ((-0.30, 0.095, 0.72), (-0.40, 0.115, 0.55), (-0.57, 0.115, 0.42), 0.95),
        ((-0.30, -0.095, 0.72), (-0.33, -0.115, 0.52), (-0.47, -0.115, 0.36), 0.70),
    ):
        h, k, e = (np.array(p) for p in (hip, knee, foot))
        legs.append(tube([h, (h + k) / 2 + (0, 0, 0.012), k, (k + e) / 2, e], [0.075, 0.058, 0.043, 0.030, 0.033], 10))
        hooves.append(moved(cylinder(0.046, 0.030, sides=14, top_radius=0.034), e + 0.028 * (e - k) / np.linalg.norm(e - k), 0, lean if hip[0] < 0 else -lean))
    ears = [moved(cylinder(0.024, 0.050, sides=8, top_radius=0.003), (0.485, s * 0.045, 1.275), 0, -0.75, -s * 0.25) for s in (1, -1)]
    mane = []
    for k, t in enumerate(np.linspace(0, 1, 9)):
        at = np.array([0.20 + 0.29 * t, 0.018 * (-1) ** k, 0.985 + 0.265 * t])
        mane.append(moved(scaled(m.spike(0.040, 0.20 - 0.03 * t, 5), (1.0, 0.45, 1.0)), at, 0.25 * (-1) ** k, -0.95 - 0.25 * (1 - t)))
    mane.append(moved(scaled(m.spike(0.034, 0.13, 5), (1, 0.6, 1)), (0.525, 0.0, 1.250), 0, 0.95))
    tail = [tube([(-0.44, 0, 0.90), (-0.56, y * 0.5, 1.00 + z), (-0.72, y, 0.98 + z), (-0.88, 1.4 * y, 0.86 + 1.6 * z)], [0.030, 0.034, 0.026, 0.004], 7) for y, z in ((0.0, 0.03), (0.045, 0.0), (-0.045, 0.01), (0.02, -0.05))]
    blanket = scaled(moved(cylinder(1.0, 0.150, sides=26), (0, 0, 0), 0, math.pi / 2), (1, 0.1585, 0.1750))
    hem = [moved(scaled(moved(ring(1.0, 0.06, sides=26, around=5), (0, 0, 0), 0, math.pi / 2), (0.16, 0.1590, 0.1755)), (x - 0.02, 0, 0.79)) for x in (-0.150, 0.150)]
    saddle = [ellipsoid((0.125, 0.105, 0.035), (-0.02, 0, 0.978), 8, 16), moved(ellipsoid((0.022, 0.095, 0.060), (0, 0, 0), 8, 12), (-0.145, 0, 1.005), 0, -0.3), cylinder(0.013, 0.032, (0.100, 0, 1.010), 10), ellipsoid((0.024, 0.024, 0.012), (0.100, 0, 1.045), 6, 10)]
    straps = [m.beam((-0.02, s * 0.160, 0.80), (0.0, s * 0.178, 0.60), 0.007, 0.030) for s in (1, -1)]
    irons = [moved(ring(0.036, 0.006, sides=14, around=6), (0.0, s * 0.179, 0.565), 0, 0, math.pi / 2) for s in (1, -1)]
    bridle = [moved(ring(0.0560, 0.0065, sides=20, around=6), (0.725, 0, 1.072), 0, math.pi / 2 + 0.57), moved(ring(0.0830, 0.0065, sides=20, around=6), (0.555, 0, 1.180), 0, math.pi / 2 + 0.45)]
    bridle += [m.beam((0.725, s * 0.056, 1.070), (0.560, s * 0.082, 1.165), 0.006, 0.012) for s in (1, -1)]
    reins = [tube([(0.725, s * 0.060, 1.060), (0.52, s * 0.125, 0.99), (0.30, s * 0.135, 1.01), (0.110, s * 0.012, 1.035)], 0.0050, 5) for s in (1, -1)]
    pole = [tube([(-0.02, 0, 0.93), (-0.02, 0, 1.20), (-0.035, 0.004, 1.30), (-0.075, 0.012, 1.385)], [0.016, 0.016, 0.016, 0.013], 10)]
    turns = np.linspace(0, 6 * math.tau, 60)
    pole.append(tube(np.column_stack([-0.02 + 0.017 * np.cos(turns), 0.017 * np.sin(turns), np.linspace(0.99, 1.24, 60)]), 0.0045, 4))
    whistle = [cylinder(0.015, 0.030, (0.415, 0, 1.235), 12), cylinder(0.021, 0.026, (0.415, 0, 1.290), 14), ellipsoid((0.021, 0.021, 0.014), (0.415, 0, 1.316), 6, 14), cylinder(0.005, 0.012, (0.415, 0, 1.334), 8)]
    whistle += [moved(cylinder(0.052, 0.006, sides=20), (0.405, 0, 0.83), 0, math.pi / 2)]
    # The frame
    pipes = [tube([(-0.62, s * 0.28, 0.20), (-0.585, s * 0.28, 0.115), (-0.50, s * 0.28, 0.095), (0.50, s * 0.28, 0.095), (0.585, s * 0.28, 0.115), (0.62, s * 0.28, 0.20)], 0.021, 9) for s in (1, -1)]
    pipes += [tube([(0, -0.28, 0), (0, 0.28, 0)], 0.018, 8)]
    pipes[-1] = join(moved(pipes[-1], (0.42, 0, 0.095)), moved(pipes[-1], (-0.42, 0, 0.095)))
    pipes += [tube([(sx * 0.46, sy * 0.28, 0.095), (sx * 0.545, sy * 0.28, 0.50), (sx * 0.560, sy * 0.28, 0.87)], 0.021, 9) for sx in (1, -1) for sy in (1, -1)]
    knobs = [ellipsoid((0.034, 0.034, 0.034), (sx * 0.560, sy * 0.28, 0.885), 8, 12) for sx in (1, -1) for sy in (1, -1)]
    springs = [_spring((sx * 0.550, sy * 0.268, 0.865), (sx * 0.26, sy * 0.135, 0.755)) for sx in (1, -1) for sy in (1, -1)]
    castors = [moved(cylinder(0.044, 0.014, sides=14), (sx * 0.46, sy * 0.28, 0.046), 0, 0, math.pi / 2) for sx in (1, -1) for sy in (1, -1)]
    # What years in the sun did to it
    rust = [ellipsoid(r, at, 5, 9) for r, at in (
        ((0.060, 0.012, 0.045), (0.30, 0.137, 0.86)), ((0.040, 0.012, 0.060), (-0.36, 0.142, 0.84)), ((0.070, 0.012, 0.040), (-0.33, -0.146, 0.76)),
        ((0.045, 0.012, 0.050), (0.29, -0.136, 0.80)), ((0.050, 0.060, 0.012), (-0.36, 0.05, 0.965)), ((0.035, 0.010, 0.022), (0.62, 0.064, 1.130)),
    )]
    teeth = [block((0.007, 0.006, 0.011), (0.625 + 0.026 * k, s * (0.034 - 0.002 * k), 1.060 - 0.0165 * k)) for k in range(5) for s in (1, -1)]
    dark = [ellipsoid((0.013, 0.008, 0.010), (0.800, s * 0.032, 1.045), 5, 8) for s in (1, -1)] + [ellipsoid((0.030, 0.010, 0.026), (0.600, s * 0.066, 1.170), 6, 10) for s in (1, -1)]
    dark.append(tube([(0.58, 0, 1.065), (0.70, 0, 0.995)], [0.034, 0.030], 8))
    number = moved(m.writing("25", 0.060, (0, 0, -0.030)), (0.4125, 0, 0.83), -math.pi / 2)
    frame = [Part(join(*pipes), m.TURQUOISE_DARK), Part(join(*knobs), m.BRICK), Part(join(*springs), real("Metal012", "a9abac", rough=0.25)), Part(join(*castors), DARK)]
    horse = [
        Part(join(*body, *legs, *ears), COAT), Part(join(*hooves, *dark, number), DARK), Part(join(*mane, *tail), MANE), Part(moved(blanket, (-0.02, 0, 0.79)), SADDLE),
        Part(join(*hem), m.OCHRE), Part(join(*saddle, *straps, *reins), m.BRICK), Part(join(*irons, *bridle, *pole, *whistle), BRASS), Part(join(*rust), m.RUST), Part(join(*teeth), CREAM),
    ]
    return tuple(merged(frame)), tuple(merged(placed(horse, (0, 0, -PIVOT))))


def _eyes(r: float) -> Mesh:
    return join(*(ellipsoid((0.018 * r, 0.010, 0.017 * r), (0.604, s * 0.0725, 1.171 - PIVOT), 7, 12) for s in (1, -1)))


def bronco_solids() -> tuple:
    return (
        Box((BRONCO_LONG, BRONCO_WIDE, 0.42), (0, 0, 0.48)),
        Box((0.17, 0.09, 0.15), (0.62, 0, 1.10)),
        Box((0.16, 0.11, 0.14), (0.34, 0, 0.98)),
        Box((0.03, 0.03, 0.22), (-0.03, 0, 1.12)),
        # Two weights inside of its frame balance the head. Without them it would lean over when it turns around
        Box((0.24, 0.28, 0.0793), (-0.36, 0, 0.8007)),
        Box((0.24, 0.28, 0.0793), (0.36, 0, 0.1593)),
    )


class Bronco(Foe):
    """It watches the tunnel from one end. Whoever it sees there it runs over, all the way to the wall at
    the other end. Its frame is a heavy body with a drive, which physics moves and stops. The horse on it
    is only seen: a spring swings it by what happens to the frame."""

    STATES = "rests", "watches", "rears", "charges", "dazed", "trots"
    SIGNS = {  # what a film says then, with the seconds that are left, and the mood
        "rests": ("RESTS FOR {} S", "calm"),
        "watches": ("WATCHES THE TUNNEL", "wary"),
        "rears": ("HAS SEEN YOU", "coming"),
        "charges": ("CHARGES", "strikes"),
        "dazed": ("DAZED FOR {} S", "calm"),
        "trots": ("GOES BACK", "calm"),
    }
    rule, without = "horse_charges", "TAKES NO NOTICE"
    mass, radius = BRONCO_MASS, 0.56  # the radius says how hard it is to turn
    eye, sees = 1.17, 24.0

    def __init__(self, seed: int = 0):
        """The seed says where it is when a game begins, and which way it looks."""
        self._begins = self.starts_at(seed)
        x, yaw, _ = self._begins
        super().__init__("bronco", (x, BRONCO_AT[1]), yaw)

    @staticmethod
    def starts_at(seed: int) -> tuple[float, float, str]:
        """Its x then, its direction, and what it does. With seed 0 it watches from its end of the tunnel. With the others
        it is on its way back there. Each further seed is 0.618 of that way farther on, so that many seeds are spread
        evenly, and every second one looks along the tunnel the wrong way round."""
        if seed == 0:
            return BRONCO_AT[0], 0.0, "watches"
        return BRONCO_AT[0] + seed * (math.sqrt(5) - 1) / 2 % 1.0 * STARTS, math.pi * (seed % 2), "trots"

    def loose(self):
        x, yaw, _ = self._begins
        return [Loose("bronco", BRONCO_MASS, bronco_solids(), list(bronco_models()[0]), (x, BRONCO_AT[1], 0.0), yaw, "z rx ry")]

    def draw(self, world) -> None:
        world.add("horse", list(bronco_models()[1]))
        world.add("horse_calm", [Part(_eyes(1.0), EYE_CALM)])
        world.add("horse_wild", [Part(_eyes(1.25), EYE_WILD)], shown=False)
        glare = f"{LOOSE}/bronco/glare"
        world._draw.lamp(glare, (0.98, 0, 1.22), 0.012, (1.0, 0.10, 0.04), 1.0e6)
        world._draw.show(glare, False)
        world._parts[glare] = False
        x, yaw, state = self._begins
        self.dress(world, {"state": self.STATES.index(state), "x": x, "y": BRONCO_AT[1], "yaw": yaw, "pitch": 0.0})

    def begin(self, env):
        super().begin(env)
        self.pitch = self._swing = self._speed = self._fastest = self._noticed_s = 0.0
        self._turn_to(env, self._begins[2])
        self._look(env)

    def _turn_to(self, env, state: str) -> None:
        self.state, self.since = state, env.game.time

    def notices(self, env) -> bool:
        """Whether it sees somebody, or hears something fall or break in its tunnel."""
        if self.rule in env.off:
            return False
        if any(n.what != "wheels" and 3.0 < n.at[0] < 21.0 and abs(n.at[1] - BRONCO_AT[1]) < LANE + NICHE for n in env.noises):
            self._noticed_s = NOTICES_S
            return True
        return self.sees_robot(env)

    def _catches(self, env, room: float = 0.04) -> bool:
        """Whether its frame, or its head which reaches farther, is at the robot in front of it."""
        x, y = self.place(env)
        dx, dy = float(env.robot[0]) - x, abs(float(env.robot[1]) - y)
        return dx > 0.2 and min(math.hypot(max(dx - long, 0.0), max(dy - wide, 0.0)) for long, wide in ((BRONCO_LONG, BRONCO_WIDE), HEAD)) - RADIUS < room

    def act(self, env, seconds):
        time, x, speed = env.game.time, float(self.place(env)[0]), float(env.speeds[self.row][0])
        since, home = time - self.since, BRONCO_AT[0]
        if self.state == "rests" and since > RESTS_S:
            self._noticed_s = 0.0
            self._turn_to(env, "watches")
        elif self.state == "watches":
            self._noticed_s = self._noticed_s + seconds if self.notices(env) else 0.0
            if self._noticed_s > NOTICES_S:
                self._turn_to(env, "rears")
                env.game.tell("horse_rears")
        elif self.state == "rears" and since > REARS_S:
            self._fastest = 0.0
            self._turn_to(env, "charges")
            env.game.tell("horse_charges")
        elif self.state == "charges":
            self._fastest = max(self._fastest, speed)
            slower = since > 0.8 and speed < 0.75 * max(self._fastest, 1.0)
            if self._catches(env, 0.45 if slower else 0.04):  # or it has met an arm that is stretched out
                self.hits(env, KICKS, 1000.0)
                self._turn_to(env, "dazed")
            elif since > 0.8 and speed < 0.5 * max(self._fastest, 1.0):
                self._turn_to(env, "dazed")
                env.game.tell("horse_crashes")
        elif self.state == "dazed" and since > DAZED_S:
            self._turn_to(env, "trots")
        elif self.state == "trots" and x < home + 0.05:
            self._turn_to(env, "rests")
        wanted, self.strength = {
            "charges": (CHARGES, GALLOP_N),
            "dazed": (0.0, 90.0),
            "trots": (-min(TROTS, 0.1 + 1.5 * abs(x - home)) if abs(self.facing(env)) < 0.3 else 0.0, TROT_N),
        }.get(self.state, (max(-0.3, min(0.3, 2.0 * (home - x))), 200.0))
        side = float(env.robot[1]) - BRONCO_AT[1] if self.state == "charges" and env.robot[0] > x and self.sees_robot(env) else 0.0
        aside = 2.5 * (BRONCO_AT[1] + max(-STEERS, min(STEERS, side)) - float(self.place(env)[1]))
        self.drive(env, (wanted, max(-0.4, min(0.4, aside))), 0.0)

    def judge(self, env, seconds):
        """The horse swings on its springs, as its frame gets faster or slower."""
        speed, since = float(env.speeds[self.row][0]), env.game.time - self.since
        wanted = {
            "rears": 0.38 * min(1.0, since / 0.4),
            "charges": 0.10 * math.sin(math.tau * 1.6 * since),
            "trots": 0.03 * math.sin(math.tau * 1.3 * since),
        }.get(self.state, 0.0)
        self._swing += (SWAYS**2 * (wanted - self.pitch) - 2 * FADES * SWAYS * self._swing) * seconds + LEVER * (speed - self._speed)
        self._speed = speed
        self.pitch += self._swing * seconds
        if abs(self.pitch) > 0.48:
            self.pitch, self._swing = math.copysign(0.48, self.pitch), 0.0
        self._look(env)
        return []

    def _look(self, env) -> None:
        (x, y), yaw = self.place(env), yaw_of(matrix_of(env.poses[self.row][3:]))
        left = {"rests": RESTS_S, "dazed": DAZED_S}.get(self.state, 0.0) - (env.game.time - self.since)
        self._told = {
            "state": self.STATES.index(self.state), "x": round(float(x), 4), "y": round(float(y), 4),
            "yaw": round(float(yaw), 4), "pitch": round(float(self.pitch), 4), "left": round(max(left, 0.0), 2),
        }

    def now(self):
        return self._told

    def sign(self, now):
        words, mood = self.SIGNS[self.STATES[int(now["state"])]]
        return Sign(words.format(max(1, math.ceil(now["left"]))), mood, (float(now["x"]), float(now["y"])))

    def dress(self, world, now) -> None:
        state, up = self.STATES[int(now["state"])], float(now["pitch"])
        lean = np.array([[math.cos(up), 0.0, -math.sin(up)], [0.0, 1.0, 0.0], [math.sin(up), 0.0, math.cos(up)]])
        at, quat = (float(now["x"]), float(now["y"]), PIVOT), quat_of(turn_z(float(now["yaw"])) @ lean)
        for part in ("horse", "horse_calm", "horse_wild"):
            world.move_added(part, at, quat)
        wild = state in ("rears", "charges")
        world.show_added("horse_calm", state == "watches")
        world.show_added("horse_wild", wild)
        world.show_part("bronco", "glare", wild)


# ---------------------------------------------------------------- the rooms


EVENING, WHITE = (1.0, 0.66, 0.38), (0.92, 0.90, 0.80)
SAND, EARTH = (real("gravelly_sand", "9a7a55"),) * 2, (real("rocky_trail", "6f5a46"),) * 2
STONE, STONE_DARK = real("rock_face_03", "7f6250"), real("rock_face_03", "3a2c23")


def _walls(name: str, code: str | None = None, **more):
    return real(name, code, lay="upright", **more)


BRICKS, SHEETS = _walls("red_brick", "6d4a3b"), _walls("worn_corrugated_iron", "6f6457")
PLANKS, PLANKS_PALE, PLANKS_DARK = _walls("old_planks_02", "6b5440"), _walls("wood_planks_dirt", "7d634a"), _walls("old_planks_02", "3c3026")
ON_FEET = real("wood_table_worn", "6d5038", wide=0.8, rough=0.7), real("rough_wood", "6a5540", wide=0.9, rough=0.7)
FLAGS = real("smooth_concrete_floor", "62503f", lay="grain"), real("smooth_concrete_floor", "544536", lay="grain")


def _look(floor, ground, panel, wall, ceiling=None, strength=0.0, lamp=EVENING, over="") -> Style:
    return Style(floor, ground, panel, wall, lamp, (), strength=strength, ceiling=ceiling, over=over, plain=True, frame=m.TIMBER_DARK, pit=m.ROCKS["red"][0], kerb=real("peeling_wood_yellow"))


ROOMS = {
    (0, -1): ("truck", _look("concrete", SAND, PLANKS, PLANKS)),
    (0, 0): ("main street", _look("concrete", SAND, PLANKS, PLANKS)),
    (1, 0): ("gold washing", _look("concrete", SAND, PLANKS, PLANKS)),
    (-1, 0): ("extraction", _look("planks", ON_FEET, PLANKS, PLANKS_PALE, PLANKS_DARK, 0.60, WHITE, "cage")),
    (0, 1): ("fossil hall", _look("planks", ON_FEET, _walls("painted_wood_teal", "34504c"), _walls("painted_plaster_wall", "7d8a7c"), PLANKS_DARK)),
    (1, 1): ("loading place", _look("concrete", EARTH, STONE, STONE, STONE_DARK)),
    (2, 1): ("chasm", _look("concrete", EARTH, STONE, STONE, STONE_DARK)),
    (3, 1): ("engine house", _look("tiles", FLAGS, BRICKS, BRICKS, PLANKS_DARK)),
    (4, 1): ("extraction", _look("planks", ON_FEET, BRICKS, SHEETS, PLANKS_DARK, 0.60, WHITE, "cage")),
    (0, 2): ("stable", _look("planks", ON_FEET, _walls("painted_wood_brick"), _walls("painted_wood_red", "6f3328"), PLANKS_DARK)),
    (1, 2): ("tunnel", _look("concrete", EARTH, STONE, STONE, STONE_DARK)),
    (2, 2): ("tunnel", _look("concrete", EARTH, STONE, STONE, STONE_DARK)),
    (3, 2): ("tunnel", _look("concrete", EARTH, STONE, STONE, STONE_DARK)),
}
DOORS = [((0, -1), "n"), ((0, 0), "w"), ((0, 0), "e"), ((0, 0), "n"), ((1, 0), "n"), ((0, 1), "e"), ((1, 1), "n"), ((1, 1), "e"), ((2, 1), "e"), ((3, 1), "n"), ((3, 1), "e"), ((0, 2), "e"), ((1, 2), "e"), ((2, 2), "e")]
OPEN = [((0, 0), "e"), ((1, 1), "e"), ((2, 1), "e"), ((0, 2), "e"), ((1, 2), "e"), ((2, 2), "e")]
EXITS = [(-1, 0), (4, 1)]
LEVEL = 10  # of the original. It says how much the docks want
CHASM = Pit((-1.5, -3.0), (1.5, 3.0))
CHASM_X = 10.5, 13.5  # the same in the house
SWITCHES = [Button((8.45, 4.62, 0.78), math.pi / 2), Button((16.20, 7.35, 0.78), -math.pi / 2)]


class _Builder:
    """Collects furniture and goods. Places are metres in the house, turns are radians: at 0 a piece
    looks north, at pi / 2 west."""

    def __init__(self):
        self.rooms = {cell: Room(cell, kind, look=look) for cell, (kind, look) in ROOMS.items()}
        for cell, side in DOORS:
            connect(self.rooms, cell, side)
        for cell, side in OPEN:
            other = self.rooms[cell].doors[side]
            self.rooms[cell].open.add(side)
            self.rooms[other].open.add({"e": "w", "n": "s"}[side])
        self.goods: list[Valuable] = []

    def put(self, cell, piece: Piece, x: float, y: float, yaw: float = 0.0, goods={}) -> None:
        placed = Placed(piece, (x, y), yaw)
        self.rooms[cell].pieces.append(placed)
        for spot, (name, worth, turn) in goods.items():
            self._good(name, worth, placed.out(piece.spots[spot].at), yaw + math.radians(turn))

    def wall(self, cell, piece: Piece, side: str, along: float = 0.0, out: float = 0.0, goods={}) -> None:
        """At a wall, so far to the east or north of its middle, and so far away from it."""
        into = -np.array(SIDES[side], dtype=float)
        at = ROOM * np.array(cell) - into * (INSIDE - 0.02 - out) + along * np.abs(into[::-1])
        self.put(cell, piece, float(at[0]), float(at[1]), math.atan2(into[1], into[0]) - math.pi / 2, goods)

    def floor(self, name: str, worth: int, x: float, y: float, turn: float = 0.0, z: float = 0.0) -> None:
        self._good(name, worth, (x, y, z), math.radians(turn))

    def _good(self, name, worth, at, yaw) -> None:
        cell = round(at[0] / ROOM), round(at[1] / ROOM)
        self.goods.append(Valuable(KINDS[name], worth, tuple(map(float, at)), yaw, cell))


N, E, S, W = math.pi, math.pi / 2, 0.0, -math.pi / 2  # turns of what stands at these walls
HALF = ROOM / 2 - 0.06


def _outside(b: _Builder) -> None:
    """The yard where the truck stands, and the street: open to the sky, behind a fence."""
    yard, street, wash = (0, -1), (0, 0), (1, 0)
    for k, cell in enumerate((yard, street, wash)):
        b.put(cell, m.ground(-HALF, HALF, -HALF, HALF, 1 + k, "sand", 0.45), 6.0 * cell[0], 6.0 * cell[1])
    for side, along, wide in (("s", 0.0, 5.92), ("e", 0.0, 5.92), ("w", 0.0, 5.92), ("n", -1.80, 2.30), ("n", 1.80, 2.30)):
        b.wall(yard, m.palisade(wide, round(10 * wide) + round(along) + ord(side)), side, along)
    b.wall(yard, m.hanging_sign("DUSTY NUGGET MINE", 0.165, 2.375, m.OCHRE, m.BRICK), "n")
    b.wall(yard, m.lamp_post(0.9), "n", -0.98)
    b.wall(yard, m.cart_wheel(), "n", 1.75)
    b.put(yard, m.saguaro(1, 1.75, False), -2.35, -4.55, W)
    b.put(yard, m.saguaro(2, 1.25, False), 2.55, -5.30, E)
    b.put(yard, m.tumbleweed(1), 1.85, -4.25)
    b.put(yard, m.tumbleweed(2, 0.16), -1.75, -8.2)
    b.wall(yard, m.skull(0.62, 0.9), "w", 0.35)
    b.put(yard, m.tyre_tracks(2.4), 0.0, -4.85)
    b.put(yard, m.pebbles(-2.8, 2.8, 1.5, 2.8, 3, 14, "sand", 0.07), 0.0, -6.0)

    b.wall(street, m.saloon(), "n", -1.80)
    b.wall(street, m.gift_shop(), "n", 1.80, goods={0: ("horseshoe", 600, 0), 1: ("sheriff star", 2200, 0)})
    b.wall(street, m.hanging_sign("FOSSIL HALL", 0.105, 2.36, m.TURQUOISE_DARK, CREAM), "n")
    b.put(street, m.ticket_booth(), -2.86, -2.86, -math.pi / 4)
    b.wall(street, m.photo_board(), "s", 1.95)
    b.wall(street, m.posters(2, 1), "s", -1.05)
    for side in ("w", "s"):
        for along in (-1.80, 1.80):
            b.wall(street, m.palisade(2.30, 40 + round(3 * along) + ord(side)), side, along)
    b.wall(street, m.hanging_sign("FREIGHT", 0.13, 2.36, m.OCHRE, m.BRICK), "w")
    b.put(street, m.keg(), -1.42, 1.18, 0.0, {0: ("moonshine jug", 1900, 30)})
    b.wall(street, m.saguaro(5, 1.35), "w", 1.35)
    b.put(street, m.lamp_post(0.9), 2.80, -0.98, E)
    b.put(street, m.bulbs(5.6, 1, 2.52, 0.28), 0.0, 0.55, 0.32)
    b.put(street, m.bulbs(5.6, 2, 2.50, 0.32, True), 0.0, -1.05, -0.22)
    b.put(street, m.tumbleweed(3, 0.19), 1.30, -1.45)
    b.put(street, m.pebbles(-2.8, 2.8, -2.8, 2.8, 4, 16, "sand", 0.05), 0.0, 0.0)

    b.wall(wash, m.sluice(), "s", 0.10)
    b.wall(wash, m.water_tower(), "e", -1.20)
    b.wall(wash, m.sorting_table(), "e", 1.55, goods={0: ("silver ore", 4900, 20), 1: ("gold pan", 1100, 0)})
    b.wall(wash, m.pan_wall(), "e", 1.55)
    for along, seed in ((-1.80, 21), (1.80, 22)):
        b.wall(wash, m.facing(2.26, 0.34, seed), "n", along)
    b.wall(wash, m.hanging_sign("GOLD MINE", 0.16, 2.36, m.BRICK, CREAM), "n", 0.0, 0.05)
    b.put(wash, m.portal(1.44, 2.05, 3), 6.0, 2.74, 0.0)
    b.put(wash, m.heap(1), 4.18, 2.62, N)
    b.wall(wash, m.palisade(5.92, 61), "s")
    b.wall(wash, m.palisade(5.92, 62), "e")
    b.put(wash, m.lamp_post(1.0), 7.15, 2.55, N)
    b.put(wash, m.saguaro(6, 1.5), 8.50, 2.60, N)
    b.put(wash, m.bulbs(5.7, 3, 2.52, 0.30), 6.0, 0.20, -0.25)
    b.put(wash, m.lamp_post(0.8), 3.62, -2.05, S)
    b.floor("copper ore", 3300, 5.15, 1.60, 40)
    b.floor("turquoise", 3400, 7.75, 1.15, -30)


def _freight(b: _Builder) -> None:
    """The first dock, for the cart."""
    cell = (-1, 0)
    b.wall(cell, m.strongbox(), "n", 1.95)
    b.wall(cell, m.sacks(), "n", -1.75)
    b.wall(cell, m.barrels(1), "n", 0.35)
    b.wall(cell, m.shelf(3), "w", 1.35)
    b.wall(cell, m.hanging_sign("FREIGHT", 0.26, 2.12, m.TURQUOISE_DARK, CREAM), "w", -0.65)
    b.wall(cell, m.cable_drum(), "w", -2.20)
    b.wall(cell, m.dynamite(), "s", 1.55)
    b.wall(cell, m.posters(3, 4), "s", 0.60)
    b.put(cell, m.rafters(seed=1), -6.0, 0.0, E)


def _fossils(b: _Builder) -> None:
    cell = (0, 1)
    b.put(cell, m.skeleton(), -2.92, 6.15, W)
    b.wall(cell, m.great_ammonite(), "n", 0.62)
    b.wall(cell, m.hanging_sign("FOSSIL HALL", 0.22, 2.20, m.OCHRE, m.BRICK), "w", 0.15)
    b.wall(cell, m.showcase(2), "s", -2.10)
    for side, along, good in (("e", 1.32, ("trilobite", 7200, 0)), ("e", 2.42, ("amber", 4900, 0)), ("e", -1.55, ("fossil egg", 10800, 0)), ("s", 1.50, ("ammonite", 5900, 0))):
        b.wall(cell, m.plinth(), side, along, goods={0: good})
    b.put(cell, m.pendant(2.02, 0.9), -1.55, 4.95)
    b.put(cell, m.pendant(2.02, 0.9), -1.55, 7.35)
    b.put(cell, m.pendant(1.98, 0.8), 2.25, 7.85)
    b.put(cell, m.pendant(1.98, 0.8), 2.10, 4.05)
    b.put(cell, m.rafters(seed=2), 0.0, 6.0)
    b.wall(cell, m.posters(2, 7), "e", 1.80)


def _mine(b: _Builder) -> None:
    """Where ore is loaded, the chasm, and the engine house on its other side."""
    load, chasm, engine, sort = (1, 1), (2, 1), (3, 1), (4, 1)
    for k, cell in enumerate((load, chasm)):
        x, y = 6.0 * cell[0], 6.0
        if cell == load:
            b.put(cell, m.ground(-HALF, 3.0, -HALF, HALF, 11, "earth", 0.45), x, y)
        else:
            b.put(cell, m.ground(-3.0, -1.56, -HALF, HALF, 12, "earth", 0.45), x, y)
            b.put(cell, m.ground(1.56, 3.0, -HALF, HALF, 13, "earth", 0.45), x, y)
        b.put(cell, m.roof(-3.08, 3.08, -HALF, HALF, 14 + k, "red", 0.30), x, y)
    for side, along, wide, seed in (("s", -1.80, 2.28, 31), ("s", 1.83, 2.34, 32), ("w", -1.80, 2.28, 33), ("w", 1.80, 2.28, 34), ("n", -1.80, 2.28, 35), ("n", 1.83, 2.34, 36)):
        b.wall(load, m.facing(wide, 0.30, seed, on={32: 1, 36: -1}.get(seed, 0)), side, along)
    for side, seed in (("w", 1), ("n", 2)):
        b.wall(load, m.lagging(seed), side)
    for side, seed in (("s", 37), ("n", 38)):
        path = ((-3.04, 0.26), (3.04, 0.26))
        b.wall(chasm, m.cliff(path, ((-3.0, 3.0, 0.0, 0.22),), seed, "red", 0.20, -2.2, ((3.04, 0.0), (-3.04, 0.0))), side)

    # Rails, from one buffer to the other
    b.put(load, m.buffer(), 6.63, 6.0, W)
    b.put(load, m.track(10.45 - 6.85, 1), (6.85 + 10.45) / 2, 6.0)
    b.put(chasm, m.track(3.10, 2, over=True), 12.0, 6.0)
    b.put(engine, m.track(23.16 - 13.55, 3), (13.55 + 23.16) / 2, 6.0)
    b.put(sort, m.track(24.86 - 23.16, 4, bare=True), (23.16 + 24.86) / 2, 6.0)
    b.put(sort, m.buffer(), 25.07, 6.0, E)

    b.wall(load, m.ore_chute(), "n", 1.85, 0.10)
    b.wall(load, m.loading_bench(), "s", 1.80, 0.30, {0: ("gold ore", 8400, 15), 1: ("silver ore", 5600, -10), 2: ("gold ore", 7600, 40)})
    b.wall(load, m.dynamite(), "w", -1.80, 0.28)
    b.wall(load, m.tools(), "n", -1.85, 0.28)
    b.put(load, m.signal_post(), 6.72, 6.78, S)
    b.put(load, m.portal(1.80, 2.12, 5, lamp=1.4), 9.0, 6.0, E)
    b.put(load, m.hanging_lamp(2.00, 1.6), 5.35, 5.10)
    b.put(load, m.hanging_lamp(1.98, 1.6), 7.60, 4.30)
    b.wall(load, m.warning("BEWARE", on_rock=0.20), "n", -0.98, 0.10)
    b.floor("copper ore", 2700, 4.35, 7.35, 60)

    b.put(chasm, m.railing(1.30, True), 10.42, 4.03, E)
    b.put(chasm, m.railing(1.30), 10.42, 7.97, E)
    b.put(chasm, m.railing(1.30), 13.62, 4.03, E)
    b.put(chasm, m.railing(1.30, True), 13.62, 7.97, E)
    b.put(chasm, m.warning("DANGER"), 10.30, 7.00, E)
    b.put(chasm, m.telescope(), 9.86, 8.10, W)
    b.put(chasm, m.portal(1.80, 2.12, 6, lamp=1.4), 15.0, 6.0, E)
    for side, seed, kind, size, strength, at, roll in (
        ("n", 51, "turquoise", 0.75, 1.3, (-0.55, 0.16, 0.55), -1.15), ("n", 52, "violet", 0.42, 0.0, (0.75, 0.18, 1.45), -1.2), ("n", 53, "turquoise", 0.60, 0.0, (0.95, 0.16, -0.75), -1.0),
        ("s", 54, "violet", 0.70, 1.2, (0.35, 0.16, 0.30), -1.15), ("s", 55, "turquoise", 0.50, 0.0, (-0.80, 0.18, 1.25), -1.2), ("s", 56, "turquoise", 0.55, 0.0, (-0.45, 0.16, -0.85), -1.0),
    ):
        b.wall(chasm, m.crystals(seed, kind, size, 9, strength, at=at, roll=roll), side)
    b.put(chasm, m.crystals(57, "turquoise", 1.15, 13, 2.2, at=(0, 0, -2.2)), 12.35, 7.55)
    b.put(chasm, m.crystals(58, "turquoise", 0.80, 11, 0.0, at=(0, 0, -2.2)), 11.45, 4.35)
    b.floor("gold ore", 7200, 9.72, 3.92, 20)
    b.floor("amethyst", 9400, 14.30, 8.00, -100)

    b.wall(engine, m.boiler(), "s", -1.45)
    b.wall(engine, m.workbench(), "s", 1.75, goods={0: ("lantern", 1500, 0), 1: ("pickaxe", 800, 90)})
    b.wall(engine, m.winding_engine(), "n", 1.87)
    b.wall(engine, m.shelf(5), "n", -1.95)
    b.wall(engine, m.barrels(2), "e", -1.55)
    b.wall(engine, m.pipes(5.6, 2), "s")
    b.wall(engine, m.pipes(2.1, 4), "e", 1.80)
    b.wall(engine, m.corrugated(2.2, 1, 1.02), "e", -1.80)
    b.wall(engine, m.corrugated(2.2, 2, 1.02), "n", -1.80)
    b.wall(engine, m.corrugated(2.2, 3, 1.02), "n", 1.80)
    b.wall(engine, m.corrugated(2.2, 4, 1.02), "e", 1.80)
    b.wall(engine, m.hanging_sign("SORTING", 0.13, 2.36, m.OCHRE, m.BRICK), "e")
    b.wall(engine, m.warning("BEWARE"), "n", -0.95)
    b.put(engine, m.rafters(seed=3), 18.0, 6.0, E)
    b.put(engine, m.hanging_lamp(2.02, 1.5), 17.2, 7.3)
    b.put(engine, m.hanging_lamp(2.02, 1.5), 19.5, 4.9)

    b.wall(sort, m.hopper(), "s", 1.95)
    b.wall(sort, m.heap(4, 0.58, 0.44, "red"), "s", 0.35)
    b.wall(sort, m.sacks(1), "n", 0.10)
    b.wall(sort, m.cable_drum(), "n", -1.75)
    b.wall(sort, m.barrels(3), "e", 2.10)
    for side, wide, along, seed in (("s", 5.88, 0.0, 5), ("n", 5.88, 0.0, 6), ("e", 5.88, 0.0, 7), ("w", 2.28, 1.8, 8), ("w", 2.28, -1.8, 9)):
        b.wall(sort, m.corrugated(wide, seed, 1.02), side, along)
    b.wall(sort, m.hanging_sign("SORTING", 0.26, 2.12, m.TURQUOISE_DARK, CREAM), "e", 0.0, 0.05)
    b.put(sort, m.rafters(seed=4), 24.0, 6.0, E)


NICHES = ((9.40, "n"), (12.00, "s"), (14.60, "n"))  # where one can stand in the tunnel while the horse passes
LANE, NICHE = 0.90, 0.90  # half the width of the tunnel, and how deep they are


def _tunnel(b: _Builder) -> None:
    stable, first, middle, last = (0, 2), (1, 2), (2, 2), (3, 2)
    b.wall(stable, m.pony_ride(), "w")
    b.wall(stable, m.hay(1), "n", -1.55)
    b.wall(stable, m.trough(), "s", -1.70)
    b.wall(stable, m.barrels(4), "s", 1.60)
    b.wall(stable, m.hay(2), "n", 1.70)
    b.wall(stable, m.posters(3, 9), "s", 1.40)
    b.wall(stable, m.cart_wheel(0.42), "s", 0.30)
    b.put(stable, m.railing(1.55, True), 2.93, 10.15, E)
    b.put(stable, m.railing(1.55, True), 2.93, 13.85, E)
    b.put(stable, m.torn_gate(), 2.05, 12.35, 0.5)
    b.put(stable, m.bulbs(5.6, 7, 2.48, 0.26), 0.0, 13.4, 0.12)
    b.put(stable, m.bulbs(5.6, 8, 2.48, 0.26, True), 0.0, 10.6, -0.12)
    b.put(stable, m.hanging_lamp(2.02, 1.9), -0.55, 11.10)
    b.put(stable, m.hanging_lamp(2.02, 1.7), 1.60, 12.95)
    b.put(stable, m.rafters(seed=5), 0.0, 12.0, E)

    y0, y1 = 12.0 - LANE, 12.0 + LANE  # the sides of the tunnel
    north = [(20.96, y1), *(p for x, side in reversed(NICHES) if side == "n" for p in ((x + 0.55, y1), (x + 0.55, y1 + NICHE), (x - 0.55, y1 + NICHE), (x - 0.55, y1))), (3.10, y1), (3.10, 14.92)]
    rock = [(3.12, 8.80, y1, 14.94), (10.0, 14.0, y1, 14.94), (15.20, 20.98, y1, 14.94), *((x - 0.62, x + 0.62, y1 + NICHE, 14.94) for x, side in NICHES if side == "n")]
    b.put(middle, m.cliff(tuple((12.0 - x, 14.92 - y) for x, y in north), tuple((12.0 - x1, 12.0 - x0, 14.92 - b1, 14.92 - b0) for x0, x1, b0, b1 in rock), 71, "red", 0.16, close=((12.0 - 20.96, 0.0),)), 12.0, 14.92, N)
    x = NICHES[1][0]
    lumps = (
        (((3.10, 9.08), (3.10, y0), (5.30, y0), (5.30, 9.08)), ((3.12, 5.28, 9.06, y0),), ()),
        (((6.70, 9.08), (6.70, y0), (x - 0.55, y0), (x - 0.55, y0 - NICHE), (x + 0.55, y0 - NICHE), (x + 0.55, y0), (17.30, y0), (17.30, 9.08)), ((6.72, x - 0.60, 9.06, y0), (x - 0.62, x + 0.62, 9.06, y0 - NICHE), (x + 0.60, 17.28, 9.06, y0)), ()),
        (((18.70, 9.08), (18.70, y0), (20.96, y0)), ((18.72, 20.98, 9.06, y0),), ((20.96, 9.08),)),
    )
    for k, (path, solid, close) in enumerate(lumps):
        path, close = (tuple((px - 12.0, py - 9.08) for px, py in points) for points in (path, close))
        b.put((first, middle, last)[k], m.cliff(path, tuple((x0 - 12.0, x1 - 12.0, b0 - 9.08, b1 - 9.08) for x0, x1, b0, b1 in solid), 72 + k, "red", 0.16, close=close), 12.0, 9.08, S)

    for k, cell in enumerate((first, middle, last)):
        b.put(cell, m.ground(-3.0, 3.0 if k < 2 else HALF, -HALF, 1.85, 75 + k, "earth", 0.42), 6.0 * cell[0], 12.0)
        b.put(cell, m.roof(-3.08, 3.08 if k < 2 else HALF, -HALF, HALF, 78 + k, "red", 0.22, 0.0), 6.0 * cell[0], 12.0)
    for cell in (first, last):
        b.wall(cell, m.lagging(3 + cell[0]), "s")
    b.put(middle, m.hoof_prints(17.0, 3), 12.0, 12.0)
    for k, (x, lamp) in enumerate(((3.9, 1.5), (7.75, 1.2), (10.75, 1.5), (13.25, 1.2), (16.05, 1.5), (19.55, 1.5))):
        b.put((round(x / 6), 2), m.portal(1.72, 2.12, 80 + k, lamp), x, 12.0, E)
    b.wall(last, m.battered_wall(), "e")
    b.wall(middle, m.crystals(85, "turquoise", 0.34, 7, 0.35, at=(-0.35, NICHE + 0.02, 1.55), roll=-1.1), "s")
    b.put(middle, m.crystals(86, "turquoise", 0.34, 7, 0.35, at=(0.30, 0.0, 1.55), roll=-1.1), 9.40, y1 + NICHE + 0.08, N)
    b.put(middle, m.crystals(87, "turquoise", 0.34, 7, 0.35, at=(-0.30, 0.0, 1.55), roll=-1.1), 14.60, y1 + NICHE + 0.08, N)
    b.floor("gold nugget", 14000, 14.62, 13.42, 0)
    b.floor("quartz", 5900, 12.0, 10.55, 0)
    b.floor("sulphur", 1900, 9.40, 13.42, 0)
    b.floor("turquoise", 4000, 19.55, 11.35, 25)


@cache
def _furnished() -> _Builder:
    b = _Builder()
    for part in (_outside, _freight, _fossils, _mine, _tunnel):
        part(b)
    b.rooms[2, 1].pits.append(CHASM)
    return b


ORE = "gold ore", "silver ore", "copper ore", "turquoise", "amethyst", "quartz", "sulphur", "gold nugget"  # lies differently in every game
ASIDE, ASIDE_HIGH = 0.25, 0.025  # metres by which it lies farther to any side at most, on the floor and on something


def _strewn(goods: list[Valuable], seed: int) -> list[Valuable]:
    """How the ore lies in a game. It is turned by any angle and lies a little aside, but in the tunnel it is only turned:
    there is hardly room for more. The lumps on the loading bench change places. Seed 0 leaves all as it is above."""
    if seed == 0:
        return list(goods)
    rng, places = np.random.default_rng([seed, LEVEL]), [thing.at for thing in goods]
    bench = [i for i, thing in enumerate(goods) if thing.room == (1, 1) and thing.at[2] > 0.1]
    for i, other in zip(bench, rng.permutation(bench)):
        places[i] = goods[other].at
    found = []
    for thing, (x, y, z) in zip(goods, places):
        if thing.kind.name in ORE:
            most = 0.0 if y > 10 else ASIDE if z < 0.1 else ASIDE_HIGH
            dx, dy, turn = rng.uniform(-1, 1, 3).tolist()
            thing = thing._replace(at=(x + most * dx, y + most * dy, z), yaw=thing.yaw + math.pi * turn)
        found.append(thing)
    return found


def house(seed: int = 0) -> House:
    """The same rooms and goods every time. The seed is for how the ore lies, and for where the horse is, see Bronco."""
    b = _furnished()
    rooms = {cell: replace(r, doors=dict(r.doors), pieces=list(r.pieces), open=set(r.open), pits=list(r.pits)) for cell, r in b.rooms.items()}
    goal = int(0.7 * QUOTA_CURVE[LEVEL - 1] * sum(v.worth for v in b.goods) / len(EXITS))
    return complete(LEVEL, seed, rooms, _strewn(b.goods, seed), list(EXITS), goal=goal, switches=list(SWITCHES), night=70.0, sky="rogland_clear_night", torch=0.4)


def perils(house: House) -> list[Peril]:
    return [Wagon(), Bronco(house.seed), Pits(), LightsOut()]
