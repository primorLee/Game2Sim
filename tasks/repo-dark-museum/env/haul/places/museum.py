"""An art museum that was given up, at night, after the dark museum of R.E.P.O. There is next to no light but the
robot's own. Laser beams guard the exhibits, and something that is blind walks its round and listens.

              films ---- lights ---- white room
   dock 2 --/   |x         |~         |~
             gallery ---- hall of sculptures       x beams that never go out
                |          |          |            ~ beams that come and go
              store ---- entrance --- cafe -- dock 1
                           |
                         truck

Names, values and toughness of the goods are those of the game. All else here is our own. The seed sets at which
point of their rhythm the beams begin, and where on its round the Listener is. See start_of.
"""

from __future__ import annotations

import math
from functools import cache
from typing import NamedTuple

import numpy as np

from haul.arm import ARM_MOUNT, joint_frames
from haul.furniture import Piece
from haul.hardware import hanging, put, screw
from haul.head import looking
from haul.house import ROOM, Loose, Placed, Room, Style, Valuable, against, complete, connect
from haul.paint import Paint, paint
from haul.perils import LightsOut, Mark, Noise, Peril, Sight, Sign
from haul.places import Moment
from haul.places import museum_rooms as r
from haul.places.museum_goods import KINDS
from haul.places.museum_listener import Listener
from haul.robot import ARM_CAPSULES, MAST
from haul.rules import QUOTA_CURVE
from haul.scene import LAMPS
from haul.shapes import Box, Part, block, bounds, cylinder, join, merged, moved, ring, tube, turned
from haul.stuff import real
from haul.turns import quat_of, turn_z

LEVEL = 9  # of the game: its numbers for what the docks want, see haul.rules
ON, OFF, SOON = 10.0, 20.0, 4.0  # seconds, for beams that come and go

TITLE = "The Dark Museum"
DOCKS = "Dock 1", "Dock 2"
INTRO = [
    f"A laser beam costs 20 health and rings an alarm. Some beams go out for {OFF:.0f} s, again and again.",
    "The Listener is blind. It goes to whatever makes a noise, and it strikes what it touches.",
]
PLAYERS = {
    "wait_for_the_gap": "The robot is driven by a script that waits until the beams go out, and drives around those that stay lit.",
    "straight_through": "The robot is driven by the script that wins, but it takes the beams for mere light and drives through them.",
    "one_dock": "The robot is driven by a script that brings everything to the nearer dock and nothing to the other one.",
}
CAN_BE_OFF = {"lasers_hurt": "the beams are only light: they cost no health and ring no alarm"}
KEY = (("laser", "line", (255, 60, 50)),)
TELLS = [
    "It is dark here. Count on nothing but the robot's own two lamps: one beside the camera on its mast, which shines where that camera looks, and one on its hand.",
    "Red laser beams run between black posts in some rooms and doorways. If the robot, its arm, the cart or a thing in its hand breaks one, that costs 20 health and sets off an alarm. The same beams cost that again only after they have been free for 2 s, and for 2 s after an alarm no beam costs anything. The base is lower than all beams, but the column and the mast on it are not, so the robot cannot drive under one. `drive` and `go_to` take no notice of beams.",
    f"Some beams are always on. Others go on for {ON:.0f} s and off for {OFF:.0f} s, again and again. The lamps on top of their posts are red while they are on, green while they are off, and amber for the last {SOON:.0f} s before they come on. Beams that are always on have red lamps, too.",
    "Beams that are always on close no part of the house: there is another way to every room.",
    "The Listener, a tall figure in an old gown on a round pedestal, with a big horn for a head, glides to and fro through the gallery and the hall of sculptures. It is blind. It hears the wheels of the robot from 3 m when the robot drives faster than 0.12 m/s, a bump that costs money from 4 to 12 m, something that breaks from 15 m, and an alarm from everywhere.",
    f"When the Listener has heard something its horn turns red. It goes to where the noise was, or to the beams that were broken, a little slower than the robot can drive, and listens there for 5 s. When it is within 12 cm of the robot it raises both arms, and 1 s later it strikes, which costs {Listener.BLOW:.0f} health. It misses a robot that is more than 28 cm away by then. Then it goes back to its way, and for {Listener.RESTS + Listener.DULL:.0f} s it hears and strikes nothing. It takes no notice of a robot that stands still, unless it runs into it. Beams do nothing to it.",
    "Green signs above doorways and pale green arrows on the floor lead to the two docks. A lit board in the entrance shows a plan of the house.",
    "Two of the exhibits are under glass. The glass has a knob on top. It has to be lifted off and put down somewhere else first. It is worth nothing.",
]
MOMENTS = {
    "alarm": Moment("It has broken a beam, and that sets off the alarm", 1.2, 3.0, 1.5),
    "hears": Moment("The Listener has heard something", 0.6, 3.0, 2.0, sees="listener"),
    "strikes": Moment("The Listener strikes what it touches", 0.4, 3.0, 1.2, sees="listener"),
    "through": Moment("Through, while the beams are off", 2.5, 1.5, 2.0, 2),
    "unheard": Moment("It is blind: a robot that stands still is safe", 1.0, 4.5, 2.0, 2, "listener"),
    "glass": Moment("The glass comes off first", 1.5, 2.5, 2.5, 2, "glass"),
    "dark": Moment("Both docks are done, and the lights go out", 0.3, 3.0, 2.0),
}
ON_MAP = {"glass_box": None, "glass_bell": None}

NIGHT = 70.0  # how bright the sky is
BRIGHTER, MOON_BRIGHTER = 13.0, 180.0  # the powers of the lamps that shine in cones, and of the moon, times this


# ---------------------------------------------------------------- the rooms


def _painted(code: str, rough: float = 0.72) -> Paint:
    """Plaster under old wall paint."""
    return real("painted_plaster_wall", code, rough=rough)


COLD, PALE = (0.50, 0.64, 1.0), (0.72, 0.82, 1.0)
ROOF = real("concrete_slab_wall", "1c1d20", rough=0.9)
GROUND = {  # what lies on the floors: how it is laid, its photograph, and how that lies there
    "terrazzo": ("tiles", "terrazzo_tiles", {"rough": 0.30, "lay": "grain"}),
    "lino": ("tiles", "Marble020", {"rough": 0.26, "lay": "grain", "wide": 1.2}),
    "polished": ("concrete", "concrete_floor_worn_001", {"rough": 0.28}),
    "boards": ("planks", "wood_table_worn", {"rough": 0.36, "wide": 0.8, "coat": 0.2}),
    "bare": ("concrete", "garage_floor", {"rough": 0.72}),
    "carpet": ("tiles", "Carpet012", {"rough": 0.95, "lay": "grain"}),
    "black marble": ("tiles", "Marble006", {"rough": 0.13, "lay": "grain", "wide": 1.2}),
    "resin": ("laid", "plastered_wall_04", {"rough": 0.30}),
}


