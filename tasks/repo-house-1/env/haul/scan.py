"""Looks at a house without playing in it: how large it is, and what would make a game there worthless. Needs no simulator."""

from __future__ import annotations

import math

import numpy as np

from haul.house import LANE, SIDES, House, _can_stand_at
from haul.rules import GLASS, THIN
from haul.shapes import gaps, outline
from haul.tours import share_out

TRUCK = (0, -1)
CART_HALF = 0.30  # metres, the cart with its wheels needs so much to each side


def doorways(house: House) -> dict:
    """How many doorways there are between the truck and each room that one gets to."""
    far, todo = {TRUCK: 0}, [TRUCK]
    for cell in todo:
        for other in house.rooms[cell].doors.values():
            if other not in far:
                far[other] = far[cell] + 1
                todo.append(other)
    return far


def numbers(house: House) -> dict:
    far, worth = doorways(house), sum(thing.worth for thing in house.valuables)
    return {
        "rooms": len(house.rooms),
        "things": len(house.valuables),
        "dollars": worth,
        "dollars_for_each_dock": house.quota,
        "percent_wanted": round(100 * house.quota * len(house.exits) / worth, 1),
        "percent_glass": round(100 * sum(thing.worth for thing in house.valuables if thing.kind.tough in (GLASS, THIN)) / worth, 1),
        "doorways_to_the_docks": sum(far.get(cell, 0) for cell in house.exits),
    }


def faults(house: House) -> list[str]:
    found, far = [], doorways(house)
    found += [f"no way into the {room.kind}" for cell, room in house.rooms.items() if cell not in far]
    solid = {cell: outline([box for placed in room.pieces for box in placed.boxes()]) for cell, room in house.rooms.items()}
    for cell, room in house.rooms.items():
        for side in room.doors:  # from the doorway to the middle of the room
            way = room.middle + np.linspace(0, 1, 40)[:, None] * np.array(SIDES[side]) * 3.0
            if solid[cell] and room.kind != "truck" and gaps(way, solid[cell]).min() < min(CART_HALF, LANE):
                found.append(f"furniture in the way of the cart in the {room.kind}")
                break
    for thing in house.valuables:
        cell = house.room_at(thing.at)
        if cell is None or not _can_stand_at(house.rooms[cell], np.array(thing.at), solid[cell]):
            found.append(f"no place to stand in front of the {thing.kind.name}")
    for k, one in enumerate(house.valuables):
        for other in house.valuables[:k]:
            if abs(one.at[2] - other.at[2]) < 0.05 and math.dist(one.at[:2], other.at[:2]) < 0.7 * (one.kind.radius + other.kind.radius):
                found.append(f"the {one.kind.name} stands in the {other.kind.name}")
    worth = {row: float(thing.worth) for row, thing in enumerate(house.valuables)}
    rooms = {row: house.room_at(thing.at) or TRUCK for row, thing in enumerate(house.valuables)}
    goals = {dock: float(house.quota) for dock in range(len(house.exits))}
    if share_out(worth, rooms, goals, house.exits, lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1])) is None:
        found.append("the goods cannot be shared out so that every dock gets enough")
    return found
