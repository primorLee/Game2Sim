"""Makes the house of a level from a seed: rooms, walls, furniture, valuables, truck and exits.

As in the game, a level is put together from square rooms on a grid with doorways in the middle of
their sides. It starts at the truck. Extraction rooms and dead ends have a single door. The rooms
here are 6 metres wide, which is our own choice; the game's are 15 units.

The house stands on z = 0. The middle of cell (i, j) is at (ROOM * i, ROOM * j), and the truck is
in cell (0, -1).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache, partial
from itertools import product
from typing import NamedTuple

import numpy as np

from haul import decor, furniture as f
from haul.decor import CUT, DOOR_HIGH, DOOR_WIDE, WALL, WALL_HIGH, ceiling_lamp
from haul.furniture import Glow, Piece, finished
from haul.hardware import nut, pipe, put, screw
from haul.joinery import disc, tiled
from haul.paint import Paint, paint
from haul.rules import dead_ends, extraction_points, most_valuables, most_worth, quota, rooms
from haul.robot import ARM_FAR, CLOSEST, STEP_BACK
from haul.shapes import Box, Mesh, Model, Part, block, bounds, cylinder, gaps, join, merged, moved, outline, placed, prism, ring, rounded_block, split, turned, upright
from haul.stuff import real
from haul.things import KINDS, Kind
from haul.turns import turn_z

ROOM = 6.0
INSIDE = ROOM / 2 - WALL / 2  # from the middle of a room to its walls
BEHIND = 1.0  # so far an outer wall goes on, unseen, behind its other side
LANE = 0.70  # half the width that stays free between a doorway and the middle of a room

SIDES = {"n": (0, 1), "e": (1, 0), "s": (0, -1), "w": (-1, 0)}
OPPOSITE = {"n": "s", "e": "w", "s": "n", "w": "e"}
Cell = tuple[int, int]

PLATFORM = 0.80  # half the side of an extraction platform
TRUCK_HALF = np.array([1.15, 1.25])  # inside, across and along
TRUCK_AT = np.array([0.0, -1.45])  # its middle, from the middle of its room
BUTTON_RADIUS, BUTTON_DEEP = 0.05, 0.015
LAMP = 62000  # how strong the light of a room is


@dataclass(frozen=True)
class Style:
    """What a kind of room looks like and what stands in it."""

    floor: str  # planks, tiles, concrete, or laid if one photograph shows all of it
    ground: tuple[Paint, Paint]
    panel: Paint  # the lower part of its walls
    wall: Paint
    lamp: tuple[float, float, float]
    along: tuple[Callable[[], Piece], ...]  # pieces for the walls
    big: tuple[Callable[[], Piece], ...] = ()  # pieces that need a whole corner of the room
    corner: tuple[Callable[[], Piece], ...] = ()
    strength: float = 1.0
    ceiling: Paint | None = None  # seen by the robot, and not from outside; it keeps out the light of the sky
    over: str = ""  # its lamp under the ceiling, see haul.decor
    plain: bool = False  # without frames on the lower part of its walls
    paper: tuple[str, Paint] | None = None  # what is printed on its walls, see haul.decor, and in which colour
    cloth: Paint = real("gingham_check", "7d8478", rough=0.9, wide=0.42)  # of its curtains
    frame: Paint = f.OAK_DARK  # around its doors
    pit: Paint = real("castle_brick_07", "5a4e45", lay="upright")  # the sides of its pits
    kerb: Paint = real("used_metal_yellow", wide=1.2)  # along their edges
    pipes: bool = False  # below its ceiling runs a thick one


def _wood(name: str, code: str, wide: float = 0.9, rough: float = 0.46, coat: float = 0.04) -> Paint:
    return real(name, code, wide=wide, rough=rough, coat=coat)


def _paper(code: str, print_: str, kind: str) -> dict:
    """The upper part of a wall: the colour of its paper, and what is printed on it."""
    return {"wall": real("Wallpaper001A", code, lay="upright"), "paper": (kind, real("Wallpaper002A", print_, rough=0.5, lay="upright"))}


def _velvet(code: str) -> Paint:
    return real("velour_velvet", code, rough=0.8)


def _boards(a: str, b: str) -> tuple[Paint, Paint]:
    """Two shades of the boards of a floor, which many feet have worn."""
    return _wood("wood_table_worn", a, 0.7, 0.38, 0.0), decor.darker(_wood("wood_cabinet_worn_long", b, 1.6, 0.42, 0.0), 0.74)


WARM, COOL, GREENISH = (1.0, 0.78, 0.53), (0.90, 0.96, 1.0), (1.0, 0.90, 0.70)
PLASTER, SCREED = decor.PLASTER, real("concrete_slab_wall", "8f8c86", lay="upright")
CREAMY = _wood("white_maple_veneer", "9d937d", 0.8, 0.45, 0.10)  # paint that was white once
STYLES = {
    "hall": Style("tiles", (real("Marble020", "b7ab98", rough=0.26, lay="grain"), real("Marble016", "36332d", rough=0.24, lay="grain")), _wood("wood_table_001", "4a3021", 1.5, 0.42, 0.05), lamp=WARM, **_paper("6a6d61", "7c7f70", "stripes"),
                  along=(f.console, f.sideboard, f.fireplace), corner=(f.armour, f.clock, f.pedestal, f.plant), strength=0.48, ceiling=PLASTER, over="candles", cloth=_velvet("2f3d2f")),
    "library": Style("planks", _boards("5f4835", "6b523d"), _wood("rosewood_veneer1", "44301f", 1.6, 0.45, 0.05), lamp=WARM, **_paper("414b41", "5b6452", "trellis"),
                     along=(f.bookcase, f.desk, partial(f.bookcase, 1), f.console, partial(f.bookcase, 2)), big=(f.sitting_group,), corner=(f.floor_lamp, f.pedestal, f.clock), strength=0.62, ceiling=PLASTER, over="glasses", cloth=_velvet("4d2a22")),
    "dining room": Style("planks", _boards("634b38", "6f5642"), _wood("rosewood_veneer1", "4f3022"), lamp=WARM, **_paper("58302d", "734740", "damask"),
                         along=(f.sideboard, f.fireplace, f.console), big=(f.dining_table,), corner=(f.plant, f.pedestal, f.floor_lamp), strength=0.70, ceiling=PLASTER, over="shades", cloth=_velvet("4a1f22")),
    "drawing room": Style("laid", (real("herringbone_parquet", "604731", rough=0.32, lay="upright"),) * 2, CREAMY, lamp=WARM, **_paper("4e5a57", "64716b", "damask"),
                          along=(f.piano, f.console, f.fireplace, f.sideboard), big=(f.sitting_group,), corner=(f.floor_lamp, f.plant, f.pedestal), strength=0.46, ceiling=PLASTER, over="glasses", cloth=_velvet("6b5a35"), frame=CREAMY),
    "bedroom": Style("planks", _boards("66503d", "725a45"), CREAMY, lamp=WARM, **_paper("837c69", "5b6263", "sprigs"),
                     along=(f.dresser, f.wardrobe, f.nightstand, f.console), big=(f.bed,), corner=(f.floor_lamp, f.pedestal, f.plant), strength=0.46, ceiling=PLASTER, over="bowl", cloth=_velvet("4f4a58"), frame=CREAMY),
    "kitchen": Style("laid", (real("floor_tiles_06", "78726a", rough=0.40, lay="upright"),) * 2, real("long_white_tiles", "c9c4b4", rough=0.22, lay="upright"), real("painted_plaster_wall", "ada491"), (1.0, 0.83, 0.62),
                     (f.kitchen_counter, lambda: f.kitchen_counter(True), f.sideboard, f.rack), (f.dining_table,), (f.barrels, f.plant), 0.50, PLASTER, "globe", True, frame=CREAMY),
    "study": Style("planks", _boards("574230", "614b37"), _wood("lacquered_cherry_wood", "3b261a"), lamp=WARM, **_paper("5f4e31", "7a6643", "trellis"),
                   along=(f.desk, f.bookcase, f.dresser, partial(f.bookcase, 1), f.console), corner=(f.clock, f.pedestal, f.armour, f.floor_lamp), strength=0.68, ceiling=PLASTER, over="bowl", cloth=_velvet("3a4334")),
    "pantry": Style("laid", (real("brown_floor_tiles", "857460", rough=0.6, lay="upright"),) * 2, real("grey_plaster", "645c4c", wide=1.9, lay="upright"), real("whitewashed_brick", "8d8374", lay="upright"), GREENISH,
                    (f.crates, f.rack, partial(f.crates, 1), f.sideboard), (), (f.barrels,), 0.58, SCREED, "enamel", True, frame=_wood("oak_veneer_01", "50402f", rough=0.7, coat=0.0)),
    "extraction": Style("concrete", (real("garage_floor", "74736d"),) * 2, real("painted_concrete", "4d5f50", wide=3.7, lay="upright"), real("concrete_wall_008", "7d817f"), COOL,
                        (f.rack, f.crates), (), (f.barrels,), 0.60, SCREED, "tubes", True, frame=real("Metal028", "3b3d3c", rough=0.5, metal=0.2), pipes=True),
    "truck": Style("concrete", (real("concrete_floor_worn_001", "5f6163"),) * 2, real("concrete_wall_006", "5c5a57"), real("concrete_wall_008", "7a7a75"), COOL, (), ceiling=SCREED, plain=True, pipes=True),
}
ROOM_KINDS = ["library", "dining room", "drawing room", "bedroom", "kitchen", "study"]


class Pit(NamedTuple):
    """A hole in the floor of a room, as seen from the room's middle. Its sides follow the lines
    between the tiles, which are half a metre apart."""

    low: tuple[float, float]
    high: tuple[float, float]
    lava: bool = False


class Loose(NamedTuple):
    """Something that physics moves and that is worth nothing: a glass hood, a wagon, the body of a
    monster. `fixed` names the ways in which it cannot move: "x y z" along the axes of the house and
    "rx ry rz" around them."""

    name: str
    mass: float  # kg
    solids: tuple
    model: Model
    at: tuple[float, float, float]
    yaw: float = 0.0
    fixed: str = ""
    surface: str = "plain"
    drag: float = 0.05
    castors: tuple = ()  # wheels that roll and swivel freely: the radius and the middle of each


class Placed(NamedTuple):
    """A piece of furniture somewhere in the house."""

    piece: Piece
    at: tuple[float, float]
    yaw: float

    def out(self, point) -> np.ndarray:
        return turn_z(self.yaw) @ np.asarray(point, dtype=float) + (*self.at, 0.0)

    def boxes(self) -> list[Box]:
        return [Box(b.half, tuple(self.out(b.center)), b.yaw + self.yaw) for b in self.piece.solids]


@dataclass
class Room:
    cell: Cell
    kind: str
    doors: dict[str, Cell] = field(default_factory=dict)  # by side
    pieces: list[Placed] = field(default_factory=list)
    open: set[str] = field(default_factory=set)  # sides without a wall, which are among the doors too
    pits: list[Pit] = field(default_factory=list)
    look: Style | None = None  # if it is not what rooms of its kind look like

    @property
    def middle(self) -> np.ndarray:
        return ROOM * np.array(self.cell, dtype=float)

    @property
    def style(self) -> Style:
        return self.look or STYLES[self.kind]


class Valuable(NamedTuple):
    kind: Kind
    worth: int  # dollars at the start
    at: tuple[float, float, float]
    yaw: float
    room: Cell


class Button(NamedTuple):
    """A big button on a post, pressed from above."""

    at: tuple[float, float, float]  # the top of its cap
    yaw: float  # of the post's screen, which looks along x


@dataclass
class House:
    level: int
    seed: int
    rooms: dict[Cell, Room]
    valuables: list[Valuable]
    exits: list[Cell]  # extraction rooms
    buttons: list[Button]  # one for every extraction room, then the truck's
    cart: tuple[float, float, float]  # where it starts: x, y and turn
    robot: tuple[float, float, float]
    goal: int = 0  # dollars for each exit, if the rule of the original does not say it
    loose: list[Loose] = field(default_factory=list)
    switches: list[Button] = field(default_factory=list)  # more buttons, for whatever a peril does with them
    night: float = 95.0  # how bright it is where no lamp shines
    sky: str = ""  # what is above it where there is no ceiling, a photograph of haul.stuff
    torch: float = 0.0  # how bright the lamps of the robot itself are, 1 at most

    @property
    def quota(self) -> int:
        """Dollars to bring to each exit."""
        return self.goal or quota(self.level, sum(v.worth for v in self.valuables))

    def room_at(self, point) -> Cell | None:
        cell = (round(point[0] / ROOM), round(point[1] / ROOM))
        return cell if cell in self.rooms else None

    @property
    def truck(self) -> np.ndarray:
        """The middle of the truck."""
        return self.rooms[0, -1].middle + TRUCK_AT


# ---------------------------------------------------------------- the plan


def make_house(level: int = 1, seed: int = 0) -> House:
    """The same level and seed always make the same house."""
    for attempt in range(200):
        rng = np.random.default_rng([level, seed, attempt])
        plan = _grid(level, rng)
        if plan is not None:
            break
    else:
        raise ValueError(f"found no plan for a house of level {level} with seed {seed}")
    found, exits = plan
    for room in found.values():
        _furnish(room, rng)
    return complete(level, seed, found, _valuables(found, level, rng), exits)


def complete(level: int, seed: int, found: dict[Cell, Room], valuables: list[Valuable], exits: list[Cell], **more) -> House:
    """With a button for each of its exits and one in the truck, where the cart and the robot are."""
    buttons = []
    for cell in exits:
        room = found[cell]
        side = next(iter(room.doors))
        into = -np.array(SIDES[side], dtype=float)
        across = np.array([-into[1], into[0]])
        post = room.middle + (into * 0.55 + across) * 1.12
        buttons.append(Button((*post, 0.78), math.atan2(-into[1], -into[0])))
    dock = found[0, -1].middle + TRUCK_AT
    buttons.append(Button((dock[0] - 0.92, dock[1] - 0.20, 0.78), 0.0))
    return House(
        level,
        seed,
        found,
        valuables,
        exits,
        buttons,
        cart=(dock[0], dock[1] + 0.45, math.pi / 2),
        robot=(dock[0], dock[1] - 0.72, math.pi / 2),
        **more,
    )


def _grid(level: int, rng) -> tuple[dict[Cell, Room], list[Cell]] | None:
    """Rooms and their doorways, or None if the house has no place for all its exits."""
    found = {(0, -1): Room((0, -1), "truck"), (0, 0): Room((0, 0), "hall")}
    connect(found, (0, -1), "n")
    kinds = list(rng.permutation(ROOM_KINDS))
    normal = [(0, 0)]
    while len(normal) < rooms(level):
        cell, side = _free_side(found, normal, level, rng) or (None, None)
        if cell is None:
            return None
        new = _beside(cell, side)
        found[new] = Room(new, str(kinds[(len(normal) - 1) % len(kinds)]))
        connect(found, cell, side)
        normal.append(new)
    for cell in normal:  # some rooms next to each other get another doorway
        for side in ("n", "e"):
            if _beside(cell, side) in normal and side not in found[cell].doors and rng.random() < 0.35:
                connect(found, cell, side)
    exits: list[Cell] = []
    for i in range(extraction_points(level)):
        choices = _free_sides(found, normal, level)
        if not choices:
            return None
        far = _distances(found, (0, -1))
        rng.shuffle(choices)
        if i % 2 == extraction_points(level) % 2 - 1 or i == extraction_points(level) - 1:
            choices.sort(key=lambda c: -far[c[0]])  # one of them is as far as possible
        cell, side = choices[0]
        new = _beside(cell, side)
        found[new] = Room(new, "extraction")
        connect(found, cell, side)
        exits.append(new)
    for _ in range(dead_ends(level)):
        choice = _free_side(found, normal, level, rng)
        if choice is None:
            return None
        new = _beside(*choice)
        found[new] = Room(new, "pantry")
        connect(found, *choice)
    return found, exits


def _beside(cell: Cell, side: str) -> Cell:
    dx, dy = SIDES[side]
    return cell[0] + dx, cell[1] + dy


def connect(found, cell: Cell, side: str) -> None:
    """A doorway between a room and the one on that side of it."""
    other = _beside(cell, side)
    found[cell].doors[side] = other
    found[other].doors[OPPOSITE[side]] = cell


def _free_sides(found, cells, level: int) -> list[tuple[Cell, str]]:
    wide = 2 if level < 15 else 3  # 25 rooms leave no gap in a square of 5 by 5
    return [
        (cell, side)
        for cell in cells
        for side in SIDES
        if _beside(cell, side) not in found and abs(_beside(cell, side)[0]) <= wide and 0 <= _beside(cell, side)[1] <= 4
    ]


def _free_side(found, cells, level: int, rng) -> tuple[Cell, str] | None:
    choices = _free_sides(found, cells, level)
    return choices[rng.integers(len(choices))] if choices else None


def _distances(found, start: Cell) -> dict[Cell, int]:
    far, todo = {start: 0}, [start]
    for cell in todo:
        for other in found[cell].doors.values():
            if other not in far:
                far[other] = far[cell] + 1
                todo.append(other)
    return far


# ---------------------------------------------------------------- furniture


@cache
def made(make: Callable[[], Piece]) -> Piece:
    """The same piece for all that ask for it, ready to be drawn."""
    return finished(make())


def _furnish(room: Room, rng) -> None:
    """Every corner of a room gets either one big piece or one piece on each of its walls. The
    ways between the doorways and the middle stay free."""
    style = room.style
    if room.kind == "truck":
        return
    along = [style.along[i] for i in rng.permutation(len(style.along))]
    big = [style.big[i] for i in rng.permutation(len(style.big))]
    corner = [style.corner[i] for i in rng.permutation(len(style.corner))]
    corners = [(sx, sy) for sx in (1, -1) for sy in (1, -1)]
    rng.shuffle(corners)
    if room.kind == "extraction":
        (side,) = room.doors
        away = [c for c in corners if np.dot(c, SIDES[side]) < 0]
        corners = away[:1]
    for number, (sx, sy) in enumerate(corners):
        walls = [("n" if sy > 0 else "s", sx), ("e" if sx > 0 else "w", sy)]
        if big and number == 0:
            side, along_wall = walls[rng.integers(2)]
            piece = made(big[0])
            against(room, piece, side, along_wall * (INSIDE - 0.10 - max(piece.width / 2, 0.75)))
            continue
        for side, along_wall in walls:
            if along:
                against(room, made(along.pop()), side, along_wall * 1.48)
        if corner:
            piece = made(corner.pop())
            yaw = math.atan2(-sy, -sx) - math.pi / 2  # it looks to the middle of the room
            back = np.array([sx, sy]) * (INSIDE - 0.03 - piece.width / 2 * 0.72)
            room.pieces.append(Placed(piece, tuple(room.middle + back), yaw))


def against(room: Room, piece: Piece, side: str, along: float) -> None:
    """Put a piece at a wall, so far along it from the middle: to the east, or to the north."""
    into = -np.array(SIDES[side], dtype=float)
    yaw = math.atan2(into[1], into[0]) - math.pi / 2
    if abs(into[0]) > 0.5:
        at = np.array([-into[0] * (INSIDE - 0.02), along])
    else:
        at = np.array([along, -into[1] * (INSIDE - 0.02)])
    room.pieces.append(Placed(piece, tuple(room.middle + at), yaw))


# ---------------------------------------------------------------- valuables


def _valuables(found: dict[Cell, Room], level: int, rng) -> list[Valuable]:
    free: dict[str, list[tuple[Cell, np.ndarray]]] = {"tiny": [], "small": [], "medium": []}
    for cell, room in found.items():
        boxes = outline([b for placed in room.pieces for b in placed.boxes()])
        for placed in room.pieces:
            for spot in placed.piece.spots:
                at = placed.out(spot.at)
                if _can_stand_at(room, at, boxes):
                    free[spot.size].append((cell, at))
        if room.kind not in ("truck", "extraction"):
            free["tiny" if rng.random() < 0.5 else "small"].append((cell, _on_the_floor(room, rng)))
    # As in the game: sizes are drawn at random until the house is worth enough.
    places, kinds = {}, {}
    for size, spots in free.items():
        rng.shuffle(spots)
        places[size] = spots[: most_valuables(size, level)]
        some = [k for k in KINDS.values() if k.size == size]
        kinds[size] = [some[i] for _ in range(5) for i in rng.permutation(len(some))]
    chosen: list[Valuable] = []
    while any(places.values()) and sum(v.worth for v in chosen) < most_worth(level):
        size = str(rng.choice([size for size, spots in places.items() if spots]))
        (cell, at), kind = places[size].pop(), kinds[size].pop()
        worth = 100 * round(rng.uniform(*kind.worth) / 100)
        chosen.append(Valuable(kind, worth, tuple(map(float, at)), float(rng.uniform(-math.pi, math.pi)), cell))
    return chosen


def _can_stand_at(room: Room, at: np.ndarray, boxes: list[Box]) -> bool:
    """Whether the robot finds a place on the floor from which its arm gets there."""
    turns = np.arange(24) * math.tau / 24
    look = np.column_stack([np.cos(turns), np.sin(turns)])
    for far in ARM_FAR:
        stand = at[:2] - far * look
        behind = stand - STEP_BACK * look
        inside = np.abs(np.stack([stand, behind]) - room.middle).max(axis=(0, 2)) < INSIDE - CLOSEST
        if np.any(inside & (np.minimum(gaps(stand, boxes), gaps(behind, boxes)) > CLOSEST + 0.02)):
            return True
    return False


def _on_the_floor(room: Room, rng) -> np.ndarray:
    """Somewhere beside the ways through a room."""
    taken = [np.array(p.at) for p in room.pieces if p.piece.depth > 1.2]
    corners = [np.array([sx, sy]) * 1.25 for sx in (1, -1) for sy in (1, -1)]
    rng.shuffle(corners)
    for corner in corners:
        at = room.middle + corner
        if all(np.linalg.norm(at - t) > 2.2 for t in taken):
            return np.array([*at, 0.0])
    return np.array([*(room.middle + (0.0, 0.0)), 0.0])


# ---------------------------------------------------------------- walls and floors


class Side(NamedTuple):
    """One side of a room, with its wall."""

    room: Room
    line: np.ndarray  # the middle of the wall
    yaw: float  # turns +y to the inside of the room
    door: bool
    first: bool  # not yet met from the room behind it


def _sides(house: House):
    seen = set()
    for room in house.rooms.values():
        for side, direction in SIDES.items():
            if side in room.open:
                continue
            into = -np.array(direction, dtype=float)
            line = room.middle - into * ROOM / 2
            key = tuple(np.round(line * 2).astype(int))
            yaw = math.atan2(into[1], into[0]) - math.pi / 2
            yield Side(room, line, yaw, side in room.doors, key not in seen)
            seen.add(key)


def walls(house: House) -> list[Box]:
    """What is solid of them. Physics pushes what got into a wall out of it on the nearer side. That
    must never be the outside, so an outer wall is far thicker than what is seen of it, also around
    the corners of the house, and an inner wall that ends at one goes on inside of it."""
    found = []
    for room, line, yaw, door, first in _sides(house):
        behind = 2 * line - room.middle  # the middle of the next cell
        along = ROOM * turn_z(yaw)[:2, 0]
        beyond = {s: [house.room_at(at + s * along) for at in (room.middle, behind)] for s in (-1, 1)}
        if house.room_at(behind) is None:
            x0, x1 = (s * (ROOM / 2 + (WALL / 2 if beyond[s][1] else BEHIND)) for s in (-1, 1))
            found.append(_wall_box(line, yaw, x0, x1, -BEHIND / 2, 0, WALL_HIGH, WALL + BEHIND))
        elif first:
            ends = {s * ROOM / 2: s * (ROOM / 2 + (0 if all(beyond[s]) else BEHIND)) for s in (-1, 1)}
            found += [_wall_box(line, yaw, ends.get(x0, x0), ends.get(x1, x1), 0, z0, z1, WALL) for x0, x1, z0, z1 in _spans(door)]
    return found


def shell(house: House) -> tuple[Model, Model]:
    """Floors and walls up to CUT, and the rest of the walls."""
    low: Model = []
    high: Model = []
    core = paint("2a2522", rough=0.9)
    face = WALL / 2 - 0.004
    for room in house.rooms.values():
        low += [Part(moved(mesh, (*room.middle, 0)), colour) for mesh, colour in _floor(room)]
        if room.style.ceiling:
            high.append(Part(block((ROOM / 2, ROOM / 2, 0.02), (*room.middle, WALL_HIGH + 0.02)), room.style.ceiling))
    for number, (room, line, yaw, door, first) in enumerate(_sides(house)):
        style, villa = room.style, room.look is None  # the hand-made houses line their walls themselves
        for x0, x1, z0, z1 in _spans(door):
            if first:
                for a, b, bucket in ((z0, min(z1, CUT), low), (max(z0, CUT), z1, high)):
                    if b > a:  # it goes on below the floor, or light would creep through
                        bucket.append(Part(_wall_mesh(line, yaw, x0, x1, 0, a or -0.03, b, WALL - 0.02), core))
            # The skin of the wall in this room's colours.
            for a, b, colour, thick in (
                (z0, min(z1, CUT if villa else 0.95), style.panel, 0.010),
                (max(z0, CUT if villa else 0.95), min(z1, CUT), style.panel, 0.030),
                (max(z0, CUT), z1, style.wall, 0.006),
            ):
                if b > a:
                    skin = Part(_wall_mesh(line, yaw, x0, x1, face, a or -0.01, b, thick), colour)
                    (low if b <= CUT else high).append(skin)
            if z0 == 0 and (style.plain or not villa):
                low.append(Part(_wall_mesh(line, yaw, x0, x1, face, 0, 0.10, 0.034), style.panel))
                if not style.plain:
                    low.append(Part(_panels(line, yaw, x0, x1, face), style.panel))
        if villa:
            outer = house.room_at(2 * line - room.middle) is None
            seen = decor.face(style, door, outer, _standing(room, line, yaw), 3 * number, np.random.default_rng([house.seed, house.level, number]))
            seen += [*decor.lining(style.frame), decor.THRESHOLD, *decor.hinges()] if door and first else []
            for mesh, colour in placed(seen, (*line, 0), yaw):
                for half, bucket in zip(split(mesh, CUT), (low, high)):
                    bucket += [Part(half, colour)] if half else []
        elif door and first:
            low += [Part(moved(m, (*line, 0), yaw), style.frame) for m in _door_frame(low=True)]
            high += [Part(moved(m, (*line, 0), yaw), style.frame) for m in _door_frame(low=False)]
    for cell, room in house.rooms.items():
        if cell in house.exits and room.style.ceiling:
            high += placed(_press_hole(), (*room.middle, 0))
        if room.look is None and not room.style.plain:
            high.append(Part(moved(decor.ceiling(), (*room.middle, 0)), room.style.ceiling))
            high += placed(decor.webs(cell, room.style.ceiling), (*room.middle, 0))
        over = room.style.over or ("cage" if cell in house.exits and room.style.strength > 0.2 else "")
        for x, y in _lamp_places(house, cell) if over else ():
            high += placed(ceiling_lamp(over), (*(room.middle + (x, y)), WALL_HIGH))
        if room.kind == "truck" and room.look is None:
            high += placed(decor.gate_lamp(), (*(room.middle + (0, INSIDE)), decor.GATE_LAMP), math.pi) + placed(ceiling_lamp("tubes"), (*room.middle, WALL_HIGH))
    return merged(low), merged(high)


def _lamp_places(house: House, cell: Cell) -> list[tuple[float, float]]:
    """Where in a room its light comes from: the middle, but both sides of a press. "tubes" are two lamps already."""
    aside = cell in house.exits and house.rooms[cell].style.over != "tubes"
    return [(1.50, 0.0), (-1.50, 0.0)] if aside else [(0.0, 0.0)]


def _standing(room: Room, line, yaw) -> list[tuple[float, float, float]]:
    """What stands at a wall: from where to where along it, and how high it is."""
    found, boxes = [], []
    for piece in room.pieces:
        low, high = bounds([*piece.piece.model, *piece.piece.high])  # more is seen than what is solid
        boxes += [*piece.boxes(), Box(tuple((high - low) / 2), tuple(piece.out((low + high) / 2)), piece.yaw)]
    for half, center, turn in boxes:
        x, y, z = turn_z(-yaw) @ (np.asarray(center) - (*line, 0))
        c, s = abs(math.cos(turn - yaw)), abs(math.sin(turn - yaw))
        if y - s * half[0] - c * half[1] < 0.45:
            wide = c * half[0] + s * half[1]
            found.append((x - wide, x + wide, z + half[2]))
    return found


def _spans(open_side: bool) -> list[tuple[float, float, float, float]]:
    """Parts of a wall: from, to, and their heights."""
    end = ROOM / 2
    if not open_side:
        return [(-end, end, 0.0, WALL_HIGH)]
    door = DOOR_WIDE / 2
    return [(-end, -door, 0.0, WALL_HIGH), (door, end, 0.0, WALL_HIGH), (-door, door, DOOR_HIGH, WALL_HIGH)]


def _wall_box(line, yaw, x0, x1, y, z0, z1, thick) -> Box:
    at = turn_z(yaw) @ np.array([(x0 + x1) / 2, y, (z0 + z1) / 2]) + (*line, 0.0)
    return Box(((x1 - x0) / 2, thick / 2, (z1 - z0) / 2), tuple(at), yaw)


def _wall_mesh(line, yaw, x0, x1, y, z0, z1, thick) -> Mesh:
    half, at, turn = _wall_box(line, yaw, x0, x1, y, z0, z1, thick)
    return moved(block(half), at, turn)


def _panels(line, yaw, x0, x1, face) -> Mesh:
    """Panelling along the lower part of a wall: boards around fields, with a moulding at their edges."""
    count = max(1, round((x1 - x0) / 0.62))
    wide, z0, z1, y = (x1 - x0) / count, 0.21, 0.84, face + 0.005
    parts = [block(((x1 - x0) / 2, 0.005, (b - a) / 2), ((x0 + x1) / 2, y + 0.005, (a + b) / 2)) for a, b in ((0.10, z0), (z1, 0.95))]
    for i in range(count + 1):
        half = 0.045 if 0 < i < count else 0.0225
        parts.append(block((half, 0.0048, (z1 - z0) / 2), (x0 + wide * i + (half if i == 0 else -half if i == count else 0), y + 0.0048, (z0 + z1) / 2)))
    for i in range(count):
        a, b = x0 + wide * i + 0.045, x0 + wide * (i + 1) - 0.045
        parts += [block((0.007, 0.0075, (z1 - z0) / 2), (x, y + 0.0075, (z0 + z1) / 2)) for x in (a + 0.007, b - 0.007)]
        parts += [block(((b - a) / 2, 0.0075, 0.007), ((a + b) / 2, y + 0.0075, z)) for z in (z0 + 0.007, z1 - 0.007)]
        parts.append(block(((b - a) / 2 - 0.045, 0.0045, (z1 - z0) / 2 - 0.045), ((a + b) / 2, y + 0.0045, (z0 + z1) / 2)))
    return moved(join(*parts), (*line, 0), yaw)


def _door_frame(low: bool) -> list[Mesh]:
    """The lining of a doorway, with a casing of two steps on both sides of the wall."""
    x, z0, z1 = DOOR_WIDE / 2, (0.0 if low else CUT), (CUT if low else DOOR_HIGH + 0.05)
    parts, y = [], WALL / 2
    for wide, deep, off in ((0.020, y + 0.006, 0.0), (0.100, 0.0, 0.0), (0.022, 0.0, 0.092)):  # lining, casing, its outer edge
        thick = 0.012 if off == 0 else 0.017
        for t in (1, -1) if deep == 0 else (0,):
            at, half = t * (y + 0.004 + thick), deep or thick
            parts += [block((wide / 2, half, (z1 - z0) / 2), (s * (x - 0.023 + off + wide / 2), at, (z0 + z1) / 2)) for s in (1, -1)]
            if not low:
                parts.append(block((x - 0.023 + off + wide, half, wide / 2), (0, at, DOOR_HIGH - 0.020 + off + wide / 2)))
    return parts


def _floor(room: Room) -> Model:
    if room.pits:
        return _floor_with_pits(room)
    a, b = room.style.ground
    rng = np.random.default_rng([abs(room.cell[0]) + 7, room.cell[1] + 9])
    half = ROOM / 2
    if room.style.floor == "tiles":
        size, dark, light = 0.5, [], []
        for i in range(round(ROOM / size)):
            for j in range(round(ROOM / size)):
                at = (-half + size * (i + 0.5), -half + size * (j + 0.5), -0.02)
                (light if (i + j) % 2 else dark).append(block((size / 2 - 0.004, size / 2 - 0.004, 0.02), at))
        return [Part(join(*light), a), Part(join(*dark), b), _bed(half)]
    if room.style.floor == "laid":
        return [Part(block((half, half, 0.02), (0, 0, -0.02)), a)]
    if room.style.floor == "planks":
        parts: list[list[Mesh]] = [[], [], []]
        nails = []
        for i in range(40):
            y, x = -half + 0.15 * (i + 0.5), -half - rng.uniform(0, 1.8)
            while x < half:
                long = rng.uniform(1.5, 2.15)
                x0, x1 = max(x, -half), min(x + long, half)
                if x1 - x0 > 0.02:  # none of them lies quite even
                    parts[rng.integers(3)].append(moved(block(((x1 - x0) / 2 - 0.001, 0.0737, 0.02)), ((x0 + x1) / 2, y, -0.0202), roll=rng.normal(0, 0.0022)))
                    nails += [(end + rng.normal(0, 0.003), y + side + rng.normal(0, 0.004)) for end in (x0 + 0.018, x1 - 0.018) for side in (0.045, -0.045)]
                x += long
        shades = [a, b, f.replace_shade(a, 0.86)]
        return [Part(join(*p), c) for p, c in zip(parts, shades)] + [Part(tiled([disc(0, 0, 0.0033, n=7)], nails, 0.0003, lying=True), NAIL), _bed(half)]
    fields, edge = [[], []], 0.997
    for i in range(3):
        for j in range(3):
            fields[(i + j) % 2].append(block((edge, edge, 0.02), (-2 + 2 * i, -2 + 2 * j, -0.02)))
    spots = [part for x, y, wide in rng.uniform((-2.4, -2.4, 0.10), (2.4, 2.4, 0.34), (3, 3)) for part in decor.stain(a, x, y, wide, wide * rng.uniform(0.6, 1.2), (-half, half, -half, half), rng, decor.OIL)]
    spots = [Part(piece, part.colour) for part in spots for x in (-2, 0, 2) for y in (-2, 0, 2) if (piece := decor._within(part.mesh, x - edge, x + edge, y - edge, y + edge))]  # the joints stay open
    return [Part(join(*fields[0]), a), Part(join(*fields[1]), b), *placed(spots, (0, 0, -decor.PAPER), roll=math.pi / 2), _bed(half)]


LAVA, LAVA_CRUST, ABYSS = real("Lava004", "ff5a14", glow=5.0, wide=1.6), real("Lava005", "ffb02e", glow=7.0, wide=0.6), paint("08080a", rough=1.0)
PIT_DEEP, LAVA_DEEP = 2.2, 0.42  # metres


def _floor_with_pits(room: Room) -> Model:
    """Tiles, but for those that are missing, and what is seen below."""
    a, b = room.style.ground
    half, size = ROOM / 2, 0.5
    tiles: list[list[Mesh]] = [[], []]
    beds = []
    for i in range(round(ROOM / size)):
        for j in range(round(ROOM / size)):
            x, y = -half + size * (i + 0.5), -half + size * (j + 0.5)
            if not any(p.low[0] < x < p.high[0] and p.low[1] < y < p.high[1] for p in room.pits):
                tiles[(i + j) % 2].append(block((size / 2 - 0.004, size / 2 - 0.004, 0.02), (x, y, -0.02)))
                beds.append(block((size / 2, size / 2, 0.02), (x, y, -0.024)))
    model = [Part(join(*tiles[0]), a), Part(join(*tiles[1]), b), Part(join(*beds), GROUT)]
    style = room.style
    for low, high, lava in room.pits:
        deep = LAVA_DEEP if lava else PIT_DEEP
        x, y = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
        w, d = (high[0] - low[0]) / 2, (high[1] - low[1]) / 2
        sides = [block((w, 0.02, deep / 2), (x, y + s * (d + 0.02), -0.044 - deep / 2)) for s in (1, -1)]
        sides += [block((0.02, d, deep / 2), (x + s * (w + 0.02), y, -0.044 - deep / 2)) for s in (1, -1)]
        rim = [block((w, 0.04, 0.012), (x, y + s * (d + 0.03), -0.006)) for s in (1, -1)]
        rim += [block((0.04, d + 0.07, 0.012), (x + s * (w + 0.03), y, -0.006)) for s in (1, -1)]
        model += [Part(join(*sides), style.pit), Part(join(*rim), style.kerb)]
        model.append(Part(block((w, d, 0.01), (x, y, -deep - 0.01)), LAVA if lava else ABYSS))
        if lava:
            rng = np.random.default_rng([round(10 * abs(x)) + 1, round(10 * abs(y)) + 1])
            glows = [cylinder(rng.uniform(0.05, 0.16), 0.004, (x + rng.uniform(-w, w) * 0.85, y + rng.uniform(-d, d) * 0.85, -deep + 0.004), 14) for _ in range(9)]
            model.append(Part(join(*glows), LAVA_CRUST))
    return model


def pits(house: House) -> list[Pit]:
    """All holes in the floor, as seen from the house."""
    found = []
    for room in house.rooms.values():
        x, y = room.middle
        found += [Pit((x + p.low[0], y + p.low[1]), (x + p.high[0], y + p.high[1]), p.lava) for p in room.pits]
    return found


def floors(house: House) -> list[Box]:
    """What everything stands on: one slab, or several around the pits."""
    holes, far = pits(house), 60.0
    if not holes:
        return [Box((far, far, 0.05), (0, 0, -0.05))]
    lines = sorted({-far, far, *(p.low[1] for p in holes), *(p.high[1] for p in holes)})
    slabs = []
    for y0, y1 in zip(lines, lines[1:]):
        x = -far
        for a, b in [*sorted((p.low[0], p.high[0]) for p in holes if p.low[1] < (y0 + y1) / 2 < p.high[1]), (far, far)]:
            if a > x + 1e-6:
                slabs.append(Box(((a - x) / 2, (y1 - y0) / 2, 0.05), ((a + x) / 2, (y0 + y1) / 2, -0.05)))
            x = max(x, b)
    for low, high, lava in holes:  # the bottom, on which a cart comes to rest
        deep = LAVA_DEEP if lava else PIT_DEEP
        slabs.append(Box(((high[0] - low[0]) / 2 + 0.3, (high[1] - low[1]) / 2 + 0.3, 0.05), ((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, -deep - 0.25)))
    return slabs


GROUT, NAIL = real("concrete_floor_02", "38342f"), paint("16120e", rough=0.7, metal=0.4)  # what is between tiles and below boards, and what holds these


def _bed(half: float) -> Part:
    return Part(block((half, half, 0.02), (0, 0, -0.024)), GROUT)


# ---------------------------------------------------------------- truck, platforms and buttons

HAZARD, BLACK = real("used_metal_yellow", wide=1.6), real("Metal028", "2a2b2c", rough=0.5, metal=0.3)
RUBBER, STEEL = real("Plastic012A", "1f1f20", rough=0.8), real("Metal063", "8b8c8b", rough=0.36)
TRUCK_PAINT, TRUCK_IN = real("painted_metal_shutter", "b9b4a8", rough=0.5, lay="upright"), real("plywood", "8f7350", wide=1.2, rough=0.6)
TREAD = real("DiamondPlate009", "5c5751", rough=0.45, metal=0.6)


def truck_parts() -> tuple[Model, Model, list[Box]]:
    """The truck's open loading space, seen from its middle, with its back door towards +y. Its
    lower part, its upper part and what of it is solid."""
    x, y = TRUCK_HALF
    solids = [
        Box((0.05, y + 0.05, 1.05), (x + 0.05, 0, 1.05)),
        Box((0.05, y + 0.05, 1.05), (-x - 0.05, 0, 1.05)),
        Box((x + 0.10, 0.05, 1.05), (0, -y - 0.05, 1.05)),
    ]
    low: Model = [Part(block((x, y, 0.004), (0, 0, 0.004)), TREAD)]
    high: Model = []
    for i, (half, at, _) in enumerate(solids):
        low.append(Part(block((half[0], half[1], CUT / 2), (at[0], at[1], CUT / 2)), TRUCK_PAINT))
        low.append(Part(block((half[0] - 0.002, half[1] - 0.002, 0.001), (at[0], at[1], CUT - 0.0005 + 0.0002 * i)), STEEL))  # its edge in pictures from above
        high.append(Part(block((half[0], half[1], (2.1 - CUT) / 2), (at[0], at[1], (2.1 + CUT) / 2)), TRUCK_PAINT))
    # Sheets of plywood inside, with rails of steel to lash things to
    rows = np.linspace(-y, y + 0.047, 3)
    for bucket, z0, z1, rail in ((low, 0.03, CUT, 0.52), (high, CUT + 0.004, 2.06, 1.42)):
        sheets = [block((0.005, (b - a) / 2 - 0.002, (z1 - z0) / 2), (s * (x - 0.005), (a + b) / 2, (z0 + z1) / 2)) for s in (1, -1) for a, b in zip(rows, rows[1:])]
        sheets += [block((x / 2 - 0.001, 0.005, (z1 - z0) / 2), (s * x / 2, -y + 0.005, (z0 + z1) / 2)) for s in (1, -1)]
        rails = [block((0.004, y - 0.03, 0.055), (s * (x - 0.014), 0, rail)) for s in (1, -1)] + [block((x - 0.03, 0.004, 0.055), (0, -y + 0.014, rail))]
        slots = [block((0.0045, 0.022, 0.008), (s * (x - 0.0145), yy, rail + dz)) for s in (1, -1) for yy in np.arange(-y + 0.1, y - 0.05, 0.10) for dz in (0.028, -0.028)]
        bucket += [Part(join(*sheets), TRUCK_IN), Part(join(*rails), STEEL), Part(join(*slots), RUBBER)]
        # The frame around the back door, and rails along the other edges
        edges = [block((0.058, 0.012, (z1 - z0) / 2 + 0.015), (s * (x + 0.05), y + 0.060, (z0 + z1) / 2)) for s in (1, -1)]
        edges += [block((0.022, 0.022, (z1 - z0) / 2 + 0.015), (s * (x + 0.082), -y - 0.082, (z0 + z1) / 2)) for s in (1, -1)]
        for z, wide, tall in ((0.05, 0.004, 0.05), (0.62, 0.007, 0.022)) if bucket is low else ((2.085, 0.057, 0.022),):
            edges += [block((wide, y + 0.052, tall), (s * (x + 0.106 - wide), 0, z)) for s in (1, -1)] + [block((x + 0.106, wide, tall), (0, -y - 0.106 + wide, z))]
        bucket.append(Part(join(*edges), STEEL))
    low += _striped(-x, x, y - 0.115, y - 0.005, 0.0085)
    for s in (1, -1):
        # Its lamps: one case with three ribbed glasses
        at, down = (s * (x + 0.05), y + 0.072), -math.pi / 2
        low.append(Part(join(moved(rounded_block((0.050, 0.148, 0.011), 0.016), (*at, 0.49), roll=down), block((0.055, 0.035, 0.09), (s * (x + 0.05), y + 0.085, 0.14))), RUBBER))
        for z, colour in ((0.584, paint("430805", rough=0.14, glow=0.03, coat=1.0)), (0.490, paint("7d4505", rough=0.14, coat=1.0)), (0.396, paint("5f5e59", rough=0.14, coat=1.0))):
            glass = [moved(rounded_block((0.041, 0.043, 0.008), 0.012), (at[0], at[1] + 0.011, z), roll=down)]
            low.append(Part(join(*glass, *(block((0.036, 0.0012, 0.0016), (at[0], at[1] + 0.0194, z + dz)) for dz in np.linspace(-0.033, 0.033, 9))), colour))
        low.append(Part(join(*(put(screw(0.0045, 0.002), (at[0] + dx, at[1] + 0.0108, z), (0, 1, 0)) for dx in (0.040, -0.040) for z in (0.352, 0.628))), STEEL))
    # A tube across, from which the lamp hangs
    bow = [block((0.018, 0.018, 0.15), (s * (x + 0.05), 0, 2.24)) for s in (1, -1)] + [block((x + 0.068, 0.018, 0.018), (0, 0, 2.408))]
    high += [Part(join(*bow), STEEL), *placed(ceiling_lamp("cage"), (0, 0, 2.39))]
    return merged(low), merged(high), solids


def _striped(x0, x1, y0, y1, z, wide=0.10, thick=0.0008) -> Model:
    """A band of yellow and black stripes that lies along x, with its upper side at z."""
    slant, black = y1 - y0, []
    for a in np.arange(x0 - slant, x1, 2 * wide):
        corners = [(a, y0), (a + wide, y0), (a + wide + slant, y1), (a + slant, y1)]
        inside = [(min(max(px, x0), x1), py) for px, py in corners]
        if inside[1][0] - inside[0][0] > 0.004 or inside[2][0] - inside[3][0] > 0.004:
            if inside[1][0] - inside[0][0] > 0.004 and inside[2][0] - inside[3][0] > 0.004:
                black.append(prism(inside, z - thick, z))
    return [Part(block(((x1 - x0) / 2, (y1 - y0) / 2, thick / 2), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.0004 - thick / 2)), HAZARD), Part(join(*black), RUBBER)]


def platform_model(on: Paint) -> Model:
    """An extraction platform, seen from its middle: a frame in the floor, and in it the plate that weighs what stands on it.
    `on` is the colour of the strip of light between them."""
    p, turns, lit = PLATFORM, np.arange(4) * math.pi / 2, decor.darker(on, 0.42)._replace(glow=0.22 * on.glow, rough=0.22, coat=0.8)
    frame = rounded_block((p, p, 0.0024), 0.03, (0, 0, 0.0024))
    band = [part for a in turns for part in placed(_striped(-p + 0.10, p - 0.012, p - 0.088, p - 0.012, 0.0072), yaw=a)]
    strip = [moved(block((p - 0.112, 0.005, 0.0012), (0, p - 0.106, 0.0058)), yaw=a) for a in turns]
    seat = [moved(block((p - 0.092, 0.013, 0.0004), (0, p - 0.105, 0.0051)), yaw=a) for a in turns]
    quarter = (p - 0.120) / 2
    plates = [block((quarter - 0.0015, quarter - 0.0015, 0.0010), (x, y, 0.0056)) for x in (quarter, -quarter) for y in (quarter, -quarter)]
    marks = [moved(block((0.09, 0.006, 0.0005), (0.22 - 0.09, 0.22, 0.0064)), yaw=a) for a in turns] + [moved(block((0.006, 0.084, 0.0005), (0.22, 0.226 - 0.09, 0.0064)), yaw=a) for a in turns]
    places = [(x, y) for x in (0.030, quarter, 2 * quarter - 0.030) for y in (0.030, quarter, 2 * quarter - 0.030) if x != quarter or y != quarter]
    screws = [moved(screw(0.0085, 0.0012), (x, y, 0.0062), yaw=0.7 * i) for i, (x, y) in enumerate((sx * x, sy * y) for sx in (1, -1) for sy in (1, -1) for x, y in places)]
    screws += [moved(moved(screw(0.010, 0.0010), (x, p - 0.050, 0.0069)), yaw=a) for a in turns for x in (-0.60, -0.20, 0.20, 0.60)]
    sockets = [moved(turned([(0.024, 0.0040), (0.046, 0.0040), (0.046, 0.0070), (0.043, 0.0076), (0.027, 0.0076), (0.024, 0.0066)], 40), (x, y, 0)) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    holes = [cylinder(0.0245, 0.0003, (x, y, 0.0066), 24) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    return merged([Part(join(*plates), TREAD), Part(join(frame, *seat, *holes), RUBBER), *band, Part(join(*screws, *sockets), STEEL), Part(join(*strip, *marks), lit)])


PIN = 0.56  # where the pins of a press go into its platform, from the middle
CHROME, MACHINE = real("Metal012", "bfc3c6", rough=0.14), real("blue_metal_plate", "49514f", wide=1.3, lay="upright")


def press_model() -> Model:
    """What comes down on the platform, hanging above it: a thick plate with ribs, the head of the machine, its piston and the
    four rods that guide it. These are so long that they still go through the ceiling when it is down."""
    r, low, top, far = PLATFORM + 0.05, 2.40, 2.92, 5.60
    plate = turned([(0.0, low), (r - 0.014, low), (r, low + 0.014), (r, low + 0.076), (r - 0.010, low + 0.086), (0.0, low + 0.086)], 96)
    rim = turned([(r - 0.004, low + 0.016), (r + 0.0010, low + 0.016), (r + 0.0010, low + 0.074), (r - 0.004, low + 0.074)], 96)
    a = (np.arange(36)[:, None] + np.linspace(0, 0.5, 5)) * math.tau / 36
    edges = [np.stack([(r + 0.0018) * np.cos(a + turn), (r + 0.0018) * np.sin(a + turn), np.full(a.shape, z)], axis=2) for turn, z in ((0.0, low + 0.016), (0.060, low + 0.074))]
    j = np.concatenate([np.array([(k, k + 1, k + 6), (k, k + 6, k + 5)]) for k in range(4)])
    stripes = np.stack(edges, axis=1).reshape(-1, 3), (j + 10 * np.arange(36)[:, None, None]).reshape(-1, 3)
    head = turned([(0.0, low + 0.08), (0.62, low + 0.08), (0.62, low + 0.115), (0.560, low + 0.125), (0.560, top - 0.045), (0.600, top - 0.035), (0.600, top), (0.0, top)], 80)
    ribs = [moved(upright([(0.55, low + 0.08), (r - 0.035, low + 0.08), (r - 0.035, low + 0.105), (0.600, low + 0.36), (0.55, low + 0.36)], 0.007), yaw=t) for t in (np.arange(16) + 0.5) * math.tau / 16]
    corners = [(0.42 * math.cos(t), 0.42 * math.sin(t)) for t in (np.arange(4) + 0.5) * math.pi / 2]
    flanges = [moved(turned([(0.0, top), (wide, top), (wide, top + 0.022), (wide - 0.010, top + 0.028), (0.0, top + 0.028)], 40), (*at, 0)) for wide, at in [(0.21, (0.0, 0.0)), *((0.072, at) for at in corners)]]
    bolts = [put(nut(0.017, 0.014), (0.74 * r * math.cos(t), 0.74 * r * math.sin(t), low + 0.001), (0, 0, -1)) for t in np.arange(12) * math.tau / 12]
    bolts += [moved(nut(0.013, 0.012), (0.175 * math.cos(t), 0.175 * math.sin(t), top + 0.024)) for t in np.arange(10) * math.tau / 10]
    pin = turned([(0.0, low - 0.030), (0.012, low - 0.030), (0.0195, low - 0.018), (0.0195, low - 0.004), (0.040, low - 0.002), (0.040, low + 0.001), (0.0, low + 0.001)], 28)
    pins = [moved(pin, (x, y, 0)) for x in (PIN, -PIN) for y in (PIN, -PIN)]
    rods = [cylinder(wide, (far - top) / 2, (*at, (far + top) / 2), 40) for wide, at in [(0.115, (0.0, 0.0)), *((0.030, at) for at in corners)]]
    hoses = [pipe([(x, 0.30, top - 0.01), (x, 0.30, top + 0.10), (1.4 * x, 0.36, top + 0.30), (1.4 * x, 0.36, far)], 0.014, 0.08, 12) for x in (0.05, -0.05)]
    return [
        Part(plate, real("metal_plate_02", "5b5753", wide=1.7, rough=0.5)), Part(rim, HAZARD), Part(stripes, RUBBER), Part(join(head, *ribs), MACHINE),
        Part(join(*flanges, *bolts, *pins), STEEL), Part(join(*rods), CHROME), Part(join(*hoses), RUBBER),
    ]


def _press_hole() -> Model:
    """Where a press goes through a ceiling: a steel ring around a dark hole."""
    r = PLATFORM + 0.05
    ring_ = turned([(r + 0.012, 2.600), (r + 0.012, 2.578), (r + 0.110, 2.584), (r + 0.110, 2.600)], 96)
    bolts = [put(nut(0.012, 0.009), ((r + 0.062) * math.cos(t), (r + 0.062) * math.sin(t), 2.582), (0, 0, -1)) for t in np.arange(16) * math.tau / 16]
    return [Part(join(ring_, *bolts), STEEL), Part(cylinder(r + 0.013, 0.001, (0, 0, 2.5985), 64), ABYSS)]


def post_model(cap: Paint) -> tuple[Model, Model, list[Box]]:
    """A post for a button, seen from the floor below it with its screen along x: the post, the
    button's cap (seen from the top of the cap) and what of the post is solid."""
    high = 0.78 - 0.026 - BUTTON_DEEP - 0.002  # leaves room below the cap
    box = high - 0.135  # above this it is the yellow box of the button
    body = [rounded_block((0.075, 0.075, box / 2), 0.009, (0, 0, box / 2)), rounded_block((0.13, 0.13, 0.008), 0.010, (0, 0, 0.008))]
    body += [block((0.0014, 0.060, 0.19), (0.0762, 0, 0.27)), *(moved(upright([(0.074, 0.015), (0.118, 0.015), (0.074, 0.074)], 0.003), yaw=a) for a in np.arange(4) * math.pi / 2)]
    head = [rounded_block((0.085, 0.085, 0.066), 0.010, (0, 0, high - 0.066)), rounded_block((0.082, 0.082, 0.002), 0.010, (0, 0, box + 0.001))]
    steel = [cylinder(0.0050, 0.020, (0.0785, 0.0615, z), 14) for z in (0.13, 0.41)]  # hinges
    steel += [put(turned([(0.0, 0.0), (0.011, 0.0), (0.011, 0.003), (0.008, 0.005), (0.0, 0.005)], 24), (0.0776, -0.044, 0.27), (1, 0, 0))]
    steel += [moved(nut(0.010, 0.008), (x, y, 0.016)) for x in (0.108, -0.108) for y in (0.108, -0.108)]
    steel += [moved(screw(0.0055, 0.0022), (x, y, high - 0.0004)) for x in (0.070, -0.070) for y in (0.070, -0.070)]
    steel += [ring(BUTTON_RADIUS + 0.010, 0.006, (0, 0, high + 0.001), 48, 12)]
    slots = [block((0.0004, 0.034, 0.0022), (0.0776, 0, 0.385 + 0.011 * k)) for k in range(6)] + [block((0.0004, 0.0010, 0.004), (0.0826, -0.044, 0.27))]
    steel += [cylinder(0.0045, box / 2, (-0.0790, 0.03, box / 2), 14), *(block((0.0060, 0.0075, 0.005), (-0.0780, 0.03, z)) for z in (0.12, 0.34, 0.56))]  # the pipe for its wires, on its back
    bezel = [block((0.003, 0.060, 0.040), (0.0800, 0, 0.545))]
    lines = [block((0.0002, w / 2, 0.0022), (0.0836, 0.042 - w / 2, 0.565 - 0.011 * k)) for k, w in enumerate((0.055, 0.078, 0.040, 0.066))]
    sign = [moved(prism([(-0.022 * k, -0.013 * k), (0.022 * k, -0.013 * k), (0.0, 0.025 * k)], 0.0, 0.0004 + 0.0003 * i), (0.0774, 0.0, 0.200), 0, math.pi / 2, math.pi / 2) for i, k in enumerate((1.0, 0.80))]
    flash = moved(prism([(-0.001, 0.011), (0.004, 0.011), (0.001, 0.003), (0.005, 0.003), (-0.003, -0.008), (-0.001, 0.0005), (-0.005, 0.0005)], 0.0, 0.0010), (0.0774, 0.0, 0.200), 0, math.pi / 2, math.pi / 2)
    post = [
        Part(join(*body), MACHINE), Part(join(*head, sign[1]), real("used_metal_yellow", wide=0.9)), Part(join(*steel), STEEL), Part(join(*bezel, *slots, sign[0], flash), RUBBER),
        Part(cylinder(BUTTON_RADIUS + 0.008, 0.001, (0, 0, high + 0.001), 40), BLACK),
        Part(block((0.0004, 0.052, 0.032), (0.0831, 0, 0.545)), paint("10201f", rough=0.08, glow=0.35)), Part(join(*lines), paint("a9e6d4", rough=0.3, glow=0.9)),
    ]
    r = BUTTON_RADIUS
    mushroom = turned([(0.0, -0.032), (0.012, -0.032), (0.012, -0.026), (r - 0.004, -0.026), (r, -0.021), (r, -0.010), (r - 0.003, -0.004), (r - 0.010, -0.0006), (0.0, 0.0)], 48)
    return post, [Part(mushroom, decor.darker(cap, 0.42)._replace(glow=0.16 * cap.glow, rough=0.28, coat=0.7))], [Box((0.09, 0.09, high / 2), (0, 0, high / 2))]


