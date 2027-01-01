"""A school of magic, after the academy of R.E.P.O.: some goods move by themselves, and pits and a pool of
lava break up the floors.

                                  north dock
                                      |
                greenhouse - bridge - stars
                     |          |       |
    west dock - library ---- duels   potions
                     |          |       |
                 trophies --- gate - classroom
                                |
                              truck

The greenhouse has a pit in one half, the hall with the bridge three, and the hall for duels a pool of lava.
Values and toughness of the goods are those of the original. All else here is our own.
"""

from __future__ import annotations

import math
from dataclasses import replace

from haul.furniture import Piece
from haul.house import House, Pit, Placed, Room, Style, Valuable, against, complete, connect
from haul.paint import paint
from haul.perils import LightsOut, Peril, Pits
from haul.places import Moment
from haul.places import academy_rooms as r
from haul.places.academy_alive import (
    BALL, BESOM, BITE, BOOK, FLASK, HANGS_S, HIGH, LIES_S, MOVES, RESTS_S, ROLL_S, SNAP, WAY_COLOUR, Balls, Besoms, Books, Flasks, first_rest,
)
from haul.places.academy_goods import KINDS
from haul.rules import QUOTA_CURVE
from haul.stuff import real

LEVEL = 7  # of the original: it says what share of all there is the docks want

TITLE = "The School of Magic"
DOCKS = "North dock", "West dock"
INTRO = [
    "Some goods here move by themselves: besoms fly off, books bite, glass balls roll, flasks drift.",
    "There are pits in the floors, and a pool of lava.",
]
PLAYERS = {
    "wait_until_it_rests": "The robot is driven by a script that knows their habits. It waits until a thing rests, and takes it then.",
    "reach_where_it_was": "The robot is driven by the script that wins, but it reaches for each thing where it was when the game began.",
    "one_dock": "The robot is driven by a script that brings enough for both docks to the west dock, and nothing to the other.",
}
CAN_BE_OFF = {MOVES: "besoms, books, glass balls and flasks stand still like any other thing, and do nothing"}
LIVELY = (BESOM, BOOK, BALL, FLASK)
KEY = (("way of a besom", "line", WAY_COLOUR),)
TELLS = [
    "Some goods here move by themselves, but not in the cart and not on a platform: there they are calm. What they do by themselves costs nothing.",
    f"A flying besom, which is a broom, hangs in the air, its stick about {HIGH:.1f} m high. It rests there for {RESTS_S:.0f} seconds, turns, flies slowly to another perch in its room, and rests again. In the hand it struggles. Dropped, it gets up again after a moment. It is longer than the cart, and counts as in the cart when its middle is.",
    f"A biting book stands on the floor. It rests for {SNAP[0][1]:.0f} seconds with its covers ajar. Then it opens them wide and snaps twice. Every third time it hops a little way as well. A hand that is at it while they are wide open gets bitten: that costs {BITE:.0f} health, and the hand opens.",
    f"A crystal ball on a round table rolls about slowly for {ROLL_S:.0f} seconds and then lies still for {LIES_S:.0f}.",
    f"A floating flask hangs in the air above a short column. It rests for {HANGS_S:.0f} seconds and then drifts a little. Touched, it comes back slowly. Away from its column it falls.",
]
MOMENTS = {
    "catches": Moment("It catches the flying besom", 2.0, 2.0, 1.5, 2),
    "escapes": Moment("The besom tears itself out of the hand", 1.0, 2.5, 1.0, 2),
    "bites": Moment("The book bites, and the hand opens", 1.2, 2.0, 1.0, 2),
    "misses": Moment("The hand closes where it was, but it has moved since then", 1.5, 2.5, 1.5, 6),
}
NARROW = ((0, 2),)  # its bridge is for the robot


# ---------------------------------------------------------------- the rooms


def _p(code: str, rough: float = 0.8):
    """Velvet of some colour."""
    return real("velour_velvet", code, rough=rough)


def _stones(photo: str, wall: str, course: str, dark: str, fine: str, **more) -> tuple:
    """The masonry of a wall, the big stones along its foot, and two for what is carved: a dark one and a finer one."""
    return (real(photo, wall, rough=0.92, lay="upright", bump=1.3, **more), *(real(name, code, rough=0.9, wide=wide, lay="grain") for name, code, wide in (("rock_surface", course, 1.6), ("rock_surface", dark, 1.6), ("white_plaster_02", fine, 1.2))))


