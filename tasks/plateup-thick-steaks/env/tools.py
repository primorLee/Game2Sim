"""A way in for a model: tools to act with, one picture from the camera of the robot, and what the game shows.

    python -m env.tools <seed>

Reads one call per line from the standard input, such as {"tool": "cook", "steak": 0}, and answers with one line of JSON. The picture is
written to recordings/eye.png after every call. {"tool": "help"} lists the tools. The clock of the game runs only while a tool works.
"""

import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

RECORDINGS = Path(__file__).resolve().parents[1] / "recordings"
LONGEST_WAIT_S = 600.0
GOAL = ("Every guest gets a steak that is done as ordered, before a table runs out of patience. If one table does, the round is lost. A table pays "
        "5 coins for each steak once all its guests have theirs, and nothing more for speed")
ANSWERS = ("steaks tells how far each of the four steaks is cooked: raw, rare, medium, well done, and in the end burnt, which nobody orders. Steaks cook on while a tool works, "
           "and a steak that leaves its hob stays as far as it is. on_hobs, in_dishes, and eaten list steaks by their number, and free_hobs counts the hobs without a steak. "
           "There are four dishes, 0 to 3. clean_dishes lists those that plate can take, and it takes one of them by itself. dirty_dishes lists those that stand dirty in the sink, and "
           "nobody eats from them. A dish from which a guest has eaten is in neither list and is not used again. The phases of a table are thinking, order, food, delivery, and done. "
           "patience falls from 1 to 0, with a clock of its own in each phase: order until you take the order, food until the first dish is on the table, delivery until the last one "
           "is. In these three the round is lost at 0. In thinking nothing is lost, and the table is then ready to order. In done it is null")
HELP = {
    "look": "does nothing but answer",
    "take_order": "table: goes to a table and presses its button. It works once the phase of the table is order",
    "cook": "steak: takes a steak from the counter, or out of its dish, and lays it on a free hob. If the dish stands on a table, it first comes back to the counter",
    "plate": "steak: takes a steak from a hob or from the counter and lays it into one of the clean dishes",
    "wash": "dish: takes the brush, scrubs a dirty dish in the sink until it is clean, and puts the brush back",
    "serve": "steak, table: carries the dish with this steak to the next guest of a table. It can also take a dish that no guest wanted to another guest",
    "take_back": "steak: carries the dish with this steak from a table back to its place on the counter",
    "wait": f"seconds: stands still, {LONGEST_WAIT_S:.0f} at most. It does not stop early when something happens",
    "drive": "x, y, yaw: the base goes to a pose, in meters and radians. It starts at 0, 0, 0 and looks along x to the counter. The tables are on the other side, at yaw 3.14. y leads to the left of a robot at yaw 0",
    "hand": "forward, height, lean: the fingertips go to a point in front of the middle of the base, in meters, leaning forward by so many degrees, 40 if not given. The counter and the tables are 0.75 high",
    "grip": "open: true or false",
}


class Refused(Exception):
    """What a player would see at once: this cannot be done now."""


def number(given):
    """A number that a base or a hand can go to. JSON in Python also knows NaN and Infinity, and one of them in a motor spoils the trial."""
    if isinstance(given, bool) or not math.isfinite(float(given)):
        raise ValueError(f"{given} is not a number to work with")
    return float(given)


def one_of(given, count, what):
    if type(given) is not int or not 0 <= given < count:
        raise ValueError(f"there is no {what} {given}, they count from 0 to {count - 1}")
    return given