def _look(floor, a, b, wall, strength=0.022, light=COLD, roof=ROOF) -> Style:
    laid, stuff, more = GROUND[floor]
    return Style(laid, (real(stuff, a, **more), real(stuff, b, **more)), wall, wall, light, (), strength=strength, ceiling=roof, plain=True, frame=r.BLACK)


# Kind, look, doors to the north and to the east, and what the smooth walls are like.
ROOMS = {
    (0, 0): ("entrance", _look("terrazzo", "8c8881", "827e77", r.CONCRETE), dict(wall=r.CONCRETE, seams=1.15, ties=True, holes=0, fit=(("e", "alarm", 1.05, 1.36), ("s", "switch", -0.92, 1.12), ("s", "socket", 1.02, 0.30), ("n", "camera", 2.25, 2.12), ("e", "grille", -1.95, 2.20)))),
    (1, 0): ("cafe", _look("lino", "c9bca3", "8d4a4e", _painted("cbbfa6")), dict(wall=_painted("c4b79d"), foot=real("long_white_tiles", "6b9c8e", rough=0.22, lay="upright"), stripe=real("long_white_tiles", "8c3d43", rough=0.22), fit=(("e", "switch", 0.92, 1.16), ("w", "camera", -2.2, 2.20)))),
    (0, 1): ("sculptures", _look("polished", "535558", "4b4d51", r.WHITE, roof=None), dict(wall=r.WHITE, bare=True, whole=(("s", -2.15),), fit=(("n", "camera", 1.15, 2.20), ("w", "alarm", 1.02, 1.36), ("s", "socket", -1.0, 0.30)))),
    (1, 1): ("sculptures", _look("polished", "4b4d51", "535558", r.WHITE, roof=None), dict(wall=r.WHITE, bare=True, fit=(("n", "grille", 1.9, 0.36), ("s", "switch", 0.92, 1.12)))),
    (-1, 1): ("gallery", _look("boards", "6f4a2e", "64422a", _painted("5c1f29")), dict(wall=_painted("63212b"), foot=_painted("4b171f"), holes=0, fit=(("n", "switch", 0.92, 1.12), ("e", "socket", 0.95, 0.30)))),
    (-1, 0): ("store", _look("bare", "6b665b", "645f55", _painted("77705d")), dict(wall=real("painted_brick", "7b745f", rough=0.8), stripe=real("painted_brick", "a9832c", rough=0.7), holes=0, fit=(("e", "box", 1.25, 1.55), ("n", "switch", -0.92, 1.12)))),
    (-1, 2): ("films", _look("carpet", "2b3044", "272b3d", _painted("20263a")), dict(wall=real("Fabric022", "242c42", wide=0.8, rough=0.9), foot=real("Fabric022", "1b2233", wide=0.8, rough=0.9), seams=1.10, holes=0, fit=(("e", "switch", -0.92, 1.12), ("w", "alarm", -1.02, 1.36)))),
    (0, 2): ("lights", _look("black marble", "1d1d1f", "17171a", _painted("241f33")), dict(wall=_painted("2a2440"), holes=2, fit=(("s", "switch", 0.92, 1.12), ("s", "grille", -1.95, 2.20)))),
    (1, 2): ("white room", _look("resin", "bebdb9", "b6b5b1", _painted("c3c0b9"), light=PALE, roof=_painted("86878a")), dict(wall=_painted("c3c0b9"), holes=1, bare=True, fit=(("n", "grille", 1.9, 2.20), ("w", "switch", 0.92, 1.12), ("s", "alarm", -1.02, 1.36)))),
    (2, 0): ("extraction", _look("bare", "6c6f73", "74787c", _painted("56636c"), 0.10, PALE), dict(wall=real("painted_brick", "5f6d77", rough=0.8), stripe=real("painted_brick", "a98230", rough=0.7), holes=0, fit=(("w", "box", 1.25, 1.55), ("w", "switch", -0.92, 1.12)))),
    (-2, 2): ("extraction", _look("bare", "6c6f73", "74787c", _painted("6c6253"), 0.10, PALE), dict(wall=real("painted_brick", "746a5a", rough=0.8), stripe=real("painted_brick", "a98230", rough=0.7), holes=0, fit=(("e", "box", -1.25, 1.55), ("e", "switch", 0.92, 1.12)))),
}
DOORS = [((0, 0), "n"), ((0, 0), "e"), ((-1, 0), "e"), ((-1, 0), "n"), ((-1, 1), "e"), ((-1, 1), "n"), ((0, 1), "n"), ((1, 0), "n"), ((1, 0), "e"), ((1, 1), "n"), ((-1, 2), "e"), ((-1, 2), "w"), ((0, 2), "e")]
EXITS = [(2, 0), (-2, 2)]
TO_EXITS = [((0, 0), "e"), ((1, 0), "e"), ((0, 0), "n"), ((0, 1), "n"), ((0, 2), "w"), ((-1, 2), "w"), ((1, 1), "n"), ((1, 1), "s"), ((1, 2), "w"), ((-1, 0), "e"), ((-1, 1), "e")]


def _plan() -> dict:
    """The rooms with their doorways, still empty."""
    rooms = {(0, -1): Room((0, -1), "truck")}
    for cell, (kind, look, _) in ROOMS.items():
        rooms[cell] = Room(cell, kind, look=look)
    connect(rooms, (0, -1), "n")
    for cell, side in DOORS:
        connect(rooms, cell, side)
    connect(rooms, (0, 1), "e")
    rooms[0, 1].open.add("e")
    rooms[1, 1].open.add("w")
    return rooms


# ---------------------------------------------------------------- beams