def _flags(photo: str, code: str, rough: float = 0.7, kind: str = "laid", **more) -> tuple:
    """Slabs of worn stone. Around pits the floor of a house has "tiles" of half a metre, and so has the photograph."""
    return kind, *(real(photo, code, rough=rough, lay="upright", **more),) * 2


def _boards(a: str, b: str) -> tuple:
    return "planks", *(real("oak_veneer_01", c, rough=0.6, wide=1.3, bump=1.8) for c in (a, b))


def _look(floor, lamp, strength, ceiling, panel=None, **more) -> Style:
    """Without `panel` the lower part of the walls is of the same stones as the upper one."""
    kind, *ground = floor
    return Style(kind, tuple(ground), panel or r.MORTAR, r.MORTAR, lamp, (), strength=strength, ceiling=ceiling, plain=panel is None,
                 frame=r.STONE_LIGHT, pit=real("medieval_blocks_03", "5a564e", lay="upright"), kerb=real("Metal007", "735e3b", rough=0.5), **more)


GREY, ROUGH = _stones("stone_brick_wall_001", "77736b", "6b6861", "5c5952", "8d887e"), _stones("castle_wall_slates", "716e68", "66635d", "55524d", "87837a")
BLUE = _stones("medieval_blocks_03", "6a6e74", "62666c", "52565c", "85898f")
ASHEN = _stones("castle_wall_varriation", "6b6965", "605e5b", "514f4c", "86827b")
LILAC, PLUM = _stones("castle_wall_slates", "706b6f", "655f64", "544f54", "888386"), _stones("stone_brick_wall_001", "6f6a6c", "635e61", "524e51", "868184")
GREEN, MOSSY = _stones("rock_wall_08", "656a60", "5a5f55", "4a4e46", "7f8476"), _stones("castle_wall_varriation", "6c7066", "5e6258", "4d5148", "858a7c")
BUFF, FIELD = _stones("medieval_blocks_03", "877b69", "756a5a", "635a4d", "a09480"), _stones("castle_wall_varriation", "77736b", "6b6861", "5c5952", "8d887e")

SLABS = real("castle_brick_01", "5c5850", rough=0.95, lay="upright")  # overhead
BEAMED = real("old_planks_02", "40322a", rough=0.85, lay="upright")
CARPET_STONES = "laid", *(real("cobblestone_floor_04", c, rough=0.72, lay="upright") for c in ("6f6b62", "6f6b62"))
PANELS = real("dark_wood", "432b1c", rough=0.55, wide=1.1, coat=0.1)

WARM, MOON, VIOLET, SICKLY, TEAL, FIRE = (1.0, 0.78, 0.53), (0.74, 0.84, 1.0), (0.86, 0.78, 1.0), (0.95, 1.0, 0.82), (0.76, 1.0, 0.91), (1.0, 0.71, 0.42)
LOOKS = {
    (0, 0): ("gate hall", GREY, _look(_flags("large_grey_tiles", "716c63"), WARM, 0.88, SLABS)),
    (0, 1): ("duelling hall", LILAC, _look(_flags("floor_tiles_06", "625c60", 0.55, "tiles", wide=2.0), WARM, 0.85, SLABS)),
    (0, 2): ("bridge hall", BLUE, _look(_flags("worn_tile_floor", "5d6269", 0.6, "tiles"), MOON, 0.75, SLABS)),
    (1, 0): ("classroom", FIELD, _look(_boards("54402f", "604a37"), WARM, 1.05, BEAMED, PANELS)),
    (1, 1): ("potion room", GREEN, _look(_flags("stone_tiles", "565b52", 0.6), SICKLY, 0.95, SLABS)),
    (1, 2): ("star room", ASHEN, _look(_boards("40353a", "4a3e42"), VIOLET, 1.05, real("worn_plaster_wall", "1b2547", rough=0.95), real("dark_wood", "302a33", rough=0.55, wide=1.1, coat=0.1))),
    (-1, 0): ("trophy hall", BUFF, _look(("tiles", real("Marble020", "8a7e6b", rough=0.40, lay="grain"), real("Marble016", "3f3532", rough=0.40, lay="grain")), WARM, 1.0, SLABS, real("dark_wood", "42221c", rough=0.5, wide=1.1, coat=0.2))),
    (-1, 1): ("library", PLUM, _look(_boards("4b3628", "553e2e"), WARM, 1.0, SLABS, real("dark_wood", "362317", rough=0.5, wide=1.1, coat=0.2))),
    (-1, 2): ("greenhouse", MOSSY, _look(_flags("worn_tile_floor", "646a5a", 0.7, "tiles"), WARM, 0.62, None)),
    (1, 3): ("extraction", ROUGH, _look(CARPET_STONES, FIRE, 1.15, BEAMED)),
    (-2, 1): ("extraction", ROUGH, _look(CARPET_STONES, FIRE, 1.15, BEAMED)),
    (0, -1): ("truck", ROUGH, _look(CARPET_STONES, MOON, 1.0, BEAMED)),
}
DOORS = [((0, -1), "n"), ((0, 0), "n"), ((0, 0), "e"), ((0, 0), "w"), ((0, 1), "n"), ((0, 1), "w"), ((0, 2), "e"), ((0, 2), "w"), ((1, 0), "n"), ((1, 1), "n"), ((1, 2), "n"), ((-1, 0), "n"), ((-1, 1), "n"), ((-1, 1), "w")]
EXITS = [(1, 3), (-2, 1)]  # the docks
SIGNS = {(0, -1): "star", (0, 0): "star", (0, 1): "flame", (0, 2): "eye", (1, 0): "moon", (1, 1): "flame", (1, 2): "star", (1, 3): "moon", (-1, 0): "star", (-1, 1): "eye", (-1, 2): "leaf", (-2, 1): "moon"}