BUTTON_SOLID = cylinder(BUTTON_RADIUS, 0.013, (0, 0, -0.013), 20)


def lamps(house: House) -> list[tuple[Cell, Glow]]:
    """The light of every room, and of the furniture that shines."""
    found = []
    for cell, room in house.rooms.items():
        x, y = room.middle
        if room.kind != "truck":
            power, places = LAMP * 0.16**2 * room.style.strength, _lamp_places(house, cell)
            for (dx, dy), ((ax, ay, z), radius, share) in product(places, decor.shines(room.style.over)):
                if power:
                    found.append((cell, Glow((x + dx + ax, y + dy + ay, z), radius, room.style.lamp, share * power / len(places) / radius**2)))
        else:
            tx, ty = house.truck
            found.append((cell, Glow((tx, ty, 2.2), 0.14, room.style.lamp, 0.55 * LAMP)))
            if room.look is None:  # the one above the way into the house, and two weak ones beside the truck
                found.append((cell, Glow((x, y + INSIDE - 0.17, decor.GATE_LAMP + 0.10), 0.05, WARM, 2.0 * LAMP)))
                found += [(cell, Glow((x + ax, y + ay, z), radius, COOL, 0.30 * share * LAMP * 0.16**2 / radius**2)) for (ax, ay, z), radius, share in decor.shines("tubes")]
        for placed in room.pieces:
            for glow in placed.piece.glows:
                at = tuple(placed.out(glow.at))
                found.append((cell, glow._replace(at=at, strength=2.5 * glow.strength)))
    return found


def solids(house: House) -> list[Box]:
    """Everything that stands still and that things and the robot can run into, but the floor."""
    boxes = walls(house)
    for room in house.rooms.values():
        for placed in room.pieces:
            boxes += placed.boxes()
    for box in truck_parts()[2]:
        boxes.append(Box(box.half, tuple(np.asarray(box.center) + (*house.truck, 0)), box.yaw))
    for button in [*house.buttons, *house.switches]:
        for box in post_model(BLACK)[2]:
            boxes.append(Box(box.half, (button.at[0], button.at[1], box.center[2]), button.yaw))
    return boxes