class Laser(NamedTuple):
    """Beams at some heights between two posts. With `on` = 0 they never go out."""

    name: str
    start: tuple[float, float]
    end: tuple[float, float]
    heights: tuple[float, ...]
    on: float = 0.0  # seconds
    off: float = 0.0
    shift: float = 0.0  # so much of its rhythm is over at the beginning

    def state(self, time: float) -> str:
        if not self.on:
            return "on"
        passed = (time + self.shift) % (self.on + self.off)
        return "on" if passed < self.on else "soon" if passed >= self.on + self.off - SOON else "off"

    def changes_in(self, time: float) -> float:
        """Seconds until the beams go out, or come on. Those that never go out give 0."""
        if not self.on:
            return 0.0
        passed = (time + self.shift) % (self.on + self.off)
        return self.on - passed if passed < self.on else self.on + self.off - passed

    @property
    def middle(self) -> np.ndarray:
        return (np.array(self.start) + self.end) / 2

    def closest(self, point) -> np.ndarray:
        """The point of it that is closest to another one, seen from above."""
        start, way = np.array(self.start, dtype=float), np.subtract(self.end, self.start).astype(float)
        off = np.asarray(point, dtype=float)[:2] - start
        return start + way * min(max(float(off @ way / (way @ way)), 0.0), 1.0)

    def far(self, point) -> float:
        """How far a point is from it, seen from above."""
        return float(np.linalg.norm(np.asarray(point, dtype=float)[:2] - self.closest(point)))


CUBE = (7.55, 13.20)  # where the best piece of the white room stands
_x, _y = CUBE
LASERS = [
    Laser("hand", (1.62, 6.90), (4.45, 6.90), (0.32, 0.72)),
    Laser("hall_door", (-0.70, 8.84), (0.70, 8.84), (0.30, 0.68, 1.06), ON, OFF, 0.0),
    Laser("white_door", (5.30, 8.84), (6.70, 8.84), (0.30, 0.68, 1.06), ON, OFF, 20.0),
    Laser("hall_middle", (4.75, 7.05), (4.75, 4.95), (0.30, 0.68, 1.06), ON, OFF, 10.0),
    Laser("gallery_door", (-6.70, 8.84), (-5.30, 8.84), (0.30, 0.68, 1.06)),
    Laser("big_painting", (-8.15, 4.12), (-8.15, 7.88), (0.46,)),
    Laser("cube_west", (_x - 0.72, _y - 0.72), (_x - 0.72, _y + 0.72), (0.30, 0.68)),
    Laser("cube_south", (_x - 0.72, _y - 0.72), (_x + 0.72, _y - 0.72), (0.30, 0.68)),
    Laser("cube_east", (_x + 0.72, _y - 0.72), (_x + 0.72, _y + 0.72), (0.30, 0.68)),
]
RHYTHM = ON + OFF


def start_of(seed: int) -> tuple[float, float]:
    """Two shares between 0 and 1: of the rhythm of the beams, and of the round of the Listener, that are over when the
    game starts. Seed 0 is 0 and 0. The others are spread evenly, so that few seeds are alike."""
    return seed * 0.7548776662 % 1.0, seed * 0.5698402910 % 1.0


def lasers(seed: int = 0) -> list[Laser]:
    """The beams, with their rhythm moved by the seed. They all move by the same time, so that the gaps between them stay the same."""
    moved_by = start_of(seed)[0] * RHYTHM
    return [laser._replace(shift=(laser.shift + moved_by) % RHYTHM) if laser.on else laser for laser in LASERS]


BEAM, HALO = paint("ff1a14", glow=7.0), paint("ff2a22", glow=0.30, clear=0.96)
LAMP_OF = {"on": paint("ff1a10", rough=0.2, glow=0.8, coat=1.0), "soon": paint("ff8a0c", rough=0.2, glow=0.8, coat=1.0), "off": paint("16c456", rough=0.2, glow=0.7, coat=1.0)}


# On top of a post, and on a wall for the alarm: a foot with a cage of three hoops, and a ribbed dome
STATUS = turned([(0.0, 0.0), (0.0205, 0.0), (0.0205, 0.004), (0.0195, 0.005), (0.0205, 0.006), (0.0205, 0.010), (0.0195, 0.011), (0.0205, 0.012), (0.0205, 0.017), (0.0180, 0.0230), (0.0110, 0.0268), (0.0, 0.0278)], 32)
STATUS_CORE = join(*(ring(0.0200, 0.0009, (0, 0, z), 32, 8) for z in (0.0025, 0.0080, 0.0145)))
BEACON_GLASS = turned([(0.0, 0.020), (0.0560, 0.020), *(p for z in np.arange(0.026, 0.060, 0.008) for p in ((0.0560, z), (0.0540, z + 0.004))), (0.0535, 0.066), (0.0430, 0.082), (0.0240, 0.091), (0.0, 0.094)], 48)
BEACON = [
    turned([(0.0, 0.0), (0.0740, 0.0), (0.0740, 0.012), (0.0690, 0.021), (0.0600, 0.024), (0.0, 0.024)], 48), *(moved(screw(0.0050, 0.0025), (0.0655 * math.cos(a), 0.0655 * math.sin(a), 0.0205)) for a in np.arange(3) * math.tau / 3),
    *(moved(tube(hanging([(-0.066, 0, 0.015), (-0.066, 0, 0.062), (-0.036, 0, 0.098), (0.036, 0, 0.098), (0.066, 0, 0.062), (0.066, 0, 0.015)], 7), 0.0022, 8), yaw=a) for a in np.arange(3) * math.pi / 3),
]


def _box_around(model) -> Sight:
    low, high = bounds(model)
    return Sight([Box(tuple((high - low) / 2), tuple((high + low) / 2))])


def _posts() -> dict[tuple[float, float], tuple[set, float]]:
    """Heights of the eyes and the direction for every post."""
    found: dict = {}
    for laser in LASERS:
        yaw = math.atan2(laser.end[1] - laser.start[1], laser.end[0] - laser.start[0])
        for at in (laser.start, laser.end):
            found.setdefault(at, (set(), yaw))[0].update(laser.heights)
    return found


# Lamps for the alarm, high on the walls above the beams, and from where their light comes
ALARMS = [((x, y, 2.30), (x, y + math.copysign(0.16, y - 9.0), 2.24)) for x, y in ((0.98, 8.925), (6.98, 8.925), (-5.02, 8.925), (6.98, 9.075))]

# What of the robot can break a beam: places along its arm, its column and its mast, and how much is around each. Its base is
# lower than all of them.
_LINKS = [(frame, np.linspace(a, b, 8), radius) for frame, a, b, radius in ARM_CAPSULES]
_CART = Sight([Box((0.302, 0.232, 0.157), (0, 0, 0.303)), Box((0.012, 0.110, 0.215), (-0.325, 0, 0.535)), Box((0.115, 0.048, 0.070), (-0.45, 0, 0.835))])