class Plan:
    """Fills a room. All places are seen from its middle."""

    def __init__(self, room: Room, shades, goods: list[Valuable], seed: int):
        self.room, self.shades, self.goods, self.seed = room, shades, goods, seed

    def lamp(self, kind, *how) -> None:
        """It brings the light of the room, so there is no other one under the ceiling."""
        style = self.room.style
        self.free(kind(*how, light=style.lamp, strength=style.strength), 0, 0)
        self.room.look = replace(style, strength=0.0)

    def wall(self, piece: Piece, side: str, along: float) -> Placed:
        against(self.room, piece, side, along)
        return self.room.pieces[-1]

    def free(self, piece: Piece, x: float, y: float, degrees: float = 0.0) -> Placed:
        self.room.pieces.append(Placed(piece, tuple(self.room.middle + (x, y)), math.radians(degrees)))
        return self.room.pieces[-1]

    def stones(self, but: str = "") -> None:
        i, j = self.room.cell
        for number, side in enumerate("nesw"):
            if side not in but:
                door = side in self.room.doors
                self.wall(r.stones(door, 100 * (i + 5) + 10 * (j + 5) + number, *self.shades, whole=self.room.style.plain), side, 0.0)
                if door:
                    self.wall(r.portal(self.shades[3], self.shades[2], SIGNS[self.room.doors[side]]), side, 0.0)

    def good(self, name: str, worth: int, x: float, y: float, z: float = 0.0, degrees: float = 0.0) -> None:
        at = (*(self.room.middle + (x, y)), z)
        self.goods.append(Valuable(KINDS[name], worth, tuple(map(float, at)), math.radians(degrees), self.room.cell))

    def good_on(self, name: str, worth: int, place: Placed, spot: int, degrees: float = 0.0) -> None:
        at = place.out(place.piece.spots[spot].at)
        self.good(name, worth, *(at[:2] - self.room.middle), at[2], degrees)

    def besom(self, worth: int, number: int, first, second) -> None:
        """It begins above one of two perches, as the seed says. Each of them is given as x, y and degrees."""
        x, y, degrees = (first, second)[first_rest(self.seed, number)[0]]
        self.good(BESOM, worth, x, y, 0.74, degrees)


