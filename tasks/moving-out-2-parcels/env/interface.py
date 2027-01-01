"""CPU camera and an action interface for external policies."""

import math

import pybullet as p

from env.rules import DEADLINE_S
from env.trial import Episode


def camera(world, width=320, height=200, overhead=False):
    from importlib.util import find_spec

    if find_spec("moderngl") and find_spec("PIL"):
        from view.scene import picture

        return picture(world, width, height, "overview" if overhead else "ego")
    b = world.b
    if overhead:
        view = b.computeViewMatrix((0.57, -2.35, 3.65), (0.57, 0.32, 0), (0, 0, 1))
        fov = 46
    else:
        position, _ = b.getBasePositionAndOrientation(world.robot)
        x, y, _ = position
        view = b.computeViewMatrix((x + 0.20, y - 0.28, 0.71), (x + 0.67, y, 0.11), (0, 0, 1))
        fov = 70
    projection = b.computeProjectionMatrixFOV(fov, width / height, 0.035, 20)
    return b.getCameraImage(width, height, view, projection, renderer=p.ER_TINY_RENDERER)[2]


class Session(Episode):
    """The policy receives an egocentric RGB(A) image and scoreboard only."""

    def observe(self):
        return {
            "rgba": camera(self.world),
            "score": len(self.game.delivered),
            "remaining_seconds": max(0.0, DEADLINE_S - self.game.seconds),
            "completed": self.game.completed,
            "timed_out": self.game.timed_out,
        }

    def act(self, tool, *, dx=0.0, dy=0.0):
        if self.game.over:
            raise RuntimeError("The episode has ended")
        world = self.world
        if tool == "drive":
            if not math.isfinite(dx) or not math.isfinite(dy) or math.hypot(dx, dy) > 0.5:
                raise ValueError("drive requires a finite displacement of at most 0.5 m")
            x, y = world.goal
            target = (x + dx, y + dy)
            if not (-2.4 <= target[0] <= 1.9 and -1.9 <= target[1] <= 1.9):
                raise ValueError("drive target is outside the warehouse")
            moves = world.drive(*target)
        elif tool == "grasp":
            moves = world.grip()
        elif tool == "place":
            moves = world.release()
        elif tool == "wait":
            moves = world.wait(0.5)
        else:
            raise ValueError("Unknown tool")
        self.game.event(tool, **({"dx": dx, "dy": dy} if tool == "drive" else {}))
        for _ in moves:
            self.step()
            if self.game.over:
                break
        return self.observe()
