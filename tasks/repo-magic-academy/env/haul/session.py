"""One game played by a model: it uses tools, and gets pictures and a few numbers back."""

from __future__ import annotations

import json
import math
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np
from PIL import Image

from haul.body import hand_yaw
from haul.briefing import briefing
from haul.deeds import Deeds, NotPossible
from haul.env import Haul
from haul.house import ROOM, SIDES
from haul.player import Stuck
from haul.skills import Skills
from haul.tools import EMBODIED, PICTURE_SIZE, SKILLS, fault, tools

PAUSED, RUNNING = "paused", "running"  # what the house does while the model thinks
MAX_CALLS = 200  # for each exit
SILENT_S = 900.0  # who asks for nothing for so long has given up
SIZES = {"head": PICTURE_SIZE, "wrist": PICTURE_SIZE}  # for Haul
ENDED = {
    "won": "won",
    "crushed": "lost: the press has hit the robot",
    "late": "lost: too late",
    "dead": "lost: the robot has no health left",
    "fell": "lost: the robot has fallen into a pit or into lava",
}


class Answer(NamedTuple):
    data: dict[str, Any]
    pictures: dict[str, np.ndarray]


class Session:
    def __init__(
        self,
        env: Haul,
        tier: str = EMBODIED,
        timing: str | None = None,
        max_calls: int | None = None,
        log: Path | None = None,
        now: Callable[[], float] = time.monotonic,
    ):
        """If nothing else is said, the house does not wait for a model that has to see for itself,
        and there are 200 calls for each exit. With `log`, every call is written to a file there,
        and the pictures beside it."""
        self.env, self.tier = env, tier
        self.timing = timing or (RUNNING if tier == EMBODIED else PAUSED)
        self.max_calls = max_calls or MAX_CALLS * len(env.house.exits)
        self.deeds = Deeds(env)
        self.skills = Skills(env) if tier == SKILLS else None
        names = (self.skills.things, self.skills.rooms, self.skills.buttons) if self.skills else ()
        self.tools = tools(tier, *map(tuple, names))
        self.calls, self.thinking_s = 0, 0.0
        self._now, self._log = now, Path(log) if log else None
        self._answered_at: float | None = None
        self._told = 0  # so many of the game's events
        self._first: Answer | None = None
        self._ended = ""
        if self._log:
            self._log.mkdir(parents=True, exist_ok=True)

    @property
    def done(self) -> bool:
        return self.outcome != "running"

    @property
    def outcome(self) -> str:
        """How it ended: won, crushed by the press, late, dead, fell, out of calls or gave up. Else
        running."""
        return self.env.game.outcome or self._ended or ("out of calls" if self.calls >= self.max_calls else "running")

    def end(self, why: str = "gave up") -> None:
        """Nobody plays on. Changes nothing if the game is over already."""
        if not self.done:
            self._ended = why

    def instructions(self) -> str:
        return briefing(self.env.house, self.tier, self.timing == PAUSED, self.max_calls)

    def start(self) -> Answer:
        """The first pictures. Whoever asks again gets the same ones, and the clock goes on."""
        if self._first is None:
            if not self.skills:
                self.deeds.tuck()  # else the arm hides the handle of the cart
            self._first = self._answer({"ok": True}, tool="start")
        return self._first

    def answered(self) -> None:
        """The model has the answer from now on. Its thinking is measured from here."""
        self._answered_at = self._now()

    def call(self, name: str, arguments: dict[str, Any] | None = None, thinking_s: float | None = None) -> Answer:
        """Use a tool. The time that the model has thought is measured, unless it is given."""
        if self.done:
            raise RuntimeError("the game is over")
        self.start()
        if thinking_s is None:
            thinking_s = 0.0 if self._answered_at is None else self._now() - self._answered_at
        game = self.env.game
        asked_at = game.time
        self.calls += 1
        self.thinking_s += thinking_s
        if self.timing == RUNNING:
            self.env.doing = "thinks"
            self.env.body.wait(min(thinking_s, game.longest_s - game.time + 0.1))
        begun_at = game.time
        self.env.doing = name.replace("_", " ")
        if game.outcome:
            result = {"ok": False, "message": "The game was over before this could be done."}
        else:
            result = self._use(name, {} if arguments is None else arguments)
        result["took_s"] = round(game.time - begun_at, 1)
        return self._answer(
            result,
            tool=name,
            arguments=arguments,
            thinking_s=round(thinking_s, 2),
            asked_at_s=round(asked_at, 2),
        )

    def summary(self) -> dict[str, Any]:
        return {
            "seed": self.env.seed,
            "tier": self.tier,
            "timing": self.timing,
            "finished": self.done,
            **self.env.game.results(),
            "outcome": self.outcome,
            "calls": self.calls,
            "thinking_s": round(self.thinking_s, 1),
            "grasps": self.env.grasps,
            "grasped": self.env.grasped,
        }

    # ---------------------------------------------------------------- one call

    def _use(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        tool = next((t for t in self.tools if t["name"] == name), None)
        if tool is None:
            return {"ok": False, "message": f"There is no tool `{name}`."}
        if problem := fault(arguments, tool["input_schema"]):
            return {"ok": False, "message": problem}
        try:
            note = getattr(self.skills or self.deeds, name)(**arguments)
        except (NotPossible, Stuck) as trouble:
            return {"ok": False, "message": str(trouble)}
        return {"ok": True, **({"message": note} if note else {})}

    def _answer(self, result: dict[str, Any], **entry) -> Answer:
        views = self.deeds.look_around()
        if self.calls >= self.max_calls and not self.env.game.outcome:
            result["message"] = f"The game ends here: all {self.max_calls} calls are used up."
        data = {**result, **self._state()}
        pictures = {name: view.picture for name, view in views.items()}
        if self._log:
            for name, picture in pictures.items():
                Image.fromarray(picture).save(self._log / f"{self.calls:03d}_{name}.jpg", quality=90)
            held = self.env.held
            truth = {
                "in_hand": None if held is None else self.env.house.valuables[held].kind.name,
                "in_cart": [self.env.house.valuables[r].kind.name for r in np.flatnonzero(self.env.game.in_cart & self.env.game.there)],
            }
            with open(self._log / "calls.jsonl", "a", encoding="utf-8") as file:
                file.write(json.dumps({"call": self.calls, **entry, "answer": data, "truth": truth}, default=float) + "\n")
        self.answered()
        return Answer(data, pictures)

    # ---------------------------------------------------------------- what the model is told

    def _state(self) -> dict[str, Any]:
        env = self.env
        x, y, turn = env.robot[:3]
        side, down = env.body.head.angles
        # What hangs in the hand pulls it down by some millimetres. To who has to see whether there is
        # anything, the answer says where the hand was sent, and that only in centimetres.
        sees = self.tier == EMBODIED
        ahead, left, up = env.body.aim().at if sees else env.body.seen_from_base(env.world.sim.robot.grip()).at
        digits = 2 if sees else 3
        state = {
            "time_s": round(env.game.time, 1),
            "robot": {
                "at": _round(x, y),
                "facing": round(math.degrees(turn)) % 360,
                "hand": {
                    "ahead": round(ahead, digits),
                    "left": round(left, digits),
                    "up": round(up, digits),
                    "turned_left_degrees": round(math.degrees(hand_yaw(env.body.aim()))),
                },
                "head": {"left_degrees": round(math.degrees(side)), "down_degrees": round(math.degrees(down))},
            },
            "display": self._display(),
            "map": self._map(),
        }
        if not sees:  # else it would tell at once whether a grasp has worked
            state["robot"]["fingers_apart_cm"] = round(max(env.fingers_apart, 0) * 100, 1)
        if self.skills:
            state["things"] = self.skills.what_is_where()
        return state

    def _display(self) -> dict[str, Any]:
        """What the game shows to its players as numbers."""
        game = self.env.game
        news, self._told = game.events[self._told :], len(game.events)
        held, number = self.env.held, game.open_exit
        shown = {
            "goal": game.goal,
            "in_the_cart": round(game.cart_worth),
            "lost_just_now": [round(e.dollars) for e in news if e.what in ("bump", "broken", "crushed")],
            "delivered": round(game.delivered),
            "platforms_done": f"{game.stages.count('done')} of {len(game.stages)}",
        }
        if self.tier != EMBODIED:  # for the same reason
            shown["in_the_hand"] = None if held is None else round(float(game.worth[held]))
        if number is not None:
            shown["on_the_platform"] = round(float(game.worth[game.on_platform(number)].sum()))
            shown["platform"] = "the press comes down" if game.stages[number] == "closing" else "at work"
        shown["health"] = round(game.health)
        if game.outcome:
            shown["game"] = ENDED[game.outcome]
        return shown

    def _map(self) -> dict[str, Any]:
        """The rooms that the robot has been in, and where it had the cart in its hand last."""
        env, house = self.env, self.env.house
        rooms = []
        for cell in sorted(env.been):
            room = house.rooms[cell]
            sides = {side: _round(*(room.middle + ROOM / 2 * np.array(SIDES[side]))) for side in room.doors}
            here = {"middle": _round(*room.middle), "doorways": [at for side, at in sides.items() if side not in room.open]}
            if room.open:
                here["open_sides"] = [at for side, at in sides.items() if side in room.open]
            if cell in house.exits:
                here["platform"] = _round(*room.middle)
            rooms.append(here)
        cart = env.cart_left
        turn = math.degrees(math.atan2(cart.turn[1, 0], cart.turn[0, 0]))
        return {
            "rooms": rooms,
            "truck": _round(*house.truck),
            "cart": {"at": _round(*cart.at[:2]), "facing": round(turn) % 360},
        }


def _round(*numbers) -> list[float]:
    return [round(float(n), 2) + 0.0 for n in numbers]