def _gate_hall(p: Plan) -> None:
    p.stones()
    p.free(r.vault(p.shades[3]), 0, 0)
    p.lamp(r.wheel_lamp)
    p.free(r.floating_candles(3), 0, 0)
    p.free(r.star_floor(), 0, 0)
    p.free(r.stair(), 0, 0)
    p.free(r.fountain(), -1.85, 1.85)
    p.wall(r.lancet(0, True, (0.72, 0.60, 1.0)), "w", 1.85)
    p.wall(r.banner(r.VIOLET, r.GOLD, "moon"), "n", -1.42)
    p.wall(r.banner(r.TEAL, r.GOLD, "star"), "n", -2.32)
    p.wall(r.banner(r.TEAL, r.GOLD, "star"), "w", -2.30)
    p.wall(r.banner(r.VIOLET, r.GOLD, "moon"), "w", -1.45)
    luggage = p.wall(r.trunks(0), "w", -1.88)
    p.free(r.mage(True), -1.62, -2.90)
    p.wall(r.notice_board(), "s", 1.72)
    table = p.wall(r.arcade_table(p.shades[3], r.OLD_OAK, r.WINE), "s", 1.72)
    p.wall(r.pegs(0), "e", -1.72)
    p.good_on("gem box", 1000, luggage, 0, -80)
    p.good_on("goblin head", 2700, table, 0, 95)


def _duelling_hall(p: Plan) -> None:
    p.room.pits.append(Pit((1.0, -2.0), (2.5, 2.0), lava=True))
    p.stones()
    p.free(r.vault(p.shades[3], r.BRASS), 0, 0)
    p.lamp(r.wheel_lamp)
    p.free(r.long_carpet(), 0, 0)
    p.wall(r.dragon_spout(), "e", 0.0)
    p.free(r.lava_skin(1.5, 4.0), 1.75, 0)
    p.wall(r.lancet(2, True, (1.0, 0.55, 0.40)), "e", 1.75)
    p.wall(r.lancet(7, True, (1.0, 0.55, 0.40)), "e", -1.75)
    p.wall(r.brazier(True), "n", 2.45)
    p.wall(r.brazier(True), "s", 2.45)
    p.wall(r.banner(r.WINE, r.GOLD, "flame"), "n", 1.55)
    p.wall(r.banner(r.WINE, r.GOLD, "flame"), "s", 1.55)
    rack = p.wall(r.wand_rack(), "n", -1.72)
    p.wall(r.stands(), "s", -1.92)
    p.wall(r.banner(r.TEAL, r.GOLD, "star"), "s", -1.45)
    p.wall(r.banner(r.VIOLET, r.GOLD, "eye"), "s", -2.35)
    p.wall(r.crossed(), "w", -1.45)
    p.free(r.dummy(r.VIOLET), -2.78, 1.42, -90)
    for y in (2.25, -2.25):  # it flies from one to the other, over the lava
        p.free(r.perch(), 1.35, y, 90)
    p.besom(11200, 0, (1.35, 2.25, 90), (1.35, -2.25, 90))
    p.good_on("star wand", 4800, rack, 0, 172)


def _bridge_hall(p: Plan) -> None:
    holes = [Pit((-2.5, -2.5), (-0.5, -1.0)), Pit((1.0, -2.5), (2.5, -1.0)), Pit((-1.0, 1.0), (1.0, 2.5))]
    p.room.pits.extend(holes)
    p.stones()
    p.free(r.vault(p.shades[3], r.GOLD, more=True), 0, 0)
    p.lamp(r.ringed_lamp, r.SILVER, paint("d8e6ff", glow=4.0))
    for number, hole in enumerate(holes):
        p.free(r.abyss(hole.low, hole.high, number, colours=(r.VIOLET_GLOW, r.TEAL_GLOW) if number else (r.TEAL_GLOW, r.VIOLET_GLOW), light=r.VIOLET_LIGHT if number else r.TEAL_LIGHT), 0, 0)
    p.wall(r.rose_window(), "n", 0.0)
    altar = p.wall(r.arcade_table(p.shades[3], p.shades[3], r.VIOLET, wide=1.70, deep=0.42, high=0.80, bays=5, spots=((-0.68, "medium"),)), "n", 0.0)
    for x in (-1.9, 1.9):
        p.wall(r.lancet(3, False), "n", x)
        p.wall(r.lancet(4, False), "s", x)
    p.wall(r.fallen(), "w", 1.75)
    p.wall(r.banner(r.VIOLET, r.SILVER, "eye"), "w", 1.55)
    p.wall(r.banner(r.VIOLET, r.SILVER, "eye"), "w", -1.75)
    p.wall(r.banner(r.MIDNIGHT, r.SILVER, "moon"), "e", -1.75)
    p.free(r.candle_tree(), 2.62, 2.62, 135)
    p.wall(r.banner(r.MIDNIGHT, r.SILVER, "moon"), "e", 1.55)
    p.good_on("cube of knowledge", 10800, altar, 0, 12)  # looking from the room, on the right


