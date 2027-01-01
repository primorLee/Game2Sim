"""A house with two docks. It follows the numbers of level 3 of R.E.P.O., see haul.rules, and is made from a seed, see haul.house.make_house."""

from __future__ import annotations

from haul.house import House, make_house

LEVEL = 3  # of the original: how many rooms, docks and things there are, and how much a dock wants
FIRST, COUNT = 117, 160  # of so many houses this one is the most ordinary. Seed 0 is played there, and each further seed in the next house

TITLE = "House 2: Two Docks"
DOCKS = ("Dock 1", "Dock 2")
INTRO = ("Only one dock can be open at a time. The button of the other one does nothing meanwhile.",)
PLAYERS = {
    "one_by_one": "The robot is driven by a script that knows where everything is. It opens each dock when it has brought the goods there.",
    "both_at_once": "The robot is driven by the script that wins, but it presses both buttons first and never again.",
    "one_dock": "The robot is driven by a script that brings one full cart to one dock and then goes back to the truck.",
}
TELLS = ()
CAN_BE_OFF = {"one_dock_at_a_time": "a button that is pressed while another dock is open works as soon as that one is done"}


def house(seed: int = 0) -> House:
    return make_house(LEVEL, (FIRST + seed) % COUNT)


def perils(house: House) -> list:
    """Nothing lives here."""
    return []
