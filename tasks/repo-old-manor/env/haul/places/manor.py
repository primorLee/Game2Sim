"""An old manor. It is made after the manors of the original, with their small dark rooms, their narrow
ways, and their pieces that are too big for them. Here nobody can lift these. They stand on wheels
and have to be pushed, and turned, through doors that are hardly wider than they are.

      crypt ------ portraits ---- conservatory ---- yard dock
        |              |               |
      zigzag        library          bend ---- music room       zigzag, bend: passages, the short and
        |              |                            |                         tight ways
      dining ------- hall ------- parlour ------ bedroom
     /                 |
cellar dock          truck

The big pieces and what they are worth are those of the original. All else is our own. A seed lets the
small things change places and shifts the big ones a little. Seed 0 is the house as it was drawn.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from functools import cache
from typing import NamedTuple

import numpy as np
from scipy.ndimage import label
from scipy.spatial import ConvexHull

from haul.cart import BEHIND
from haul.furniture import Piece
from haul.house import PLATFORM, ROOM, SIDES, House, Placed, Room, Style, Valuable, against, complete, connect, solids
from haul.paint import Paint
from haul.perils import LightsOut, Peril, Sign
from haul.places import Moment
from haul.places import manor_rooms as r
from haul.places.manor_goods import KINDS
from haul.places.manor_rooms import Paper
from haul.robot import CLOSEST
from haul.rules import QUOTA_CURVE
from haul.shapes import Box, gaps, outline
from haul.stuff import real
from haul.turns import turn_z

LEVEL = 6  # of the original: what share of the goods in the house its docks want
SHIFT, TURN = 0.10, 10.0  # metres and degrees at most by which a seed moves a big thing
ASKEW = 20.0  # degrees at most by which it turns a small one
CLEAR = 0.05  # metres that stay free around a big thing
SPARE = 0.03  # metres that the robot has left at least on its way from a door to the bar of a big thing

TITLE = "The Old Manor"
DOCKS = "Cellar dock", "Yard dock"
INTRO = (
    "The best pieces are too heavy to lift. They stand on castors, and the robot pushes each by a bar.",
    "The press crushes what lies across the edge of a platform, even if the dock has counted it.",
)
PLAYERS = {
    "all_the_way_in": "The robot is driven by a script that knows where everything is. It pushes each big thing until all of it is inside the edge.",
    "stop_at_the_count": "The robot is driven by the script that wins, but it stops pushing as soon as the dock counts the thing.",
    "small_things_only": "The robot is driven by a script that carries only what one hand can carry. The big things stay where they are.",
}
CAN_BE_OFF = {"edge_is_crushed": "the press takes what lies across the edge of a platform, if its middle is inside"}
TELLS = [
    "Five things here are too big and too heavy to lift: a piano, a grandfather clock, a concert harp, a golden angel and a standing coffin. Each stands on a mover's frame with castors, which has a bar at one end, like that of the cart.",
    "With the hand on that bar the robot drives the thing about: ahead, back, sideways, and around. Robot and thing are then one stiff body, which turns around the middle of the thing. The robot goes around it at a distance of 1 to 1.2 m, and it needs room for that.",
    "They are tall, or fragile, or both. What bumps into a wall, a doorway or a piece of furniture loses value like everything else.",
    "A dock counts a thing as soon as its middle is over the platform. But all of a big thing, its frame and its bar included, has to be inside when the press comes. What lies across the edge is crushed.",
    "The small things in the house are not worth enough for even one of the two platforms.",
]
KEY = (("big goods", "box", (250, 190, 60)),)
NARROW = {(-1, 1)}  # two walls stand in the way there
DOORWAY = 1.02  # metres between the door cases
MOMENTS = {
    "by the bar": Moment("Too heavy to lift, so it is pushed by a bar", 0.5, 3.5, 2.0, 1),
    "doorway": Moment(f"The piano is 60 cm wide, the doorway {100 * DOORWAY:.0f} cm", 2.0, 2.5, 2.0, 1),
    "bend": Moment("A narrow corner: it has to be turned on the way", 0.5, 4.0, 2.0, 1),
    "zigzag": Moment("Two walls stand in the way here", 0.5, 5.0, 2.0, 1),
    "aboard": Moment("What lies across the platform's edge is crushed", 0.5, 4.0, 2.0, 1),
    "spared": Moment("In this game the press takes what lies across the edge", 0.5, 4.0, 2.0, 1),
    "fallen over": Moment("It has fallen over. Nobody can set it up again", 0.8, 3.0, 1.0, 2),
}


def _paper(code: str) -> Paint:
    """Wallpaper whose pattern is pressed into it."""
    return real("Wallpaper001A", code, rough=0.78, lay="upright")


def _silk(code: str) -> Paint:
    """Woven, with a pattern that shines more than what it lies on."""
    return real("floral_jacquard", code, wide=0.62, rough=0.6)


def _painted(code: str) -> Paint:
    """Wood under old paint."""
    return real("white_maple_veneer", code, rough=0.5, coat=0.15)


def _plaster(code: str) -> Paint:
    return real("plastered_wall", code, rough=0.95, wide=2.4)


GROUND = {"planks": ("wood_table_worn", "oak_veneer_01", {"wide": 0.9, "coat": 0.2}), "tiles": ("Marble020", "Marble016", {"wide": 1.1, "lay": "grain"}), "concrete": ("sandstone_cracks", "sandstone_cracks", {"wide": 1.7})}


def _look(floor, a, b, panel, wall, ceiling="a3967f", rough=0.4) -> Style:
    """Rooms without the usual lamp: what hangs and stands in them gives the light."""
    one, other, more = GROUND[floor]
    ground = real(one, a, rough=rough, **more), real(other, b, rough=rough, **more)
    return Style(floor, ground, panel, wall, (1.0, 0.8, 0.6), (), strength=0.0, ceiling=_plaster(ceiling) if ceiling else None, plain=True)


# Kind, look, what covers the walls, and corners with cobwebs.
ROOMS: dict[tuple[int, int], tuple[str, Style, Paper, str]] = {
    (0, 0): ("entrance hall", _look("tiles", "b9ae98", "2f3a35", r.PANEL, _paper("2f443a"), rough=0.16), Paper("stripes", _paper("3b5245"), torn=1), "sw ne"),
    (1, 0): ("parlour", _look("planks", "5a3f2c", "4e3525", _painted("6f6168"), _paper("63535d")), Paper("sprigs", _paper("7f6d78"), r.OAK_BLACK, torn=2, ground=_paper("63535d")), "sw nw se"),
    (2, 0): ("bedroom", _look("planks", "4f3427", "5a3c2d", _painted("5a4756"), _paper("4a3350")), Paper("damask", _silk("573f5c"), r.OAK_BLACK, torn=1), "nw se"),
    (2, 1): ("music room", _look("planks", "6d4728", "61401f", r.PANEL, _paper("46534b")), Paper("damask", _silk("49574e"), torn=0, floor=real("herringbone_parquet", "6b4a2d", rough=0.24, lay="upright")), "sw"),
    (1, 1): ("passage", _look("planks", "5e422d", "694a32", r.PANEL, _paper("6a5a3e")), Paper("trellis", _paper("7c6b4b"), torn=0, ground=_paper("6a5a3e")), ""),
    (1, 2): ("conservatory", _look("tiles", "87907c", "566157", _painted("4c5d50"), _painted("71826d"), None, 0.45), Paper("boards", _painted("5d6d5a"), _painted("41514a"), torn=0), ""),
    (0, 2): ("portrait gallery", _look("planks", "5f3f27", "6b482c", r.PANEL, _paper("24404a"), rough=0.32), Paper("damask", _silk("2a4a55"), r.GILT, torn=0), "nw"),
    (0, 1): ("library", _look("planks", "5c3b23", "513320", r.PANEL, _paper("38432f")), Paper("plain", _paper("38432f"), wood=r.OAK, torn=0), "ne"),
    (-1, 2): ("crypt", _look("concrete", "56534d", "4b4943", r.STONE_DARK, r.STONE_DARK, "3a3833", 0.9), Paper("stones", r.STONE), "se nw"),
    (-1, 1): ("servants' passage", _look("planks", "544231", "4a392a", _painted("65513b"), _plaster("8c7f64")), Paper("plain", _plaster("8c7f64"), r.OAK_BLACK, under=_plaster("6b604b"), torn=2), ""),
    (-1, 0): ("dining room", _look("planks", "5a3823", "4d2f1d", r.MAHOGANY, _paper("5c2029")), Paper("damask", _silk("6a2530"), torn=1), "sw ne"),
    (-2, 0): ("extraction", _look("concrete", "5d5a53", "54514b", r.STONE_DARK, r.STONE_DARK, "3a3833", 0.9), Paper("stones", r.STONE), "nw"),
    (2, 2): ("extraction", _look("concrete", "6a6050", "5f5647", r.OAK_BLACK, _plaster("6d5a42"), "6d6250", 0.9), Paper("boards", r.OAK_BLACK, r.OAK_BLACK, torn=0), "ne"),
}
DOORS = [((0, 0), "e"), ((0, 0), "w"), ((0, 0), "n"), ((1, 0), "e"), ((2, 0), "n"), ((2, 1), "w"), ((1, 1), "n"), ((1, 2), "e"), ((0, 1), "n"), ((0, 2), "e"), ((0, 2), "w"), ((-1, 2), "s"), ((-1, 1), "s"), ((-1, 0), "w")]
EXITS = [(-2, 0), (2, 2)]
SHUT = 1, 1  # the bend: what stands in its corners is behind inner walls


def _plan() -> dict:
    """The rooms with their doorways, still empty."""
    rooms = {(0, -1): Room((0, -1), "truck")}
    for cell, (kind, look, _, _) in ROOMS.items():
        rooms[cell] = Room(cell, kind, look=look)
    connect(rooms, (0, -1), "n")
    for cell, side in DOORS:
        connect(rooms, cell, side)
    return rooms


# ---------------------------------------------------------------- what stands where


class Place(NamedTuple):
    """Where something small may stand on a piece of furniture."""

    size: str  # of what may stand there
    at: tuple[float, float, float]
    yaw: float  # of something that looks to where the furniture does
    cell: tuple[int, int]


class _Builder:
    """Collects furniture and goods. Places are metres from the middle of a room, turns are degrees: at 0
    a piece looks north, at 90 west, at 180 south, at -90 east. A thing on wheels goes where it looks."""

    def __init__(self):
        self.pieces, self.goods = [], []
        self.places: list[Place] = []  # for small things, free or not

    def _add(self, cell, placed: Placed, goods) -> Placed:
        self.pieces.append((cell, placed))
        if cell != SHUT:  # a round table has no front: what is on it looks to the middle of the room
            x, y = np.subtract(placed.at, ROOM * np.array(cell))
            looks = placed.yaw if placed.piece.depth else math.atan2(-y, -x) - math.pi / 2
            self.places += [Place(spot.size, tuple(map(float, placed.out(spot.at))), looks, cell) for spot in placed.piece.spots]
        for spot, (name, worth, turn) in goods.items():
            self.goods.append(Valuable(KINDS[name], worth, tuple(map(float, placed.out(placed.piece.spots[spot].at))), placed.yaw + math.radians(turn), cell))
        return placed

    def put(self, cell, piece: Piece, x: float, y: float, turn: float = 0.0, goods={}) -> Placed:
        """By its origin, which is the middle of what stands freely, and else the middle of its back."""
        return self._add(cell, Placed(piece, (ROOM * cell[0] + x, ROOM * cell[1] + y), math.radians(turn)), goods)

    def wall(self, cell, piece: Piece, side: str, along: float = 0.0, goods={}) -> Placed:
        room = Room(cell, "")
        against(room, piece, side, along)
        return self._add(cell, room.pieces[0], goods)

    def floor(self, cell, name: str, worth: int, x: float, y: float, turn: float = 0.0) -> None:
        self.goods.append(Valuable(KINDS[name], worth, (ROOM * cell[0] + x, ROOM * cell[1] + y, 0.0), math.radians(turn), cell))


@cache
def _furnished() -> _Builder:
    rooms, b = _plan(), _Builder()
    for i, (cell, (_, look, paper, webs)) in enumerate(ROOMS.items()):
        b.put(cell, r.lining(frozenset(rooms[cell].doors), paper, i, webs, look.panel), 0, 0)

    stone = r.STONE_DARK, r.STONE, r.STONE_LIT
    for cell, side in DOORS:
        (x, y), looks = SIDES[side], () if (-1, 2) not in (cell, rooms[cell].doors[side]) else stone
        b.put(cell, r.doorcase(*looks, free=DOORWAY), x * ROOM / 2, y * ROOM / 2, 90 * abs(x))

    hall = 0, 0
    b.wall(hall, r.staircase(), "n", -1.86)
    for x in (-1.28, 1.28):
        for y in (-1.28, 1.28):
            b.put(hall, r.column(), x, y)
    b.put(hall, r.runner(5.60, 1.10), 0, 0)
    b.put(hall, r.chandelier(8, 1280, 0.42), 0, 0)
    b.wall(hall, r.moose_head(1.90), "n", 1.90)
    b.wall(hall, r.hall_table(), "n", 1.90, {0: ("stuffed raven", 1700, 25)})
    b.wall(hall, r.hall_stand(), "w", -1.38)
    b.put(hall, r.bear_butler(), -2.55, -2.55, -45, {0: ("table bell", 550, 0)})
    b.put(hall, r.umbrella_stand(), -0.98, -2.70)
    b.put(hall, r.wing_chair(r.WINE), 2.50, -2.50, 45)
    b.wall(hall, r.arms_of_the_house(), "e", 1.85)
    b.wall(hall, r.portrait(0, 0.62, 0.84, 1.74), "e", -1.65)
    b.wall(hall, r.portrait(1, 0.46, 0.62, 1.72), "s", 1.75)
    b.wall(hall, r.portrait(6, 0.36, 0.48, 1.62, True), "n", -1.02)
    b.wall(hall, r.portrait(4, 0.40, 0.54, 1.86), "n", -1.68)
    b.wall(hall, r.portrait(2, 0.40, 0.54, 2.04), "n", -2.34)
    for side, along in (("n", 0.96), ("s", 1.02), ("s", -1.45), ("e", 0.98), ("w", 1.02)):
        b.wall(hall, r.sconce(120), side, along)

    dining = -1, 0
    b.put(dining, r.rug(4.40, 2.05, r.WINE, r.FOREST), 0, -1.88)
    b.put(dining, r.long_table(), 0, -1.95, 0, {0: ("candelabrum", 2300, 0), 1: ("decanter", 1900, 0)})
    b.wall(dining, r.great_fireplace(), "n", -1.86)
    b.wall(dining, r.china_cabinet(), "w", 1.50)
    b.wall(dining, r.carved_sideboard(), "n", 1.86, {1: ("chocolate pot", 1600, 200)})
    b.put(dining, r.wheel_lamp(1120), 0, 0)
    b.wall(dining, r.view_of_the_house(), "s", 0.0)
    b.wall(dining, r.antlers(), "s", -1.95)
    b.wall(dining, r.antlers(), "s", 1.95)
    b.wall(dining, r.portrait(2, 0.60, 0.80, 1.72), "n", 1.86)
    b.wall(dining, r.portrait(1, 0.50, 0.66, 1.70), "e", 1.80)
    b.wall(dining, r.portrait(6, 0.50, 0.66, 1.70), "e", -1.95)
    for side, along in (("e", 1.10), ("e", -1.15), ("w", -1.15)):
        b.wall(dining, r.sconce(120), side, along)

    parlour = 1, 0
    b.put(parlour, r.rug(3.40, 2.50, r.PLUM, r.WINE), 0, 0)
    b.wall(parlour, r.marble_mantel(), "n", -1.45)
    b.wall(parlour, r.covered_sofa(1), "s", -0.88)
    b.put(parlour, r.covered_figure(2), -2.50, -2.50, -45)
    b.wall(parlour, r.covered_table(3), "w", 1.50, {0: ("mantel clock", 2800, 0)})
    b.put(parlour, r.covered_chair(4), -0.22, 1.72, 75)
    table = 1.72, -2.16
    b.put(parlour, r.chess_table(), *table, 0, {0: ("chess queen", 900, 0)})
    b.put(parlour, r.chair(r.MAHOGANY, r.PLUM, 1.06), table[0] + 0.66, table[1] + 0.28, 95)
    b.put(parlour, r.chair(r.MAHOGANY, r.PLUM, 1.06), table[0] - 0.68, table[1] + 0.34, -66)
    b.wall(parlour, r.tall_window(r.PLUM, 1.10, 390, 1), "s", 1.72)
    b.put(parlour, r.chandelier(5, 860, 0.32, r.PEWTER), 0, 0)
    b.wall(parlour, r.portrait(4, 0.52, 0.70, 1.70), "w", -1.55)
    b.wall(parlour, r.portrait(3, 0.40, 0.54, 1.68, True), "e", -1.40)
    b.wall(parlour, r.portrait(5, 0.62, 0.50, 1.72), "e", 1.70)
    b.wall(parlour, r.sconce(110), "e", 1.02)
    b.wall(parlour, r.sconce(110, lit=False), "w", -0.95)

    bedroom = 2, 0
    b.put(bedroom, r.rug(2.60, 2.60, r.WINE, r.PLUM, round_=True), 0, 0)
    b.wall(bedroom, r.four_poster(), "s", 1.90)
    b.wall(bedroom, r.dressing_table(), "e", 1.80, {0: ("perfume bottle", 1300, 0), 1: ("hand mirror", 850, 60)})
    b.wall(bedroom, r.wardrobe(), "n", -1.72)
    b.wall(bedroom, r.trunk(), "w", 1.50, {0: ("jewellery casket", 2900, 0)})
    b.wall(bedroom, r.tall_window(r.FOREST, 1.10, 420, 2), "s", -1.42)
    b.put(bedroom, r.rocking_chair(), -1.28, -1.86, -28)
    b.put(bedroom, r.folding_screen(), -2.52, -1.58, 90)
    b.put(bedroom, r.chandelier(4, 760, 0.27, r.BRASS, (1.0, 0.70, 0.52)), 0, 0)
    b.wall(bedroom, r.portrait(1, 0.44, 0.60, 1.72, True), "e", -1.65)
    b.wall(bedroom, r.portrait(3, 0.36, 0.46, 1.66, True), "n", 1.30)
    b.wall(bedroom, r.sconce(100), "n", 2.10)

    music = 2, 1
    b.put(music, r.rug(3.20, 3.20, r.WINE, r.INDIGO, round_=True), 0, 0)
    b.wall(music, r.pipe_organ(), "n", -1.42)
    b.wall(music, r.tall_window(r.WINE, 1.20, 450, 3), "e", 0.0)
    b.wall(music, r.stool(r.WINE, 0.46, 0.80), "s", -1.78, {0: ("violin", 3400, 0)})
    b.put(music, r.round_table(r.FOREST), -2.44, -1.22, 0, {0: ("metronome", 850, -60)})
    b.put(music, r.chair(r.GILT, r.WINE, 1.00, True), -1.02, -2.46, 28)
    b.put(music, r.music_stand(), -1.06, -1.72, 20)
    b.wall(music, r.bust(1), "w", 1.40)
    b.put(music, r.chandelier(8, 1000, 0.42), 0, 0)
    b.wall(music, r.portrait(0, 0.44, 0.60, 1.74, True), "w", -1.22)
    b.wall(music, r.portrait(2, 0.44, 0.60, 1.74, True), "w", -2.10)
    b.wall(music, r.portrait(6, 0.70, 0.92, 1.72), "s", 1.80)
    b.wall(music, r.portrait(1, 0.70, 0.92, 1.72), "n", 1.80)
    for side, along in (("s", 1.05), ("n", 1.02), ("s", 2.55), ("e", 2.30)):
        b.wall(music, r.sconce(85), side, along)

    bend = 1, 1
    _, look, paper, _ = ROOMS[bend]
    b.put(bend, r.corner_passage(paper, look.panel, look.wall), 0, 0)
    b.put(bend, r.runner(3.44, 0.92, r.FOREST), 0, 1.18)
    b.put(bend, r.runner(2.42, 0.92, r.FOREST), 1.70, 0, 90)
    b.put(bend, r.lantern(600), 0, 0)
    b.put(bend, r.portrait(4, 0.62, 0.84, 1.66), 0, -0.80, 0)
    b.put(bend, r.portrait(0, 0.62, 0.84, 1.66), -0.80, 0, -90)
    b.put(bend, r.sham_door(), 1.95, -0.80, 0)
    b.put(bend, r.sham_door(), -0.80, 1.72, -90)
    b.put(bend, r.sconce(120), 1.06, -0.80, 0)
    b.put(bend, r.sconce(120), -0.80, 2.55, -90)
    b.put(bend, r.portrait(3, 0.34, 0.46, 1.62, True), 0.80, 1.70, 90)
    b.put(bend, r.portrait(5, 0.46, 0.38, 1.66), 1.80, 0.80, 180)
    b.wall(bend, r.skeleton(), "n", 1.55)
    b.put(bend, r.book_pile(4), 2.35, 2.20)
    b.wall(bend, r.trunk(), "e", 1.45)
    b.put(bend, r.covered_chair(9), -2.70, -1.20, -70)
    b.wall(bend, r.covered_table(8), "s", 1.40)

    tight = -1, 1
    _, look, paper, _ = ROOMS[tight]
    b.put(tight, r.zigzag_passage(paper, look.panel, look.wall), 0, 0)
    b.put(tight, r.lantern(560), 0, 0)
    for x, y in ((1.10, 1.90), (-1.10, -1.90)):
        b.put(tight, r.lantern(460), x, y)
    b.put(tight, r.bell_board(), 0.95, 0.81, 0)
    b.put(tight, r.portrait(2, 0.40, 0.54, 1.62), 0.98, 0.69, 180)
    b.put(tight, r.portrait(4, 0.40, 0.54, 1.62), -0.98, -0.69, 0)
    b.put(tight, r.sham_door(), 1.90, 1.88, 90)
    b.put(tight, r.sham_door(), -1.90, -1.88, -90)
    b.put(tight, r.sconce(140), -1.90, 1.75, -90)
    b.put(tight, r.sconce(140), 1.90, -1.75, 90)
    b.put(tight, r.sconce(100), -1.90, 0.10, -90)
    b.put(tight, r.sconce(100), 1.90, -0.10, 90)
    b.put(tight, r.pipes([(-1.92, 2.28), (1.92, 2.28)], False), 0, -0.81, 180)
    b.wall(tight, r.pipes([(-1.05, 2.33), (-0.10, 2.33), (-0.10, 1.10)]), "n", -0.98)

    garden = 1, 2
    b.wall(garden, r.glass_wall(), "n", 0.0)
    b.put(garden, r.glass_roof(), 0, 0)
    b.put(garden, r.fountain(), 0.0, 1.98)
    b.put(garden, r.wire_table(), -1.78, 1.62, 0, {0: ("rose dome", 2300, 0)})
    b.put(garden, r.wire_chair(), -2.38, 1.50, -80)
    b.put(garden, r.wire_chair(), -1.52, 2.32, 162)
    b.put(garden, r.palm(1.85, 1), 2.40, 2.36)
    b.wall(garden, r.plant_steps(1), "e", 1.35)
    b.wall(garden, r.plant_bed(1.95, 0.60, 1), "s", 1.86)
    b.put(garden, r.palm(1.70, 2), -2.42, -2.42)
    b.wall(garden, r.plant_bed(1.00, 0.50, 3, 0.65), "w", -1.42)
    b.wall(garden, r.vines(1.9, 1), "e", -1.80)
    b.wall(garden, r.vines(1.6, 2), "s", -1.70)
    b.wall(garden, r.vines(1.7, 3), "w", 1.80)
    b.put(garden, r.hanging_basket(1), -1.10, -1.05)
    b.put(garden, r.hanging_basket(2), 1.30, 0.95)
    b.put(garden, r.lantern(720, metal=r.GREEN_IRON), 1.10, -1.05)
    b.put(garden, r.lantern(720, metal=r.GREEN_IRON), -1.15, 0.95)

    gallery = 0, 2
    b.put(gallery, r.runner(5.60, 1.10), 0, 0, 90)
    b.put(gallery, r.runner(2.34, 1.10), 0, -1.73)
    b.wall(gallery, r.portrait(0, 1.30, 1.36, 1.68), "n", 0.0)
    b.put(gallery, r.ropes(2.00), 0, 2.32)
    b.put(gallery, r.round_settee(), -2.05, -2.05)
    b.wall(gallery, r.show_case(), "s", 1.86, {0: ("porcelain cat", 1250, 10)})
    b.put(gallery, r.bust(2), -2.64, 2.64, -135)
    b.put(gallery, r.chandelier(6, 1200, 0.38), 0, 0)
    hung = [
        ("n", -1.30, 1, 0.60, 0.80, 1.72, False), ("n", -2.10, 3, 0.36, 0.48, 1.70, True), ("n", 1.32, 4, 0.60, 0.80, 1.72, False), ("n", 2.18, 6, 0.44, 0.60, 1.72, True),
        ("e", 1.14, 5, 0.46, 0.40, 1.94, False), ("e", 1.14, 3, 0.40, 0.44, 1.40, False), ("e", 2.00, 2, 0.70, 0.94, 1.68, False),
        ("e", -1.42, 6, 0.62, 0.84, 1.70, False), ("e", -2.24, 1, 0.42, 0.58, 1.70, True),
        ("w", 1.25, 2, 0.60, 0.80, 1.72, False), ("w", 2.10, 0, 0.40, 0.54, 1.72, True),
        ("w", -1.30, 3, 0.42, 0.56, 1.88, False), ("w", -1.88, 1, 0.42, 0.56, 1.88, False), ("w", -2.46, 6, 0.42, 0.56, 1.88, False),
        ("s", -1.25, 4, 0.46, 0.62, 1.84, True), ("s", -2.10, 0, 0.60, 0.70, 1.86, False), ("s", 1.30, 5, 0.52, 0.44, 1.76, False), ("s", 2.20, 2, 0.50, 0.66, 1.72, False),
    ]
    for side, along, who, w, h, z, oval in hung:
        b.wall(gallery, r.portrait(who, w, h, z, oval), side, along)
    for side, along in (("n", -0.88), ("n", 0.88), ("e", -0.93), ("w", -0.92)):
        b.wall(gallery, r.sconce(100, 1.66), side, along)

    library = 0, 1
    b.put(library, r.runner(5.60, 1.10, r.FOREST), 0, 0)
    b.put(library, r.book_island(2.20, 1), -1.16, 1.81, 90)
    b.put(library, r.book_island(2.00, 2), -1.16, -1.91, 90)
    b.wall(library, r.shelves(1.90, seed=3), "w", 1.94)
    b.wall(library, r.shelves(1.90, seed=4), "w", -1.94)
    b.wall(library, r.reading_desk(), "w", 0.0)
    for i, along in enumerate((-1.93, 0.0, 1.93)):
        b.wall(library, r.shelves(1.88, seed=5 + i), "e", along)
    b.put(library, r.library_ladder(), 2.92 - 0.37, 0.35, 90)
    b.put(library, r.round_table(r.WINE), 1.55, 1.85, 0, {0: ("crystal ball", 2200, 0)})
    b.put(library, r.wing_chair(r.FOREST), 2.12, -2.42, 40)
    b.put(library, r.book_pile(1), 1.18, -2.52)
    b.put(library, r.globe(), 1.42, -1.08)
    b.put(library, r.chandelier(6, 1040, 0.36), 0, 0)
    b.wall(library, r.portrait(0, 0.50, 0.66, 2.12), "w", 0.0)
    b.wall(library, r.sconce(110), "n", 1.02)
    b.wall(library, r.sconce(110), "s", 1.02)

    crypt = -1, 2
    b.put(crypt, r.vault(), 0, 0)
    b.wall(crypt, r.sarcophagus(), "w", -1.74)
    b.wall(crypt, r.burial_wall(2.50), "n", 1.50)
    b.wall(crypt, r.altar(), "e", 1.62, {0: ("burial urn", 1900, 0), 1: ("skull candle", 1100, 0)})
    b.wall(crypt, r.gravestones(), "s", 1.80)
    b.wall(crypt, r.skeleton(), "s", -1.32)
    b.put(crypt, r.grave_candles(7, 200, 1), -2.52, -0.28)
    b.put(crypt, r.grave_candles(6, 180, 2, 0.22), 2.56, -1.10)
    b.put(crypt, r.lantern(660, colour=(1.0, 0.74, 0.46)), 0, 0)

    cellar, yard = EXITS
    for i, x in enumerate((-1.45, -0.25, 0.95)):
        b.wall(cellar, r.big_cask(i), "n", x)
    b.wall(cellar, r.bottle_rack(2.20), "w", 0.40)
    b.wall(cellar, r.small_barrels(0), "s", -2.10)
    b.wall(cellar, r.small_barrels(1), "s", 2.00)
    b.put(cellar, r.lantern(720), 1.35, -1.25)
    b.put(cellar, r.lantern(720), -1.45, 1.30)
    b.wall(yard, r.coach(), "e", 0.10)
    b.wall(yard, r.workbench(), "n", -1.55)
    b.wall(yard, r.hay(), "s", 1.40)
    b.wall(yard, r.leaning_wheel(), "s", -1.45)
    b.put(yard, r.lantern(720), -1.40, 1.25)
    b.put(yard, r.lantern(720), -1.30, -1.40)

    # With their bars to a corner, and just so far from it that the robot gets behind them.
    b.floor(music, "piano", 38000, 1.60, 1.60, 225)
    b.floor(music, "concert harp", 20500, 1.62, -1.62, 135)
    b.floor(parlour, "grandfather clock", 21500, 1.72, 1.72, 225)
    b.floor(gallery, "golden angel", 23000, 1.72, 1.72, 225)
    b.floor(crypt, "standing coffin", 22000, -1.68, 1.68, 315)
    return b


def house(seed: int = 0) -> House:
    rooms, b = _plan(), _furnished()
    for cell, placed in b.pieces:
        rooms[cell].pieces.append(placed)
    goal = int(0.7 * QUOTA_CURVE[LEVEL - 1] * sum(v.worth for v in b.goods) / len(EXITS))
    made = complete(LEVEL, seed, rooms, list(b.goods), list(EXITS), goal=goal, night=80.0, sky="moonless_golf")
    if seed:
        rng = np.random.default_rng([LEVEL, seed])
        _change_places(made.valuables, b.places, rng)
        _shift(made.valuables, made.rooms, outline([box for box in solids(made) if box.center[2] - box.half[2] < 2.0]), rng)
    return made


def _change_places(goods: list[Valuable], places: Sequence[Place], rng) -> None:
    """Every small thing goes where something of its size may stand. What is small also goes where there would be
    room for more."""
    free = list(places)
    for size, suits in (("medium", ("medium",)), ("small", ("small", "medium")), ("tiny", ("tiny",))):
        for row, thing in enumerate(goods):
            if thing.kind.size == size:
                choices = [place for place in free if place.size in suits]
                place = choices[rng.integers(len(choices))]
                free.remove(place)
                goods[row] = thing._replace(at=place.at, yaw=place.yaw + math.radians(rng.uniform(-ASKEW, ASKEW)), room=place.cell)


def _shift(goods: list[Valuable], rooms: dict, still: Sequence[Box], rng) -> None:
    """Every big thing stands a little beside its place and looks a little to the side, but not so much that the
    robot does not get to its bar any more."""
    for row, thing in enumerate(goods):
        if thing.kind.bar is None:
            continue
        rim = _rim(thing.kind)
        for _ in range(500):
            far, way = SHIFT * math.sqrt(rng.random()), rng.uniform(-math.pi, math.pi)
            at, yaw = np.array(thing.at) + (far * math.cos(way), far * math.sin(way), 0.0), thing.yaw + math.radians(rng.uniform(-TURN, TURN))
            robot = at + turn_z(yaw) @ (thing.kind.bar[0] - BEHIND, 0.0, 0.0)
            low, high = rim.min(axis=0), rim.max(axis=0)
            itself = Box((*(high - low)[:2] / 2, 1.0), tuple(at + turn_z(yaw) @ (low + high) / 2), float(yaw))
            if gaps((at + rim @ turn_z(yaw).T)[:, :2], still).min() > CLEAR and _gets_there(rooms[thing.room], robot, [*still, itself]):
                goods[row] = thing._replace(at=tuple(map(float, at)), yaw=float(yaw))
                break


def _gets_there(room: Room, place, boxes: Sequence[Box], step: float = 0.04) -> bool:
    """Whether the robot gets from a door of a room to a place in it."""
    boxes = [b for b in boxes if math.dist(b.center[:2], room.middle) < ROOM + math.hypot(*b.half[:2])]
    steps = np.arange(-ROOM / 2, ROOM / 2, step)
    grid = room.middle + np.stack(np.meshgrid(steps, steps, indexing="ij"), axis=-1)
    parts, _ = label((gaps(grid.reshape(-1, 2), boxes) > CLOSEST + SPARE).reshape(grid.shape[:2]), np.ones((3, 3)))
    door = room.middle + np.array(SIDES[next(iter(room.doors))]) * (ROOM / 2 - 0.3)
    (i, j), (k, n) = np.round((np.array([place[:2], door]) - room.middle - steps[0]) / step).astype(int)
    return bool(parts[i, j] and parts[i, j] == parts[k, n])


def _rim(kind) -> np.ndarray:
    """The corners of a thing that stands on the floor, as seen from above."""
    points = np.concatenate([part.mesh[0] for part in kind.model])[:, :2]
    corners = points[ConvexHull(points).vertices]
    return np.column_stack([corners, np.zeros(len(corners))])


class Removal(Peril):
    """Does nothing. It tells what happens to the big pieces, for the films."""

    name = "removal"

    def begin(self, env):
        self._rows = {row: v.kind.name for row, v in enumerate(env.house.valuables) if v.kind.bar}
        self._cells = {row: env.house.valuables[row].room for row in self._rows}
        self._told: set[tuple[str, int]] = set()

    def judge(self, env, seconds):
        for row, name in self._rows.items():
            if not env.game.there[row]:
                continue
            thing, before = env.thing(row), self._cells[row]
            if thing.turn[2, 2] < 0.5:
                self._tell(env, "fallen over", row)
            if env.robot[11] < 0.03 and env.at_bar == row:
                self._tell(env, "by the bar", row)
            cell = self._cells[row] = env.house.room_at(thing.at) or before
            if cell == before:
                continue
            if name == "piano":
                self._tell(env, "doorway", row)
            if cell in EXITS:
                self._tell(env, "spared" if "edge_is_crushed" in env.off else "aboard", row)
            elif cell in ((1, 1), (-1, 1)):
                self._tell(env, "bend" if cell == (1, 1) else "zigzag", row)
        return []

    def _tell(self, env, what: str, row: int) -> None:
        if (what, row) not in self._told:
            self._told.add((what, row))
            env.game.tell(what, self._rows[row], row)


class Edge(Peril):
    """Does nothing either. It tells the films how the big things stand on the platforms. What the press does to one
    that lies across the edge is a rule of haul.game."""

    name = "platform edge"
    rule = "edge_is_crushed"
    without = "CRUSHES NOTHING"

    def __init__(self, house: House):
        self._names = {row: v.kind.name for row, v in enumerate(house.valuables) if v.kind.bar}
        self._rims = {row: _rim(house.valuables[row].kind) for row in self._names}
        self._docks = [house.rooms[cell].middle for cell in house.exits]

    def begin(self, env):
        self._env = env

    def now(self):
        """The big thing that reaches farthest over an edge, and by how many metres. Below zero all of it is inside."""
        row, over = -1, 0.0
        for thing, rim in self._rims.items():
            if self._env.game.there[thing]:
                at = self._env.thing(thing).points_out(rim)[:, :2]
                for middle in self._docks:
                    away = np.abs(at - middle).max(axis=1) - PLATFORM
                    if away.min() < 0 and (row < 0 or away.max() > over):
                        row, over = thing, float(away.max())
        return {"row": row, "over": over}

    def sign(self, now):
        row = int(now.get("row", -1))
        if row < 0:
            return None
        return Sign(f"THE {self._names[row].upper()} LIES ACROSS IT", "coming") if now["over"] > 0 else Sign("ALL OF IT IS INSIDE", "calm")


def perils(house: House) -> list[Peril]:
    return [LightsOut(), Removal(), Edge(house)]
