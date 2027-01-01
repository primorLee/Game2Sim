"""Whole skills for models that only have to plan. They are those of the scripted player, which
knows where everything is, one at a time."""

from __future__ import annotations

import numpy as np

from haul.deeds import NotPossible
from haul.env import Haul
from haul.player import CAREFUL, Player, Stuck


def _named(names: list[str]) -> list[str]:
    """The same names with numbers behind those that come more than once."""
    seen: dict[str, int] = {}
    found = []
    for name in names:
        seen[name] = seen.get(name, 0) + 1
        found.append(name if names.count(name) == 1 else f"{name} {seen[name]}")
    return found


class Skills:
    def __init__(self, env: Haul):
        self.env = env
        self.player = Player(env, CAREFUL, tell=self._hear)
        self._heard = ""  # what the player has said last
        house = env.house
        self.things = _named([v.kind.name for v in house.valuables])
        self.rooms = dict(zip(_named([room.kind for room in house.rooms.values()]), house.rooms))
        exits = len(house.exits)
        self.buttons = _named(["platform button"] * exits) + ["truck button"]

    def what_is_where(self) -> list[dict]:
        env, names = self.env, {cell: name for name, cell in self.rooms.items()}
        found = []
        for row in np.flatnonzero(env.game.there):
            if env.held == row:
                place = "in the hand"
            elif env.game.in_cart[row]:
                place = "in the cart"
            else:
                place = names.get(env.house.room_at(env.thing(row).at), "lost")
            found.append({"thing": self.things[row], "worth": round(float(env.game.worth[row])), "place": place})
        return found

    def _hear(self, text: str) -> None:
        self._heard = text.split("] ", 1)[-1]

    def _why(self) -> str:
        """The reason for a failure, if the player has given one."""
        told = self._heard.startswith(("finds", "has", "drops", "could", "stops"))
        return f" The robot {self._heard}." if told else ""

    # ---------------------------------------------------------------- the tools

    def take_cart(self) -> None:
        self._needs_empty_hand()
        self.player.take_cart()

    def push_cart(self, room: str) -> None:
        player, cell = self.player, self.rooms[room]
        self._needs_the_cart()
        if cell in self.env.house.exits:
            player.push_onto_platform(self.env.house.exits.index(cell))
        elif cell == self.env.cell:
            player._push(cell, 0.0)
        else:
            player.push_to(cell)

    def leave_cart(self) -> None:
        self._needs_the_cart()
        self.player.let_go()

    def fetch(self, thing: str) -> None:
        self._needs_empty_hand()
        row = self.things.index(thing)
        if not self.env.game.there[row]:
            raise NotPossible(f"The {thing} is gone.")
        if not self.player.fetch(row):
            raise Stuck(f"The {thing} is not in the hand.{self._why()}")

    def stow(self) -> None:
        row = self._needs_a_thing()
        if not self.player.stow(row):
            raise Stuck(f"The {self.things[row]} did not get into the cart.{self._why()}")

    def put_down(self) -> None:
        self._needs_a_thing()
        self.player.drop()

    def press_button(self, button: str) -> None:
        self._needs_empty_hand()
        self.player.press(self.buttons.index(button))

    def wait(self, seconds: float) -> None:
        self.player.body.wait(seconds)

    def _holds_cart(self) -> bool:
        """The cart can have slipped out of the hand."""
        self.player.has_cart = self.env.holds_cart
        return self.player.has_cart

    def _needs_the_cart(self) -> None:
        if not self._holds_cart():
            raise NotPossible("The hand does not hold the cart.")

    def _needs_a_thing(self) -> int:
        if self._holds_cart():
            raise NotPossible("The hand holds the cart.")
        if self.env.held is None:
            raise NotPossible("The hand is empty.")
        return self.env.held

    def _needs_empty_hand(self) -> None:
        if self._holds_cart():
            raise NotPossible("The hand holds the cart.")
        if self.env.held is not None:
            raise NotPossible(f"The hand holds the {self.things[self.env.held]}.")