class Tools:
    def __init__(self, world, size=(480, 640)):
        self.world, self.size, self._renderer = world, size, None
        self._told = 0  # events that an answer has already named
        self._astray = False  # the hand may be anywhere, so the next skill draws it in first

    def state(self):
        """What the screen of the game shows, and where the robot itself is. Nothing here tells an order that nobody has taken, or where a thing lies."""
        world, game = self.world, self.world.game
        x, y, yaw = world.robot.base()
        tip = world.d.site_xpos[world.robot.site]
        happened, self._told = game.events[self._told:], len(game.events)
        tables = [world.seen(table) for table in range(world.tables)]
        return {
            "seconds": round(game.seconds, 2), "score": game.score, "over": game.over or game.timed_out, "completed": game.completed,
            "tables": [{**seen, "patience": None if seen["phase"] == "done" else round(seen["patience"], 3)} for seen in tables],
            "steaks": [world.done(steak) for steak in range(len(world.level.steaks))], "on_hobs": list(world.on_hob), "free_hobs": world.hobs - len(world.on_hob),
            "clean_dishes": world.clean_dishes(), "dirty_dishes": world.dirty,
            "in_dishes": sorted(set(world.plated) - game.eaten), "eaten": sorted(game.eaten),
            "base": [round(float(n), 2) for n in (x, y, math.remainder(yaw, 2 * math.pi))],
            "hand": [round(float((tip[0] - x) * math.cos(yaw) + (tip[1] - y) * math.sin(yaw)), 2), round(float(tip[2]), 2)],
            "happened": happened,
        }

    def eye(self):
        """What the camera on the mast sees: rows of pixels, red, green, blue. Needs OpenGL, on a computer without a screen MUJOCO_GL=egl."""
        import mujoco

        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.world.m, *self.size)
        self._renderer.update_scene(self.world.d, camera="robot")
        return self._renderer.render()

    def call(self, tool, /, **given):
        """Uses one tool and returns what happened in words. When the trial ends in the middle of it, env.world.Over goes on to the caller."""
        from env.world import Stuck

        if not isinstance(tool, str) or tool not in HELP:
            return "no such tool, there are " + ", ".join(HELP)
        try:
            return getattr(self, "_" + tool)(**given) or "done"
        except Refused as reason:
            return f"not possible: {reason}"
        except Stuck:  # its reason names what only the simulator knows, such as whether the grip holds
            self._astray = True
            return "it did not work, look at the picture"
        except (TypeError, ValueError, OverflowError) as error:
            return f"these arguments do not fit: {error}. {tool} takes {HELP[tool]}"
        finally:
            self.world.doing = "nothing"

    def _skill(self, name, *given):
        if self._astray:
            self.world.draw_in()
            self._astray = False
        getattr(self.world, name)(*given)

    def _steak(self, steak):
        one_of(steak, len(self.world.level.steaks), "steak")
        if steak in self.world.game.eaten:
            raise Refused(f"a guest has steak {steak}")
        return steak

    def _look(self):
        return None

    def _take_order(self, table):
        phase = self.world.seen(one_of(table, self.world.tables, "table"))["phase"]
        if phase != "order":
            raise Refused(f"table {table} does not want to order now, its phase is {phase}")
        self._skill("take_order", table)

    def _cook(self, steak):
        if self._steak(steak) in self.world.on_hob:
            raise Refused(f"steak {steak} is on a hob already")
        if len(self.world.on_hob) >= self.world.hobs:
            raise Refused("no hob is free")
        self._skill("cook", steak)

    def _plate(self, steak):
        if self._steak(steak) in self.world.plated:
            raise Refused(f"steak {steak} is in a dish already")
        if self.world.clean_dish() is None:
            raise Refused("no clean dish is on the counter")
        self._skill("plate", steak)

    def _wash(self, dish):
        if one_of(dish, len(self.world.level.dishes), "dish") in self.world.game.used:
            raise Refused(f"a guest has eaten from dish {dish}, and it is not needed again")
        if dish not in self.world.dirty:
            raise Refused(f"dish {dish} is clean")
        if not self.world.in_sink(dish):
            raise Refused(f"dish {dish} is not in the sink")
        if not self.world.empty(dish):
            raise Refused(f"a steak lies in dish {dish}")
        self._skill("wash", dish)

    def _serve(self, steak, table):
        one_of(table, self.world.tables, "table")
        if self._steak(steak) not in self.world.plated:
            raise Refused(f"steak {steak} is in no dish")
        if self.world.free_seat(table, self.world.plated[steak]) is None:
            raise Refused(f"a dish stands in front of each guest of table {table}")
        self._skill("serve", steak, table)

    def _take_back(self, steak):
        if self._steak(steak) not in self.world.plated:
            raise Refused(f"steak {steak} is in no dish")
        self._skill("take_back", steak)

    def _wait(self, seconds):
        self.world.wait(min(number(seconds), LONGEST_WAIT_S))

    def _drive(self, x, y, yaw):
        from env.look import EAST, NORTH, SOUTH, WEST
        from env.robot import wrap

        x, y, yaw = number(x), number(y), wrap(number(yaw))
        if not (WEST < x < EAST and SOUTH < y < NORTH):
            raise Refused("this is outside the room")
        self._by_hand("drive")
        return None if self.world.robot.drive(x, y, yaw) else "it did not arrive"

    def _hand(self, forward, height, lean=None):
        from env.arm import LEAN
        from env.robot import downward

        robot = self.world.robot
        point, turned = robot.local(number(forward), number(height)), downward(robot.base()[2], LEAN if lean is None else number(lean))
        self._by_hand("hand")
        return None if robot.move_hand([point], turned, 1.5) else "out of reach"

    def _grip(self, open):
        if not isinstance(open, bool):
            raise ValueError(f"{open} is neither true nor false")
        self._by_hand("grip")
        self.world.robot.grip = 0.0 if open else 255.0
        self.world.robot.wait(0.3)
        while self.world.robot.gripping:
            self.world.robot.tick()
        self.world.robot.wait(0.3)

    def _by_hand(self, doing):
        self.world.doing, self._astray = doing, True


def write_png(path, pixels):
    high, wide, _ = pixels.shape
    rows = b"".join(b"\0" + row.tobytes() for row in pixels)
    parts = ((b"IHDR", struct.pack(">IIBBBBB", wide, high, 8, 2, 0, 0, 0)), (b"IDAT", zlib.compress(rows)), (b"IEND", b""))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + b"".join(struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data)) for name, data in parts))


def main(seed):
    if sys.platform == "linux":
        os.environ.setdefault("MUJOCO_GL", "egl")
    from env.trial import LONGEST_S
    from env.world import Over, World

    tools = Tools(World(int(seed), longest_s=LONGEST_S))
    picture = RECORDINGS / "eye.png"
    picture.parent.mkdir(exist_ok=True)

    def answer(said):
        write_png(picture, tools.eye())
        print(json.dumps({"said": said, "picture": str(picture), **tools.state()}), flush=True)

    try:
        answer("two tables of two guests sit down")
        for line in sys.stdin.buffer:  # bytes, so that a broken character is a bad call and not the end
            if not line.strip():
                continue
            try:
                call = json.loads(line)
                tool = call.pop("tool")
            except (ValueError, KeyError, AttributeError, TypeError, RecursionError):
                answer('a call looks like {"tool": "cook", "steak": 0}')
                continue
            if tool == "help":
                print(json.dumps({"goal": GOAL, "answers": ANSWERS, "tools": HELP}), flush=True)
                continue
            try:
                answer(tools.call(tool, **call))
            except Over:
                answer("the round is over")
                break
    finally:  # whatever ends the loop, the round leaves its recording
        tools.world.save(f"model-{seed}")


if __name__ == "__main__":
    main(*sys.argv[1:])
