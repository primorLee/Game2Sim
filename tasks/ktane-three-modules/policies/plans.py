"""The plans. All of them use the skills of env/robot.py, and the winning and the losing plan differ in one decision.

A plan is a function that gets the running level and returns a generator. The generator is advanced 50 times a second. What a plan knows about the bomb comes from
level.look(), which leaves out everything that is turned away or hidden. So the serial number and the batteries are unknown until the bomb has been turned.

The rules allow any order of the modules. Our plans always take the same one: all sides of the bomb, then Wires, the Button, and Memory.
"""

import itertools
import json
from pathlib import Path

from env.layout import SIDES
from env.manual import KEYS, STAGES, STRIP, button_is_held, key_of_the_digit, looks_back, right_key, wire_to_cut
from env.rules import NUMBERS


def see(level, ready, seconds=6.0):
    """Waits until what the robot sees passes the test, and returns it."""
    yield from level.robot.until(lambda: ready(level.look()), seconds)
    return level.look()


def read_sides(level):
    """Turns the bomb once around, and stops twice to read what stands on its sides."""
    found = {}
    for quarters in SIDES.values():
        yield from level.robot.turn_bomb(quarters)
        yield from level.robot.look_side()
        found |= level.look()["sides"]
    yield from level.robot.turn_bomb(4)
    found = list(found.values())
    return {"serial": next((what for kind, what in found if kind == "serial"), None), "batteries": sum(what for kind, what in found if kind == "batteries"), "lit": [what[0] for kind, what in found if kind == "indicator" and what[1]]}


def cut_through(level, target, aim=lambda: (0.0, 0.0), tries=3):
    """Cuts one wire, looks whether it parted, and cuts again if it did not. The clock runs on meanwhile. Returns how many cuts it took, or None if the wire still holds."""
    robot = level.robot
    for count in range(1, tries + 1):
        up, aside = aim()
        yield from robot.cut(target, up, aside)
        robot.doing = "checking the wire"
        yield from robot.wait(0.1)
        seen = level.look().get("wires")
        if seen is None:  # the arm hides the wires from both cameras
            yield from robot.look()
            seen = level.look()["wires"]
        if target in seen["cut"]:
            return count
    return None


def wires(level, sides):
    """Cuts the wire that the manual names."""
    robot = level.robot
    yield from robot.look()
    target = wire_to_cut(level.look()["wires"]["colors"], sides["serial"])
    yield from robot.take_cutters()
    yield from cut_through(level, target)
    yield from robot.put_cutters()


class Countdown:
    """Watches the countdown, once every `step` seconds, and knows how long a digit will stay on it. The bomb shows whole seconds only, so the watcher has to see one of them change
    to know how much of it is left. The countdown runs faster after a strike, and the manual tells how much."""

    def __init__(self, step):
        self.step, self.shown, self.since = step, None, None  # what it shows, and for how long already. None until it was seen to change

    def sees(self, seen):
        """Takes what the robot sees now. Returns a function that says for how many seconds at least a digit will still be there."""
        clock = seen.get("clock")
        if clock is None:
            self.shown = self.since = None
            return lambda digit: 0.0
        if clock != self.shown:
            self.since, self.shown = None if self.shown is None else 0.0, clock
        elif self.since is not None:
            self.since += self.step
        minutes, seconds = clock.split(":")
        whole, second = 60 * int(minutes) + int(seconds), 1 / (1.0, *(NUMBERS[name][1] for name in ("pace_1", "pace_2")))[min(seen["strikes"], 2)]

        def left(digit):
            if digit not in clock:
                return 0.0
            more = 1
            while more < 60 and whole - more > 0 and digit in f"{(whole - more) // 60}:{(whole - more) % 60:02d}":
                more += 1  # the next second shows it too, as from 4:10 to 4:09
            return more * second - (second if self.since is None else min(second, self.since + self.step))

        return left


def button(level, sides):
    from env.arms import CONTROL_S  # needs the simulator

    robot = level.robot
    for _ in range(3):
        yield from robot.look()
        seen = level.look()["button"]
        if seen["solved"]:
            return
        if button_is_held(seen["color"], seen["word"], sides["batteries"], sides["lit"]):
            watch = Countdown(CONTROL_S)

            def now():
                seen = level.look()
                left = watch.sees(seen)
                return bool(seen.get("strip")) and left(str(STRIP[seen["strip"]])) >= robot.lets_go_s
            yield from robot.hold_button(now)
        else:
            yield from robot.press_button()


def memory(level, choose, press=None):
    """Solves the five stages. `choose` gets what Memory shows and names a position."""
    robot = level.robot
    while True:
        yield from robot.look()
        seen = yield from see(level, lambda seen: seen["memory"]["solved"] or "stage" in seen["memory"])
        if seen["memory"]["solved"]:
            return
        yield from (press() if press else robot.press_key(choose(seen["memory"])))


def play(level, choose, press=None):
    yield from level.robot.arrive()
    sides = yield from read_sides(level)
    yield from wires(level, sides)
    yield from button(level, sides)
    yield from memory(level, choose, press)
    yield from level.robot.look()


def win(level):
    """Writes down the position and the label of every key of Memory it presses, and looks them up when the manual asks for them."""
    book = {}

    def choose(view):
        if view["stage"] == 1:
            book.clear()
        position = right_key(view, book)
        book[view["stage"]] = (position, view["labels"][position - 1])
        return position

    return play(level, choose)


def lose(level):
    """The same manual and the same hands, but no notes. Where the manual asks for an earlier key, it takes the key with the digit that the display shows now."""
    return play(level, lambda view: key_of_the_digit(view) if looks_back(view) else right_key(view, {}))


def no_memory(level):
    """Follows the manual, and has the best habit for a player without memory that luck.py has found: a key for each stage, display, and order of the labels. It wins now and then."""
    habit = json.loads((Path(__file__).resolve().parent / "no_memory.json").read_text(encoding="utf-8"))["positions"]
    orders = list(itertools.permutations(range(1, KEYS + 1)))

    def choose(view):
        if view["stage"] == 1:
            return right_key(view, {})
        return int(habit[str(view["stage"])][(view["display"] - 1) * len(orders) + orders.index(tuple(view["labels"]))])

    return play(level, choose)


def all_keys(level):
    """The shortcut: lays the open fingers across all four keys of Memory and pushes them down together. It needs no manual and no memory."""
    return play(level, None, press=level.robot.press_all_keys)


def nothing(level):
    """The robot stands still. It also shows how to connect a policy."""
    while True:
        yield
