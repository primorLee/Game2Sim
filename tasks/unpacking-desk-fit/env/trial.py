"""Game2Sim entry point and a step-by-step interface for camera policies."""

import pybullet as p

from env.detect import read
from env.layout import NAMES, describe
from env.rules import Puzzle
from env.world import Desk
from policies import plans


class Session:
    def __init__(self, seed, rules_off=(), observe=None):
        self.world = Desk(seed)
        self.game = Puzzle(NAMES, rules_off)
        self.observe = observe

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.world.close()

    def picture(self, width=384, height=216, wrist=False):
        from importlib.util import find_spec

        if find_spec("moderngl") and find_spec("PIL"):
            from view.scene import picture

            return picture(self.world, width, height, "wrist" if wrist else "desk")
        b = self.world.b
        if wrist:
            x, y, z = b.getLinkState(self.world.robot, 2)[0]
            eye, focus, fov = (x + 0.075, y - 0.265, z + 0.115), (x, y, z - 0.09), 60
        else:
            eye, focus, fov = (0, -1.1, 1.9), (0, 0.012, 0), 34
        return b.getCameraImage(
            width,
            height,
            b.computeViewMatrix(eye, focus, (0, 0, 1)),
            b.computeProjectionMatrixFOV(fov, width / height, 0.02, 6),
            renderer=p.ER_TINY_RENDERER,
        )[2]

    def observation(self):
        return {
            "desk": self.picture(),
            "wrist": self.picture(wrist=True),
            "placed": len(self.game.valid),
            "outcome": self.game.outcome,
        }

    def act(self, tool, *args):
        self.advance(tool, *args)
        return self.observation()

    def advance(self, tool, *args):
        game, world = self.game, self.world
        if game.outcome != "playing":
            raise RuntimeError("This round is over")
        if tool == "submit":
            game.finish(submit=True)
            if self.observe:
                self.observe(self)
            return
        if tool == "open":
            # Position the finger pads behind the handle, push toward the front stop, lift clear.
            for primitive in [
                ("lift",),
                ("travel", 0, -0.122),
                ("engage",),
                ("travel", 0, -0.572),
                ("lift",),
            ]:
                if game.outcome == "playing":
                    self.advance(*primitive)
            return
        ticks = world.action(tool, *args)
        game.event(tool, args=list(args))
        for _ in range(ticks):
            world.b.stepSimulation()
            game.tick += 1
            if not game.opened and world.cover_position() > 0.38:
                game.opened = True
                game.event("opened", stroke_m=round(world.cover_position(), 5))
            game.evaluate({name: read(world, body) for name, body in world.items.items()})
            game.finish()
            if self.observe:
                self.observe(self)
            if game.outcome != "playing":
                break

    def result(self):
        game = self.game
        return {
            "start": self.world.scene,
            "completed": game.outcome == "complete",
            "timed_out": game.outcome == "administrative_timeout",
            "seconds": game.seconds,
            "source_score": int(game.outcome == "complete"),
            "benchmark_score": 100 * len(game.valid) / len(NAMES),
            "events": game.events,
        }


def run(plan, seed, rules_off=(), *, observe=None):
    with Session(seed, rules_off, observe) as env:
        if observe:
            observe(env)
        policy = plan if callable(plan) else getattr(plans, plan)
        for action in policy(env.world.scene):
            env.advance(*action)
            if env.game.outcome != "playing":
                break
        if env.game.outcome == "playing":
            env.advance("submit")
        return env.result()
