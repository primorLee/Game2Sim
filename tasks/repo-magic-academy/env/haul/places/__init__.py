"""The place where the game is played. Its module in this folder holds

    house(seed) -> House        the rooms and all that stands in them
    perils(house) -> list       what lives there, see haul.perils
    CAN_BE_OFF                  rules that a test can switch off, and what happens then
    TELLS                       lines about it for a model that is going to play there
    TITLE, INTRO                its name, and lines about it for the first card of a film
    PLAYERS                     lines about the plans of policies/plans.py, by their names, for the same card
    DOCKS                       what its exits are called

and, if it needs them,

    NARROW                      cells through which the cart is not meant to go
    DOORWAY                     metres between the posts of its doorways, if they are narrower than usual
    MOMENTS                     what a film says when something happens, by the names of events
    LIVELY                      names of goods that move by themselves
    ON_MAP                      colours of loose bodies on the map of a film, None for those that do not matter
    KEY                         what else the map of a film explains: words, shape, and colour
"""

from __future__ import annotations

from importlib import import_module
from typing import NamedTuple

from haul.house import DOOR_WIDE

PLACE = "academy"


class Moment(NamedTuple):
    """What a film says when something happens, and how it slows down around it."""

    line: str
    before: float = 1.0  # seconds of the game
    after: float = 2.5
    speed: float = 2.0
    most: int = 3  # so often in one film
    sees: str = ""  # the picture shows the body or thing of that name beside the robot


def _place(what: str = ""):
    return import_module(f"haul.places.{PLACE}{what}")


def house_of(seed: int = 0):
    """The house with the bodies of all that lives there."""
    house = _place().house(seed)
    house.loose = [*house.loose, *(body for peril in perils_of(house) for body in peril.loose())]
    return house


def perils_of(house) -> list:
    """New ones every time, as a game leaves its marks on them."""
    return _place().perils(house)


def can_be_off() -> dict[str, str]:
    """The rules that a game can do without, and what is different then. The first one is what the task tests, and the
    last one is what stops the shortcut."""
    return {**_place().CAN_BE_OFF, "docks_come_first": "the button in the truck works before all docks are done"}


def tells() -> list[str]:
    return list(_place().TELLS)


def film() -> tuple[str, list[str], dict[str, str]]:
    place = _place()
    return place.TITLE, list(place.INTRO), dict(place.PLAYERS)


def docks() -> tuple[str, ...]:
    return tuple(_place().DOCKS)


def moments() -> dict[str, Moment]:
    return dict(getattr(_place(), "MOMENTS", {}))


def narrow() -> tuple:
    """The rooms where the cart does not get from a doorway to the middle."""
    return tuple(getattr(_place(), "NARROW", ()))


def doorway() -> float:
    return float(getattr(_place(), "DOORWAY", DOOR_WIDE))


def lively() -> tuple[str, ...]:
    return tuple(getattr(_place(), "LIVELY", ()))


def on_map() -> dict[str, tuple[int, int, int] | None]:
    return dict(getattr(_place(), "ON_MAP", {}))


def key() -> tuple[tuple[str, str, tuple[int, int, int]], ...]:
    return tuple(getattr(_place(), "KEY", ()))
