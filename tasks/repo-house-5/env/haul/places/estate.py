"""A house with five docks. It follows the numbers of level 20 of R.E.P.O., see haul.rules, and is made from a seed, see haul.house.make_house."""

from __future__ import annotations

from haul.house import House, make_house

LEVEL = 20  # of the original: how many rooms, docks and things there are, and how much a dock wants
FIRST, COUNT = 90, 160  # of so many houses this one is the most ordinary. Seed 0 is played there, and each further seed in the next house

TITLE = "House 5: Five Docks"
DOCKS = ("Dock 1", "Dock 2", "Dock 3", "Dock 4", "Dock 5")
INTRO = ("The docks want 70 percent of all there is. Hardly anything may break.",)
PLAYERS = {
    "straight_to_the_cart": "The robot is driven by a script that knows where everything is. It holds each thing until it stands in the cart.",
    "let_it_fall": "The robot is driven by the script that wins, but it lets each thing fall onto the floor first, from 12 cm.",
    "one_dock": "The robot is driven by a script that brings one full cart to one dock and then goes back to the truck.",
}
TELLS = ()
CAN_BE_OFF = {"knocks_cost": "knocks and falls take nothing away"}


def house(seed: int = 0) -> House:
    return make_house(LEVEL, (FIRST + seed) % COUNT)


def perils(house: House) -> list:
    """Nothing lives here."""
    return []
