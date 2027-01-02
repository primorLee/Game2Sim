"""The public tool interface. Only the scripted baselines get simulator internals."""

from contextlib import contextmanager
from typing import Callable, NamedTuple

import mujoco as mj

from env.layout import HEIGHT, RECIPE, TABLE


class Tools(NamedTuple):
    observe: Callable
    move: Callable
    pick_place: Callable
    open_lid: Callable
    select: Callable
    press: Callable
    wait: Callable


@contextmanager
def tools(robot):
    renderer = None
    state = mj.MjData(robot.m)

    def observe(camera="overhead"):
        nonlocal renderer
        if camera not in ("overhead", "bench", "wrist"):
            raise ValueError("Unknown sensor")
        if renderer is None:
            renderer = mj.Renderer(robot.m, 360, 640)
        # Recompute the image from the state at the sensor timestamp, without
        # advancing the simulation or changing the constraint warm start.
        state.qpos[:] = robot.d.qpos
        mj.mj_forward(robot.m, state)
        renderer.update_scene(state, camera=camera)
        game = robot.game
        return dict(
            rgb=renderer.render().copy(),
            request=game.request,
            recipe=RECIPE[game.request],
            seconds=game.seconds,
            seconds_left=game.number["limit_s"] - game.seconds,
            benchmark_score=20 * game.progress,
            score=game.score,
            done=game.over,
            joints=tuple(map(float, robot.d.qpos[: robot.m.nu])),
        )

    def check_xy(x, y):
        if not (0.16 <= x <= 0.42 and -0.245 <= y <= 0.20):
            raise ValueError("Outside the task workspace")

    def move(x, y, z, gap):
        check_xy(x, y)
        if not (0.019 <= z <= 0.136 and 0.004 <= gap <= 0.069):
            raise ValueError("Invalid height or jaw gap")
        robot.aim((x, y), z, gap / 2)

    def pick_place(x, y, slot):
        check_xy(x, y)
        if type(slot) is not int or not 1 <= slot <= 4:
            raise ValueError("Expected a seat number from 1 to 4")
        robot.carry((x, y), TABLE + HEIGHT / 2 + 0.006, slot - 1)

    def wait(seconds):
        if not 0.01 <= seconds <= 180:
            raise ValueError("Wait between 0.01 and 180 seconds")
        robot.stay(seconds)

    try:
        yield Tools(
            observe,
            move,
            pick_place,
            lambda: robot.open_lid(),
            lambda p: robot.select(p),
            lambda: robot.press(),
            wait,
        )
    finally:
        if renderer is not None:
            renderer.close()