def _places(robot) -> tuple[np.ndarray, np.ndarray]:
    x, y, turn, lift = (float(v) for v in robot[:4])
    frames = joint_frames(np.asarray(robot[4:11], dtype=float))
    column, mast = np.arange(0.27, ARM_MOUNT + lift, 0.05), np.arange(0.27, 1.42, 0.05)
    points = [line @ frames[k, :3, :3].T + frames[k, :3, 3] + (0, 0, lift) for k, line, _ in _LINKS]
    points += [np.column_stack([0 * column, 0 * column, column]), np.column_stack([MAST[0] + 0 * mast, MAST[1] + 0 * mast, mast])]
    wide = [*(np.full(len(line), radius) for _, line, radius in _LINKS), np.full(len(column), 0.10), np.full(len(mast), 0.022)]
    return np.vstack(points) @ turn_z(turn).T + (x, y, 0), np.concatenate(wide)


class Lasers(Peril):
    """Whoever breaks a beam loses health and sets off an alarm that is heard everywhere. Without the rule they are only light."""

    name = "lasers"
    rule, without = "lasers_hurt", "ONLY LIGHT"
    COSTS, AGAIN = 20.0, 2.0  # health, and for how many seconds beams have to be free before they cost anything again
    ALARM, FLASH = 8.0, 0.5  # seconds that it lasts, and that its lamps are on and off
    HEARD = 99.0  # metres

    def __init__(self, seed: int = 0):
        self.lasers = lasers(seed)
        self._time, self._alarm, self._robot = 0.0, -math.inf, None

    def draw(self, world) -> None:
        for laser in self.lasers:
            a, b = (np.array([*at, 0.0]) for at in (laser.start, laser.end))
            core = join(*(tube([a + (0, 0, z), b + (0, 0, z)], 0.0014, 8) for z in laser.heights))
            halo = join(*(tube([a + (0, 0, z), b + (0, 0, z)], 0.0048, 12) for z in laser.heights))
            way = (b - a) / np.linalg.norm(b - a)
            eyes = join(*(put(cylinder(0.0060, 0.0006, sides=20), at + (0, 0, z) + 0.0275 * out, out) for at, out in ((a, way), (b, -way)) for z in laser.heights))
            first = laser.state(0.0)
            world.add(f"laser_{laser.name}", [Part(join(core, eyes), BEAM), Part(halo, HALO)], shown=first == "on")
            world.add_lamp(f"laser_{laser.name}", (*((a + b) / 2)[:2], float(np.mean(laser.heights)) + 0.06), 0.02, (1.0, 0.07, 0.04), 7 / 0.02**2, shown=first == "on")
            for state, colour in LAMP_OF.items():
                caps, cores = (join(*(moved(part, (*at[:2], 1.171)) for at in (a, b))) for part in (STATUS, STATUS_CORE))
                world.add(f"laser_{laser.name}_{state}", [Part(caps, colour), Part(cores, colour._replace(glow=3 * colour.glow))], shown=first == state)
        plates, domes = ([put(part, at, (0, math.copysign(1.0, at[1] - 9.0), 0)) for at, _ in ALARMS for part in parts] for parts in (BEACON, [BEACON_GLASS]))
        world.add("high/alarm_plates", [Part(join(*plates), r.CASING)])
        world.add("high/alarm_dark", [Part(join(*domes), paint("5a0f0e", rough=0.10, coat=1.0))])
        world.add("high/alarm_lit", [Part(join(*domes), paint("ff2418", glow=4.0))], shown=False)
        for i, (_, at) in enumerate(ALARMS):
            world.add_lamp(f"alarm_{i}", at, 0.05, (1.0, 0.10, 0.05), 420 / 0.05**2, shown=False)

    def begin(self, env) -> None:
        self._time, self._alarm, self._steps = 0.0, -math.inf, 0
        self._broken = {laser.name: -math.inf for laser in self.lasers}  # when something was in it last
        self._sides: dict[str, float] = {}  # on which side the robot is of those that come and go
        self._around = [_box_around(v.kind.model) for v in env.house.valuables]

    def act(self, env, seconds) -> None:
        self._time, self._robot = env.game.time, np.array(env.robot[:2], dtype=float)

    def judge(self, env, seconds):
        if self.rule in env.off:
            return []
        self._steps += 1
        if self._steps % 2:
            return []
        time, body, carried = env.game.time, None, None
        for laser in self.lasers:
            on = laser.state(time) == "on"
            far = laser.far(env.robot)
            if laser.on and far < 1.0:
                self._passes(env, laser, on)
            near = far < 1.3, laser.far(env.cart.at) < 0.7
            if not on or not any(near):
                continue
            if near[0] and body is None:
                body, carried = _places(env.robot), self._carried(env)
            if not self._is_broken(laser, body if near[0] else None, [*(carried if near[0] else []), *([(env.cart, _CART)] if near[1] else [])]):
                continue
            free, self._broken[laser.name] = time - self._broken[laser.name], time
            if free > self.AGAIN and time - self._alarm > self.AGAIN:
                self._alarm = time
                env.game.tell("alarm", laser.name)
                env.game.hurt(self.COSTS, "laser")
                env.noises.append(Noise(laser.middle, self.HEARD, "alarm"))
        return []

    @staticmethod
    def _is_broken(laser: Laser, body, others) -> bool:
        for z in laser.heights:
            start, end = np.array([*laser.start, z]), np.array([*laser.end, z])
            if body is not None:
                points, wide = body
                way = end - start
                along = np.clip((points - start) @ way / (way @ way), 0, 1)
                if np.any(np.linalg.norm(points - start - along[:, None] * way, axis=1) < wide):
                    return True
            if any(not sight.free(*pose.points_into(np.array([start, end]))) for pose, sight in others):
                return True
        return False

    def _carried(self, env) -> list:
        """What the hand holds: where it is, and a box around it."""
        if not env.grips:
            return []
        found, row = [], env.held
        if row is not None:
            found.append((env.thing(row), self._around[row]))
        grip = env.world.sim.robot.grip().at
        for name, (around, knob) in HOODS.items():
            hood = env.thing(env.world.loose_rows[name])
            if np.linalg.norm(hood.points_out((0, 0, knob)) - grip) < 0.05:
                found.append((hood, Sight([around])))
        return found

    def _passes(self, env, laser: Laser, on: bool) -> None:
        """Tell when the robot goes through beams while they are off."""
        way, off = np.subtract(laser.end, laser.start), env.robot[:2] - laser.start
        side, before = float(way[0] * off[1] - way[1] * off[0]), self._sides.get(laser.name, 0.0)
        self._sides[laser.name] = side if 0 < off @ way < way @ way else 0.0
        if before * self._sides[laser.name] < 0 and not on and env.game.time - self._broken[laser.name] > 4.0:
            env.game.tell("through", laser.name)

    def now(self):
        states, since = [laser.state(self._time) for laser in self.lasers], self._time - self._alarm
        near, x, y = self._nearest()
        return {
            "on": [s == "on" for s in states], "soon": [s == "soon" for s in states], "alarm": since < self.ALARM and since % (2 * self.FLASH) < self.FLASH,
            "rings": since < self.ALARM, "near": near, "x": round(x, 3), "y": round(y, 3), "left": round(self.lasers[near].changes_in(self._time), 2),
        }

    def _nearest(self) -> tuple[int, float, float]:
        """Of the beams, the one that is closest to the robot, and the point of it that is."""
        if self._robot is None:
            return 0, *map(float, self.lasers[0].middle)
        points = [laser.closest(self._robot) for laser in self.lasers]
        near = int(np.argmin([np.linalg.norm(p - self._robot) for p in points]))
        return near, float(points[near][0]), float(points[near][1])

    def sign(self, now):
        if not now:
            return None
        laser, left = self.lasers[int(now["near"])], float(now["left"])
        at = float(now["x"]), float(now["y"])
        if now["rings"]:
            return Sign("RING THE ALARM", "strikes", at)
        if not laser.on:
            return Sign("ALWAYS LIT", "wary", at)
        if now["on"][int(now["near"])]:
            return Sign(f"LIT FOR {max(math.ceil(left), 1)} S", "wary", at)
        return Sign(f"OUT FOR {max(math.ceil(left), 1)} S", "calm" if left > SOON else "wary", at)

    def dress(self, world, now) -> None:
        for laser, on, soon in zip(self.lasers, now["on"], now["soon"]):
            state = "on" if on else "soon" if soon else "off"
            world.show_added(f"laser_{laser.name}", state == "on")
            world.show_lamp(f"laser_{laser.name}", state == "on")
            for other in LAMP_OF:
                world.show_added(f"laser_{laser.name}_{other}", other == state)
        alarm = bool(now.get("alarm", False))
        world.show_added("high/alarm_lit", alarm)
        world.show_added("high/alarm_dark", not alarm)
        for i in range(len(ALARMS)):
            world.show_lamp(f"alarm_{i}", alarm)

    def marks(self, now) -> list[Mark]:
        return [Mark((laser.start, laser.end), KEY[0][2]) for laser, on in zip(self.lasers, now.get("on", [True] * len(self.lasers))) if on]