def _classroom(p: Plan) -> None:
    p.stones()
    p.free(r.beams(), 0, 0)
    p.lamp(r.wheel_lamp)
    p.wall(r.blackboard(), "e", -0.25)
    desk = p.free(r.masters_desk(), 2.25, -0.25, 90)
    p.free(r.high_chair(r.VIOLET), 2.86, 1.12, 104)
    desks = [p.free(r.school_desk(number), x, y, -90) for number, (x, y) in enumerate(((-0.35, -1.32), (-0.35, -2.38), (-1.95, -1.32), (-1.95, -2.38), (-1.95, 1.32), (-1.95, 2.38)))]
    for x in (-1.9, 0.0, 1.9):
        p.wall(r.lancet(5, False), "s", x)
    p.wall(r.lancet(1, True, (0.80, 0.70, 1.0), 4200.0), "e", 2.10)
    p.wall(r.pegs(1), "w", 1.75)
    p.wall(r.banner(r.TEAL, r.GOLD, "leaf"), "w", -1.45)
    p.wall(r.banner(r.WINE, r.GOLD, "flame"), "w", -2.30)
    p.wall(r.curiosities(0), "n", 1.72)
    p.wall(r.sconce(False), "n", -1.25)
    p.good(BOOK, 2200, 0.95, 0.35, 0.0, 200)
    p.good_on("power crystal", 2300, desk, 0, 90)
    p.good_on("small potion", 1700, desks[0], 1)


def _potion_room(p: Plan) -> None:
    p.stones()
    p.free(r.vault(p.shades[3], r.COPPER), 0, 0)
    p.lamp(r.cage_lamp)
    p.free(r.great_cauldron(), 1.80, 1.78)
    bench = p.wall(r.still(), "e", -1.72)
    p.wall(r.drawers(), "e", 0.0)
    p.wall(r.lancet(8, False, r.MOON_LIGHT, 4200.0), "e", 0.0)
    p.wall(r.bottles(0), "s", 1.62)
    p.wall(r.bottles(1), "w", 2.12)
    p.wall(r.bottles(2), "w", -2.12)
    table = p.free(r.mixing_table(), -2.86, 0.0, -90)
    p.wall(r.lancet(4, True, (0.60, 1.0, 0.70), 4200.0), "w", 0.0)
    p.wall(r.kettles(), "s", -1.62)
    p.wall(r.lancet(6, False, r.MOON_LIGHT, 4200.0), "s", -1.62)
    p.free(r.herbs(0), -1.20, 1.55, 0)
    p.free(r.herbs(1), 1.25, -1.45, 90)
    p.wall(r.sconce(True), "n", -1.35)
    p.wall(r.banner(_p("2f6a48", 0.9), r.COPPER, "leaf"), "n", -2.10)
    for x, y, worth in ((-1.40, 1.60, 2900), (-1.35, -1.55, 2600)):
        p.free(r.rune_stone(), x, y, 20)
        p.good(FLASK, worth, x, y, 0.62, 30)
    p.good_on("master potion", 4100, bench, 1, 90)
    p.good_on("love potion", 2600, table, 0, 0)


def _star_room(p: Plan) -> None:
    p.stones()
    p.free(r.starry_sky(), 0, 0)
    p.lamp(r.ringed_lamp)
    p.free(r.star_rug(), 0, 0)
    p.free(r.orrery(), 1.86, 1.86)
    p.wall(r.telescope(), "e", 0.0)
    p.wall(r.lancet(6, False), "e", 0.0)
    p.wall(r.lancet(9, False, strength=3600.0), "e", 1.90)
    first = p.free(r.seers_table(r.VIOLET, ((math.radians(-18), r.WINE), (math.radians(-108), r.TEAL))), 1.72, -1.86)
    second = p.free(r.seers_table(r.TEAL, ((math.radians(200), r.VIOLET), (math.radians(252), r.WINE))), -1.80, -1.80)
    charts = p.wall(r.chart_table(), "n", -1.78)
    p.wall(r.lancet(3, True, (0.66, 0.66, 1.0), 4200.0), "n", -1.78)
    p.wall(r.drapes(r.VIOLET), "s", 2.10)
    p.wall(r.drapes(r.VIOLET), "s", -2.10)
    p.wall(r.drapes(r.MIDNIGHT), "w", -1.90)
    p.wall(r.banner(r.MIDNIGHT, r.GOLD, "eye"), "w", 1.60)
    p.free(r.candle_tree(), -2.62, 1.05, -90)
    p.good_on(BALL, 7200, first, 0)
    p.good_on(BALL, 6400, second, 0)
    p.good_on("power crystal", 2800, charts, 2, 20)


