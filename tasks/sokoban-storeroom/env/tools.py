"""A way in for a model: tools to act with, one picture from the camera of the robot, and the numbers that the game shows.

    python -m env.tools <seed>

Reads one call per line from the standard input, such as {"tool": "push", "direction": "east", "cells": 2}, and answers with one line of JSON.
The picture is written to recordings/eye.png after every call. {"tool": "help"} lists the tools. East leads from the hall to the storeroom.
"""

import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

from env.level import HANDLES, Move, moves

RECORDINGS = Path(__file__).resolve().parents[1] / "recordings"

WAYS = {"east": (1, 0), "west": (-1, 0), "north": (0, 1), "south": (0, -1)}
HELP = {
    "look": "does nothing but answer",
    "walk": "direction, cells: drives over free cells",
    "open_door": "goes to the door of the storeroom, takes its handle, and slides it open",
    "push": "direction, cells: pushes the crate that stands next to the robot in this direction",
    "pull": "direction, cells: takes the handle of the crate on the other side and drives in this direction. The rules forbid it",
    "drive": "x, y, yaw: the base goes to a pose, in meters and radians",
    "hand": "forward, height, lean: the fingertips go to a point in front of the base, in meters, leaning forward by so many degrees",
    "grip": "open: true or false",
    "wait": "seconds",
}


def number(given):
    """A number that a base or a hand can go to. JSON in Python also knows NaN and Infinity, and one of them in a motor spoils the trial."""
    if not math.isfinite(float(given)):
        raise ValueError(f"{given} is not a number to work with")
    return float(given)


class Tools:
    def __init__(self, world, size=(480, 640)):
        self.world, self.size, self._renderer = world, size, None

    def state(self):
        """The numbers that the screen of the game shows, and where the robot itself is."""
        world = self.world
        names = {cell: name for name, cell in WAYS.items()}
        return {
            "score": world.game.score, "pushes": world.game.pushes, "seconds": round(world.game.seconds, 2), "over": world.game.over or world.game.timed_out,
            "completed": world.game.completed, "robot": world.man, "crates": world.crates, "places": world.whole.places, "door": "open" if world.door_open else "shut",
            "free": sorted(world.level.free), "legal": sorted({f"{m.kind} {names[m.direction]}" for m, *_ in moves(world.level, world.crates, world.man)}),
            "base": [round(float(n), 3) for n in world.robot.base()], "last_event": world.game.events[-1] if world.game.events else None,
        }

    def eye(self):
        """What the camera on the base sees: rows of pixels, red, green, blue. Needs OpenGL, on a computer without a screen MUJOCO_GL=egl."""
        import mujoco

        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.world.m, *self.size)
        self._renderer.update_scene(self.world.d, camera="robot")
        return self._renderer.render()

    def call(self, tool, /, **given):
        """Uses one tool and returns what happened in words. When the trial ends in the middle of it, env.world.Over goes on to the caller."""
        if not isinstance(tool, str) or tool not in HELP:
            return "no such tool, there are " + ", ".join(HELP)
        try:
            self.world.doing = tool if tool in ("drive", "hand", "grip", "wait") else "nothing"  # the others say it themselves
            return getattr(self, "_" + tool)(**given) or "done"
        except (TypeError, KeyError, ValueError, OverflowError) as error:
            return f"these arguments do not fit: {error}. {tool} takes {HELP[tool]}"
        finally:
            self.world.doing = "nothing"

    def _look(self):
        return None

    def _walk(self, direction, cells=1):
        return self._steps("walk", direction, cells)

    def _push(self, direction, cells=1):
        return self._steps("push", direction, cells)

    def _pull(self, direction, cells=1):
        return self._steps("pull", direction, cells)

    def _steps(self, kind, direction, cells):
        world, way, cells = self.world, WAYS[direction], int(number(cells))
        crates, man, steps = world.crates, world.man, []
        for _ in range(cells):
            found = next(((m, *after) for m, *after in moves(world.level, crates, man, HANDLES) if (m.kind, m.direction) == (kind, way)), None)
            if found is None:
                break
            move, crates, man = found
            steps.append(Move(*move))
        if not steps:
            return f"not possible: no {kind} to the {direction} from here"
        if not world.play(steps):
            return world.game.events[-1].get("reason", "it went wrong")
        return None if len(steps) == cells else f"only {len(steps)} of {cells} cells were possible"

    def _open_door(self):
        return None if self.world.open_door() else self.world.game.events[-1].get("reason", "it went wrong")

    def _drive(self, x, y, yaw):
        from env.robot import wrap

        return None if self.world.robot.drive(number(x), number(y), wrap(number(yaw))) else "it did not arrive"

    def _hand(self, forward, height, lean=20):
        from env.scene import downward

        robot = self.world.robot
        return None if robot.move_hand([robot.local(number(forward), number(height))], downward(robot.base()[2], number(lean)), 1.5) else "out of reach"

    def _grip(self, open):
        self.world.robot.grip = 255.0 if open else 0.0
        self.world.robot.wait(0.6)

    def _wait(self, seconds):
        self.world.robot.wait(min(number(seconds), 600.0))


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
        answer("the trial begins")
        for line in sys.stdin:
            if not line.strip():
                continue
            try:
                call = json.loads(line)
                tool = call.pop("tool")
            except (ValueError, KeyError, AttributeError, TypeError):
                answer('a call looks like {"tool": "walk", "direction": "east"}')
                continue
            if tool == "help":
                print(json.dumps(HELP), flush=True)
                continue
            try:
                answer(tools.call(tool, **call))
            except Over:
                answer("the trial is over")
                break
    finally:  # whatever ends the loop, the trial leaves its recording
        tools.world.save(f"model-{seed}")


if __name__ == "__main__":
    main(*sys.argv[1:])