# ---------------------------------------------------------------- lamps under the ceiling


class Spot(NamedTuple):
    """A lamp that shines in a cone. That of an ordinary room has a power of 1600."""

    at: tuple[float, float]
    target: tuple[float, float, float]
    power: float
    half: float = 24.0  # degrees
    colour: tuple[float, float, float] = (1.0, 0.92, 0.80)
    dying: bool = False

    @property
    def eye(self) -> np.ndarray:
        return np.array([*self.at, 2.41])


ICE = (0.80, 0.90, 1.0)
SPOTS = [
    Spot((0.85, -0.65), (1.75, -1.75, 0.4), 90, 30, dying=True),
    Spot((7.0, 0.55), (7.95, 1.55, 0.7), 110, 26, (1.0, 0.80, 0.62)),
    Spot((-1.9, 6.7), (-1.30, 7.65, 0.95), 150, 20),
    Spot((4.75, 5.35), (3.55, 4.30, 0.4), 150, 26, ICE, True),
    Spot((6.9, 7.0), (7.9, 7.9, 0.6), 130, 24),
    Spot((-7.45, 6.6), (-8.9, 6.0, 1.30), 230, 38),
    Spot((-7.35, 7.4), (-7.85, 8.9, 1.25), 190, 36, dying=True),
    Spot((-5.0, 7.3), (-4.2, 8.9, 1.25), 150, 32),
    Spot((_x - 0.55, _y - 0.85), (_x, _y, 0.62), 260, 17, ICE),
    Spot((7.9, 11.0), (8.9, 11.4, 1.2), 150, 36, ICE),
]
DEAD = [((0.0, 1.4), (0.3, 2.6, 0.5)), ((-6.6, 5.0), (-7.8, 3.1, 1.2)), ((5.0, 13.4), (4.4, 14.9, 1.2)), ((6.2, 4.6), (7.6, 4.1, 0.4)), ((-5.0, 5.2), (-4.2, 3.2, 1.2))]
MOON = Spot((0.55, 4.70), (3.15, 7.55, 0.30), 7600, 13.5, (0.62, 0.76, 1.0))


def _burns(number: int, time: float) -> bool:
    """A dying lamp goes out for moments, always in the same way."""
    passed = (time + 1.7 * number) % 6.0
    return not (passed < 0.12 or 0.30 < passed < 0.42 or 0.55 < passed < 1.15 or 3.10 < passed < 3.22)


class Lamps(Peril):
    """The lamps that shine in cones, and the moon."""

    name = "spots"

    def __init__(self):
        self._time, self._dark = 0.0, False

    def draw(self, world) -> None:
        pen = world._draw
        for i, spot in enumerate(SPOTS):
            eye, target = spot.eye, np.array(spot.target)
            way = (target - eye) / np.linalg.norm(target - eye)
            pen.torch(f"{LAMPS}/spot_{i}", eye + 0.075 * way, quat_of(looking(eye, target)), spot.colour, BRIGHTER * spot.power / 0.0009, spot.half)
        eye = np.array([*MOON.at, 9.0])
        pen.torch(f"{LAMPS}/moon", eye, quat_of(looking(eye, np.array(MOON.target))), MOON.colour, MOON_BRIGHTER * MOON.power / 0.0009, MOON.half)
        self._lit = [True] * len(SPOTS)

    def act(self, env, seconds) -> None:
        self._time, self._dark = env.game.time, env.game.all_done

    def now(self):
        return {"lit": [not self._dark and (not spot.dying or _burns(i, self._time)) for i, spot in enumerate(SPOTS)]}

    def dress(self, world, now) -> None:
        for i, lit in enumerate(now["lit"]):
            if self._lit[i] != bool(lit):
                self._lit[i] = bool(lit)
                world._draw.show(f"{LAMPS}/spot_{i}", bool(lit))