def _trophy_hall(p: Plan) -> None:
    p.stones()
    p.free(r.vault(p.shades[3], r.GOLD), 0, 0)
    p.lamp(r.wheel_lamp, r.BRASS)
    p.free(r.long_carpet(3.4, 1.10, r.WINE, _p("4d1626", 0.9), across=True), -0.35, 0.0)
    p.wall(r.cups(1.70, 0), "s", -1.90)
    p.wall(r.cups(1.70, 1), "s", 1.88)
    p.wall(r.lancet(1, True, (1.0, 0.82, 0.55)), "s", 0.0)
    p.wall(r.dragon_skull(1.86), "w", 0.0)
    relics = p.wall(r.arcade_table(p.shades[3], r.WALNUT, r.WINE, wide=1.70, bays=5, spots=((-0.55, "small"), (0.0, "tiny"), (0.55, "small"))), "w", 0.0)
    for y in (-1.75, 1.75):
        p.wall(r.lancet(0 if y < 0 else 3, True, (1.0, 0.80, 0.60), 4200.0), "w", y)
    p.free(r.griffin(), -2.56, 2.56, -135)
    p.wall(r.portraits(0), "e", 1.92)
    p.wall(r.portraits(2), "e", -1.92)
    p.wall(r.banner(r.WINE, r.GOLD, "star"), "n", 1.42)
    p.wall(r.banner(r.VIOLET, r.GOLD, "moon"), "n", 2.32)
    p.wall(r.banner(r.WINE, r.GOLD, "star"), "n", -1.42)
    column = p.free(r.show_column(), 1.85, 1.85)
    for x, y in ((-1.35, -1.25), (1.45, -1.25)):
        p.free(r.perch(), x, y, 0)
    p.besom(10300, 1, (1.45, -1.25, 180), (-1.35, -1.25, 180))
    p.good_on("crown", 600, column, 0)
    p.good_on("poison chalice", 2400, relics, 2, 0)


def _library(p: Plan) -> None:
    p.stones()
    p.free(r.vault(p.shades[3], r.GOLD), 0, 0)
    p.lamp(r.wheel_lamp, r.BRASS)
    p.free(r.flying_books(1), 0, 0)
    p.free(r.long_carpet(5.5, 1.10, r.TEAL, _p("0f4a4d", 0.9)), 0, 0)
    p.wall(r.tall_case(0, 1.94), "n", -1.90)
    p.wall(r.tall_case(1, 1.94, ladder=True), "n", 1.90)
    p.wall(r.tall_case(2, 1.94, ladder=True), "s", -1.90)
    p.wall(r.tall_case(3, 1.94, chained=True), "s", 1.90)
    for number, (side, y) in enumerate((("w", 1.58), ("w", -1.58), ("e", 1.58), ("e", -1.58))):
        p.wall(r.tall_case(4 + number, 1.20), side, y)
    table = p.free(r.reading_table(), -1.72, 2.52, 180)
    p.free(r.lectern(), 1.72, -2.42, 8)
    p.free(r.book_tower(0), 2.30, 0.98)
    p.free(r.book_tower(1, 9), 2.32, -2.28)
    p.free(r.book_tower(2, 12), -2.32, -0.90)
    p.good(BOOK, 2800, 1.35, 1.30, 0.0, -20)
    p.good(BOOK, 2500, -1.30, -1.35, 0.0, 160)
    p.good_on("bird skull", 600, table, 1, -75)


