"""A house with four docks. It follows the numbers of level 10 of R.E.P.O., see haul.rules, and is made from a seed, see haul.house.make_house."""

from __future__ import annotations

from haul.house import House, make_house

LEVEL = 10  # of the original: how many rooms, docks and things there are, and how much a dock wants
FIRST, COUNT = 138, 160  # of so many houses this one is the most ordinary. Seed 0 is played there, and each further seed in the next house

TITLE = "House 4: Four Docks"
DOCKS = ("Dock 1", "Dock 2", "Dock 3", "Dock 4")
INTRO = ("What a dock gets too much is lost for the others.",)
PLAYERS = {
    "share_out": "The robot is driven by a script that knows where everything is. It decides first what goes to which dock.",
    "fill_the_cart": "The robot is driven by the script that wins, but it fills the cart each time with what is worth most.",
    "one_dock": "The robot is driven by a script that brings one full cart to one dock and then goes back to the truck.",
}
TELLS = ()
CAN_BE_OFF = {"surplus_is_lost": "what a dock gets too much counts for the next one"}


def house(seed: int = 0) -> House:
    return make_house(LEVEL, (FIRST + seed) % COUNT)


def perils(house: House) -> list:
    """Nothing lives here."""
    return []