# ---------------------------------------------------------------- glass over two of the exhibits

# A box around each hood, and how high above its foot the middle of its knob is
HOODS = {"glass_box": (Box((0.125, 0.125, 0.130), (0, 0, 0.130)), 0.248), "glass_bell": (Box((0.105, 0.105, 0.094), (0, 0, 0.094)), 0.174)}


class Glass(Peril):
    """Tells when a hood comes off. There are no rules about them."""

    name = "glass"

    def begin(self, env) -> None:
        self._on = {name: float(env.poses[env.world.loose_rows[name]][2]) for name in HOODS}

    def judge(self, env, seconds):
        for name, high in list(self._on.items()):
            if env.poses[env.world.loose_rows[name]][2] > high + 0.12:
                del self._on[name]
                env.game.tell("glass", name)
        return []


def _glass_box() -> tuple[tuple, list[Part], float]:
    """A box without a floor, standing on z = 0, its solids, and how heavy it is."""
    w, h, t = 0.125, 0.225, 0.0035
    glass, edge = paint("e4f2f1", rough=0.03, clear=0.93), paint("a9c4bf", rough=0.12, coat=1.0)  # cut edges of glass are green
    walls = [Box((w, t, h / 2), (0, s * (w - t), h / 2)) for s in (1, -1)] + [Box((t, w - 2 * t, h / 2), (s * (w - t), 0, h / 2)) for s in (1, -1)]
    lid = Box((w, w, t), (0, 0, h + t))
    knob = cylinder(0.017, 0.016, (0, 0, h + 2 * t + 0.016), 18)
    rims = [block((w, 0.0015, 0.0008), (0, s * (w - 0.0015), z)) for s in (1, -1) for z in (0.0008, h + 2 * t)] + [block((0.0015, w, 0.0008), (s * (w - 0.0015), 0, z)) for s in (1, -1) for z in (0.0008, h + 2 * t)]
    rims += [block((0.0009, 0.0009, h / 2), (sx * (w - 0.0008), sy * (w - 0.0008), h / 2)) for sx in (1, -1) for sy in (1, -1)]
    grip = turned([(0.0, 0.0), (0.0168, 0.0), (0.0170, 0.0020), (0.0150, 0.0050), (0.0142, 0.0100), (0.0150, 0.0150), (0.0170, 0.0190), (0.0172, 0.0270), (0.0155, 0.0308), (0.0110, 0.0320), (0.0, 0.0322)], 40)
    model = [Part(join(*(block(b.half, b.center) for b in (*walls, lid))), glass), Part(join(*rims), edge), Part(moved(grip, (0, 0, h + 2 * t)), r.GILT)]
    return (*walls, lid, knob), model, 0.7


def _glass_bell() -> tuple[tuple, list[Part], float]:
    radius, h, t, sides = 0.105, 0.150, 0.0035, 10
    glass, edge = paint("e4f2f1", rough=0.03, clear=0.93), paint("a9c4bf", rough=0.12, coat=1.0)
    half = radius * math.tan(math.pi / sides)
    walls = [Box((t, half, h / 2), ((radius - t) * math.cos(a), (radius - t) * math.sin(a), h / 2), a) for a in np.arange(sides) * math.tau / sides]
    lid = cylinder(radius, 0.004, (0, 0, h + 0.004), 20)
    knob = cylinder(0.015, 0.015, (0, 0, h + 0.024), 16)
    dome = [(radius, 0.0), *((radius * math.cos(a) ** 0.7, 0.105 + 0.052 * math.sin(a)) for a in np.linspace(0, 1.44, 16)), (0.012, 0.1572)]
    inner = [(max(x - 0.004, 0.002), z - (0.004 if i else -0.0005)) for i, (x, z) in enumerate(dome)]
    shell = turned([*dome, *inner[::-1]], 64)
    grip = turned([(0.0, 0.1550), (0.0140, 0.1555), (0.0142, 0.1590), (0.0126, 0.1625), (0.0124, 0.1665), (0.0142, 0.1710), (0.0155, 0.1765), (0.0154, 0.1825), (0.0125, 0.1875), (0.0060, 0.1893), (0.0, 0.1895)], 40)
    model = [Part(shell, glass), Part(ring(radius - 0.0018, 0.0022, (0, 0, 0.0022), 64, 8), edge), Part(grip, r.GILT)]
    return (*walls, lid, knob), model, 0.5


# ---------------------------------------------------------------- what stands where


class _Builder:
    """Collects furniture and goods. Places are metres from the middle of a room, turns are degrees: at 0
    a piece looks north, at 90 west."""

    def __init__(self, rooms):
        self.rooms, self.pieces, self.goods, self.loose = rooms, [], [], []

    def _add(self, cell, placed: Placed, goods) -> Placed:
        piece = placed.piece
        whole = Piece(piece.name, merged(piece.model), piece.solids, piece.width, piece.depth, piece.spots, piece.glows, merged(piece.high) if piece.high else [])
        placed = Placed(whole, placed.at, placed.yaw)
        self.pieces.append((cell, placed))
        for spot, (name, worth, turn) in goods.items():
            self.goods.append(Valuable(KINDS[name], worth, tuple(map(float, placed.out(piece.spots[spot].at))), placed.yaw + math.radians(turn), cell))
        return placed

    def put(self, cell, piece: Piece, x: float, y: float, turn: float = 0.0, goods={}) -> Placed:
        """By its origin, which is the middle of what stands freely."""
        return self._add(cell, Placed(piece, (ROOM * cell[0] + x, ROOM * cell[1] + y), math.radians(turn)), goods)

    def stand(self, cell, piece: Piece, x: float, y: float, turn: float = 0.0, goods={}) -> Placed:
        """By the middle of a piece whose origin is at its back."""
        dx, dy = (turn_z(math.radians(turn)) @ (0, piece.depth / 2, 0))[:2]
        return self.put(cell, piece, x - dx, y - dy, turn, goods)

    def wall(self, cell, piece: Piece, side: str, along: float = 0.0, goods={}) -> Placed:
        room = Room(cell, "")
        against(room, piece, side, along)
        return self._add(cell, room.pieces[0], goods)

    def floor(self, cell, name: str, worth: int, x: float, y: float, turn: float = 0.0) -> None:
        self.goods.append(Valuable(KINDS[name], worth, (ROOM * cell[0] + x, ROOM * cell[1] + y, 0.0), math.radians(turn), cell))


