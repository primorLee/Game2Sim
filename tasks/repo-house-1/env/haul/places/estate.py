"""A house with one dock. It follows the numbers of level 1 of R.E.P.O., see haul.rules, and is made from a seed, see haul.house.make_house."""

from __future__ import annotations

from haul.house import House, make_house

LEVEL = 1  # of the original: how many rooms, docks and things there are, and how much a dock wants
FIRST, COUNT = 15, 160  # of so many houses this one is the most ordinary. Seed 0 is played there, and each further seed in the next house

TITLE = "House 1: One Dock"
DOCKS = ("Dock",)
INTRO = ("The dock is open before the cart comes. So the press starts by itself, 4.5 s after the goods have arrived.",)
PLAYERS = {
    "step_back": "The robot is driven by a script that knows where everything is. It lets go of the cart and backs away.",
    "hold_on": "The robot is driven by the script that wins, but it keeps its hand on the cart until the press has come.",
    "skip_the_dock": "The robot is driven by a script that fills the cart and goes back to the truck without using the dock.",
}
TELLS = ()
CAN_BE_OFF = {"press_hits_robot": "the press does the robot no harm"}


def house(seed: int = 0) -> House:
    return make_house(LEVEL, (FIRST + seed) % COUNT)


def perils(house: House) -> list:
    """Nothing lives here."""
    return []