def _greenhouse(p: Plan) -> None:
    hole = Pit((-2.5, -0.5), (-1.0, 2.5))
    p.room.pits.append(hole)
    p.stones("nw")
    for number, along in enumerate((-2.19, -0.73, 0.73, 2.19)):
        p.wall(r.glass_wall(number, "winter_forest"), "n", along)
        p.wall(r.glass_wall(number, "winter_slope"), "w", along)
    p.free(r.glass_roof(), 0, 0)
    p.lamp(r.vine_lamp)
    p.free(r.hanging_pots(), 0, 0)
    p.free(r.roots(hole.low, hole.high), 0, 0)
    first = p.free(r.plant_bench(0), 1.45, 2.76, 180)
    second = p.wall(r.plant_bench(2), "e", 1.46)
    p.wall(r.snapper(), "s", 1.72)
    p.free(r.toadstools(), -2.15, -2.05)
    p.wall(r.sacks(), "e", -1.62)
    p.wall(r.banner(_p("2f6a48", 0.9), r.GOLD, "leaf"), "s", -1.35)
    p.wall(r.lancet(5, True, (0.55, 1.0, 0.75), 4200.0), "e", -1.62)
    p.free(r.rune_stone(), 1.20, -1.25, 0)
    p.good(FLASK, 2300, 1.20, -1.25, 0.62, 100)
    p.good_on("red mushroom", 2500, first, 2)
    p.good_on("glowing jar", 1500, second, 1)


def _arrival(p: Plan) -> None:
    """The yard where the truck stands. Torches show the way in."""
    p.stones()
    p.free(r.beams(), 0, 0)
    for side in "we":
        p.wall(r.sconce(False, 7600.0), side, -0.60)
    for s in (1, -1):
        p.wall(r.sconce(False, 5200.0), "n", 1.42 * s)
        p.wall(r.banner(r.WINE, r.GOLD, "star"), "n", 2.22 * s)


def _yard(p: Plan) -> None:
    (side,) = p.room.doors
    far = {"s": "n", "e": "w"}[side]
    left, right = ("w", "e") if side == "s" else ("s", "n")
    away = 1 if side == "s" else -1  # along a side wall, away from the door
    p.stones()
    p.wall(r.gate(), far, 0.0)
    style = p.room.style  # two lamps, as the press comes down in the middle
    for s in (1, -1):
        x, y = (1.75 * s, -1.45) if side == "s" else (1.45, 1.75 * s)
        p.free(r.cage_lamp(r.IRON, r.WARM, light=style.lamp, strength=0.55 * style.strength), x, y)
    p.room.look = replace(style, strength=0.0)
    p.free(r.beams(), 0, 0)
    for along in (-1.65, 1.65):
        p.wall(r.lantern_post(), far, along)
    p.wall(r.banner(r.VIOLET, r.GOLD, "moon"), far, -2.35)
    p.wall(r.banner(r.TEAL, r.GOLD, "star"), far, 2.35)
    p.wall(r.trunks(1 if side == "s" else 2), right, 1.75 * away)
    p.wall(r.crossed(), right, 1.75 * away)
    p.wall(r.trunks(3), left, -0.2 * away)
    p.wall(r.lancet(2, side == "e", (0.8, 0.7, 1.0), 4200.0), left, -0.2 * away)


FILLED = {
    (0, 0): _gate_hall, (0, 1): _duelling_hall, (0, 2): _bridge_hall, (1, 0): _classroom, (1, 1): _potion_room, (1, 2): _star_room,
    (-1, 0): _trophy_hall, (-1, 1): _library, (-1, 2): _greenhouse, (1, 3): _yard, (-2, 1): _yard, (0, -1): _arrival,
}


def house(seed: int = 0) -> House:
    """The same rooms and goods every time. The seed says at which perches the besoms begin, and how far all that
    moves is in its habits, see haul.places.academy_alive."""
    rooms = {cell: Room(cell, kind, look=look) for cell, (kind, _, look) in sorted(LOOKS.items(), key=lambda item: item[0] != (0, -1))}
    for cell, side in DOORS:
        connect(rooms, cell, side)
    goods: list[Valuable] = []
    for cell, fill in FILLED.items():
        fill(Plan(rooms[cell], LOOKS[cell][1], goods, seed))
    # Both docks together want the share of everything that the original wants on that level. It is a little more than
    # all the goods that stand still are worth, so nobody can do without those that move.
    goal = int(0.7 * QUOTA_CURVE[LEVEL - 1] * sum(v.worth for v in goods) / len(EXITS))
    return complete(LEVEL, seed, rooms, goods, list(EXITS), goal=goal, night=60.0, sky="qwantani_night_puresky")


def perils(house: House) -> list[Peril]:
    return [Pits(), Besoms(house), Books(house), Balls(house), Flasks(house), LightsOut()]