@cache
def _furnished() -> _Builder:
    rooms = _plan()
    b = _Builder(rooms)
    for i, (cell, (_, _, walls)) in enumerate(ROOMS.items()):
        room = rooms[cell]
        b.put(cell, r.lining(frozenset(room.doors), frozenset(room.open), seed=i, dust="a59e92" if room.look.ground[0].green < 0.38 else "3a342b", **walls), 0, 0)
        for x in (1.50, -1.50) if cell in EXITS else (0.0,):  # where the weak light of every room comes from, see house.lamps
            b.put(cell, r.safety_light(), x, 0.0)
    for cell, side in TO_EXITS:
        b.wall(cell, r.exit_sign(), side)
        x, y = {"n": (0, 2.05), "e": (2.05, 0), "s": (0, -2.05), "w": (-2.05, 0)}[side]
        b.put(cell, r.floor_arrow(), x, y, {"n": 0, "e": -90, "s": 180, "w": 90}[side])
    for (x, y), (heights, yaw) in _posts().items():
        cell = round(x / ROOM), round(y / ROOM)
        b.put(cell, r.laser_post(sorted(heights)), x - ROOM * cell[0], y - ROOM * cell[1], math.degrees(yaw))
    for at, target, alive in [*((s.at, s.target, True) for s in SPOTS), *((*d, False) for d in DEAD)]:
        cell = round(at[0] / ROOM), round(at[1] / ROOM)
        b.put(cell, r.spotlight(np.array(target) - (*at, 2.41), alive), at[0] - ROOM * cell[0], at[1] - ROOM * cell[1])

    hall = 0, 0
    b.stand(hall, r.ticket_desk(), -1.80, -1.72, -90, {0: ("car", 1000, 30)})
    for x, whole in ((-1.02, True), (-1.76, True), (-2.50, False)):
        b.put(hall, r.turnstile(not whole), x, 1.86, 180)
    for x, whole in ((1.02, True), (1.76, False), (2.50, True)):
        b.put(hall, r.turnstile(not whole), x, 0.98, 0)
    b.put(hall, r.big_letter("A", real("worn_metal_red", "8a2c22", rough=0.45)), 2.28, -1.22, 45)
    b.put(hall, r.big_letter("R", real("worn_metal_yellow", "b5852a", rough=0.45)), 1.76, -1.76, 45)
    b.put(hall, r.big_letter("T", real("worn_metal_blue", "33507a", rough=0.45), lying=True), 1.22, -2.30, 20)
    cells = [c for c in rooms if c != (0, -1)]
    pairs = [(cell, other) for cell in cells for other in rooms[cell].doors.values() if other in cells and other > cell]
    b.put(hall, r.plan_board(cells, pairs, EXITS, hall), -1.06, -0.80, 180)
    b.stand(hall, r.plinth(0.76, chipped=True), -1.72, 2.58, 180, {0: ("tooth", 600, 20)})
    b.stand(hall, r.tipped_plinth(), 1.90, 2.50, 8)
    b.put(hall, r.rubble(1, 0.7), 1.3, 2.3)
    b.put(hall, r.rubble(2, 0.5), -2.2, -0.9)
    b.put(hall, r.ducts(5.6), 0, 2.3)

    cafe = 1, 0
    b.wall(cafe, r.cafe_counter(), "s", 0.0, {0: ("cocktail", 4800, 200)})
    b.wall(cafe, r.bottle_fridge(), "s", 2.10)
    b.wall(cafe, r.shop_shelf(), "n", -1.85, {0: ("banana bow", 1000, 0), 1: ("plane", 1700, 70)})
    b.put(cafe, r.bistro(), 2.02, 1.52, 0, {0: ("toast", 550, 100)})
    b.wall(cafe, r.neon_word("CAFE", 0.40, 1.52, "pink", dead="F"), "n", 1.80)
    b.put(cafe, r.postcards(), -2.30, -1.62)
    trolley = b.stand(cafe, r.cake_trolley(), -1.38, -1.22, 0, {0: ("gem burger", 6500, 0)})
    b.put(cafe, r.rubble(3, 0.4, _painted("c4b79d")), -0.9, 2.4)

    west, east = (0, 1), (1, 1)
    b.put(west, r.skylight(12.0, 6.0, (-1.75, 1.75, 0.15, 2.75), rooms[west].look.ground[0]), 3.0, 0.0)
    b.put(west, r.giant_hand(), 2.98, 1.72, 0, {0: ("cubic sculpture", 4700, 15)})
    b.put(west, r.giant_foot(), 3.55, -1.72, 168)
    b.put(west, r.endless_column(), -2.35, 2.35)
    b.stand(west, r.plinth(0.92), -1.30, 1.62, -45, {0: ("wire figure", 2600, 0)})
    b.stand(west, r.plinth(0.55, 0.44, True), 1.30, 2.30, 180, {0: ("ladybug", 1600, -40)})
    b.put(west, r.fallen_statue(), -2.05, -2.25)
    b.put(west, r.rubble(4, 0.8), -1.7, -1.3)
    b.stand(west, r.bench(), 1.55, -2.40, 0)
    b.put(west, r.rubble(5, 0.9), 4.2, 0.95)
    b.put(west, r.cable([(-2.9, 0.9), (-1.9, 1.05), (-1.0, 0.2), (0.6, 0.35), (2.0, 0.8), (2.4, 1.3)]), 0, 0)
    b.put(east, r.stone_ring(), 1.95, 1.95, 45)
    b.put(east, r.cube_heap(), 1.95, -1.95, 20)
    b.wall(east, r.giant_ear(), "e", 0.0)
    b.stand(east, r.plinth(0.34, 0.60), 2.26, 0.0, 90, {0: ("pacifier", 4000, 0)})
    b.put(east, r.mobile(), -0.6, 0.1)
    b.stand(east, r.plinth(0.98, 0.36, True), -1.05, -2.35, 0, {0: ("plane", 1500, 60)})

    gallery = -1, 1
    b.wall(gallery, r.painting("face", 2.30, 1.95, 0.32, 1), "w", 0.0)
    b.wall(gallery, r.painting("circles", 1.70, 1.62, 0.42, 1, frame=r.GILT), "n", -1.82)
    b.wall(gallery, r.painting("arcs", 1.70, 1.45, 0.50, 4), "n", 1.82)
    b.wall(gallery, r.painting("splash", 1.72, 1.70, 0.38, 2, torn=True), "s", -1.82)
    b.wall(gallery, r.leaning_painting("stripes", 1.40, 1.60, 3), "s", 1.86)
    b.wall(gallery, r.painting("bands", 1.70, 1.30, 0.58, 2, frame=r.GILT), "e", 1.84)
    b.wall(gallery, r.painting("circles", 1.60, 1.50, 0.44, 5, torn=True), "e", -1.84)
    b.stand(gallery, r.bench(real("Leather014", "4f1a20", rough=0.42)), -1.12, 0.0, 90)
    b.stand(gallery, r.plinth(0.80, 0.34), -2.44, 1.30, -90, {0: ("handface", 2600, 0)})
    b.stand(gallery, r.plinth(0.90), 1.50, 1.42, 135, {0: ("goldfish", 1700, 60)})
    b.stand(gallery, r.tipped_plinth(), 1.35, -1.50, 25)
    b.put(gallery, r.rope(1.30), -1.75, 2.20)
    b.put(gallery, r.rubble(6, 0.6, _painted("63212b")), 1.0, -1.2)

    store = -1, 0
    b.wall(store, r.canvas_rack(), "s", -1.85)
    b.wall(store, r.crate_wall(), "s", 0.45)
    b.wall(store, r.cast_shelf(), "w", 0.35, {0: ("cool brain", 600, 0), 1: ("tooth", 550, 0)})
    b.put(store, r.covered("figure", 1), 1.72, 1.72, 30)
    b.put(store, r.covered("bust", 2), 2.42, 2.38, 10)
    b.put(store, r.covered("dog", 3), -2.10, 2.30, 20)
    b.stand(store, r.crate(0.62, 0.52, 0.50, 5), -1.18, 1.62, -60, {0: ("monkey box", 2500, 0)})
    b.stand(store, r.open_crate(), 2.02, -1.55, 0)
    b.put(store, r.work_lamp(), -0.98, -0.95, -38)
    b.put(store, r.ducts(5.6), 0, -1.0)
    b.put(store, r.cable([(-0.7, -1.3), (-1.4, -1.6), (-2.2, -1.2), (-2.88, -1.3)]), 0, 0)

    films = -1, 2
    b.wall(films, r.film_screen(), "n", 0.0)
    b.put(films, r.projector(), 1.42, -1.72, 14)
    b.put(films, Piece("light cone", [Part(r.light_cone((1.30, -1.45, 1.12), (0.0, 2.84, 1.355), 2.9, 1.65), paint("a9d4ff", glow=0.22, clear=0.965))], [], 1, 1), 0, 0)
    for x, y, turn, colour, good in ((-1.40, 1.30, 12, r.ORANGE, {}), (-2.15, 1.85, -20, r.TEAL, {}), (1.45, 1.25, 25, r.PINK, {}), (2.20, 1.80, 5, r.YELLOW, {})):
        b.put(films, r.seat(colour), x, y, turn, good)
    b.stand(films, r.plinth(0.66, 0.40), -1.45, -1.40, -30, {0: ("cubic tower", 950, 10)})
    b.put(films, r.covered("figure", 5), -2.35, -2.30, -40)
    b.stand(films, r.plinth(0.84), 2.35, -1.35, 60, {0: ("goldfish", 1500, 0)})

    lights = 0, 2
    b.wall(lights, r.television_pile(), "n", -0.15)
    for x, colour, alive in ((-2.42, "pink", True), (-1.82, "violet", True), (-1.22, "cyan", True), (1.42, "yellow", True), (2.02, "white", False), (2.62, "green", True)):
        b.put(lights, r.neon_gate(colour, alive=alive), x, 0.0, 90)
    b.put(lights, r.light_tubes(), -2.10, -2.10, -45)
    b.put(lights, r.hanging_shapes(), 1.85, -1.90)
    b.stand(lights, r.plinth(0.80, 0.38, colour=r.BLACK), 1.55, -1.62, 45, {0: ("uranium mug", 6500, 160)})
    b.stand(lights, r.plinth(0.62, 0.38, colour=r.BLACK), -1.30, -1.42, -60, {0: ("cool brain", 550, 20)})

    white = 1, 2
    cube = b.stand(white, r.plinth(0.45, 0.46), _x - ROOM, _y - 2 * ROOM, 0, {0: ("gumball", 7000, 180)})
    b.wall(white, r.painting("planes", 1.90, 1.80, 0.40, 0, frame=r.BLACK), "e", -0.95)
    b.stand(white, r.bench(real("leather_white", "a39b8c", rough=0.42)), 1.05, -1.75, 90)
    b.stand(white, r.plinth(0.72, 0.40), -1.50, 1.55, -90, {0: ("handface", 2400, 0)})
    b.stand(white, r.tipped_plinth(), 2.05, -2.45, 5)
    b.put(white, r.rubble(8, 0.6, _painted("c3c0b9")), 1.5, -2.2)

    near, far = EXITS
    b.wall(near, r.shutter(), "e", 0.0)
    b.wall(near, r.pallets(), "s", 1.55)
    b.wall(near, r.oil_drums(), "n", 2.10)
    b.put(near, r.beacon(), -1.75, 1.75)
    b.wall(far, r.shutter(), "w", 0.0)
    b.wall(far, r.pallets(), "n", -1.60)
    b.wall(far, r.crate_wall(), "s", 1.60)
    b.put(far, r.beacon(), 1.75, 1.75)

    for name, (solids, model, mass), placed in (("glass_box", _glass_box(), cube), ("glass_bell", _glass_bell(), trolley)):
        x, y, z = placed.out(placed.piece.spots[0].at)
        b.loose.append(Loose(name, mass, solids, merged(model), (float(x), float(y), float(z) + 0.001), placed.yaw))
    return b


def house(seed: int = 0):
    rooms, b = _plan(), _furnished()
    for cell, placed in b.pieces:
        rooms[cell].pieces.append(placed)
    goal = int(0.7 * QUOTA_CURVE[LEVEL - 1] * sum(v.worth for v in b.goods) / len(EXITS))
    return complete(LEVEL, seed, rooms, list(b.goods), list(EXITS), goal=goal, loose=list(b.loose), night=NIGHT, sky="kloppenheim_02_puresky", torch=1.0)


def perils(house) -> list[Peril]:
    return [Lamps(), Lasers(house.seed), Glass(), Listener(start_of(house.seed)[1]), LightsOut()]
