"""A house with three docks. It follows the numbers of level 5 of R.E.P.O., see haul.rules, and is made from a seed, see haul.house.make_house."""

from __future__ import annotations

from haul.house import House, make_house

LEVEL = 5  # of the original: how many rooms, docks and things there are, and how much a dock wants
FIRST, COUNT = 135, 160  # of so many houses this one is the most ordinary. Seed 0 is played there, and each further seed in the next house

TITLE = "House 3: Three Docks"
DOCKS = ("Dock 1", "Dock 2", "Dock 3")
INTRO = ("The press crushes what lies across the edge of the platform, even if the dock has counted it.",)
PLAYERS = {
    "well_inside": "The robot is driven by a script that knows where everything is. It carries things by hand and puts them down inside the edge.",
    "just_across": "The robot is driven by the script that wins, but it puts everything down as soon as the dock counts it.",
    "one_dock": "The robot is driven by a script that brings one full cart to one dock and then goes back to the truck.",
}
TELLS = ()
CAN_BE_OFF = {"edge_is_crushed": "the press takes what lies across the edge of a platform, if its middle is inside"}


def house(seed: int = 0) -> House:
    return make_house(LEVEL, (FIRST + seed) % COUNT)


def perils(house: House) -> list:
    """Nothing lives here."""
    return []
