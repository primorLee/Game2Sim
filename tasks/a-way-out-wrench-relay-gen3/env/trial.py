"""Paired control loop and Game2Sim adapter."""

from env.layout import PITCH, free_cell, layout
from env.layout import describe as describe
from env.rules import Game


def build(seed, plan="interactive", rules_off=(), record=True):
    import mujoco as mj

    from env.arm import Pair
    from env.detect import Detector
    from env.physics import model
    from env.record import Recorder

    class Relay(Pair):
        def __init__(self):
            self.sign, self.pickup, self.tray = layout(seed)
            self.seed = seed
            self.free = free_cell(seed)
            self.game = Game(rules_off, self.sign == self.free)
            super().__init__(model(seed), self.pickup)
            self.detector = Detector(self.m, self.sign, self.tray)
            self.held = ""
            self.last = ""
            self.run_length = 0
            self.frames = 0
            self.start = dict(
                initial=self.d.qpos.round(6).tolist(),
                vent=self.sign,
                tray=self.tray,
                free=self.free,
            )
            self.rec = Recorder(plan, seed, rules_off, self) if record else None
            if self.rec:
                self.rec.sample(self, "reset")

        def delivery_offset(self):
            # An empty gripper has no carried-object drift to correct.
            if self.held != "B":
                return 0.0, 0.0
            x, y = self.d.xpos[self.detector.idx, :2]
            return tuple(
                max(-0.032, min(0.032, target - actual))
                for target, actual in zip(self.tray, (x, y + 2 * PITCH))
            )

        def after_step(self, action):
            self.frames += 1
            if self.frames % 5 == 0:
                mj.mj_fwdPosition(self.m, self.d)
                inputs = self.detector.sample(self.d)
                sensed = self.detector.held
                self.run_length = self.run_length + 1 if sensed == self.last else 1
                self.last = sensed
                if self.run_length >= 3 and sensed != self.held:
                    self.held = sensed
                    self.game.seconds = round(self.d.time, 6)
                    self.game.happen("grip_change", holders=sensed)
                self.game.tick(self.d.time, **inputs)
            if self.rec and self.frames % 25 == 0:
                self.rec.sample(self, action)

    return Relay()


def run(plan, seed, rules_off=()):
    from policies import plans

    arm = build(seed, plan, rules_off)
    game = arm.game
    try:
        getattr(plans, plan)(arm)
        if not game.over:
            game.seconds = round(arm.d.time, 6)
            game.finish("plan ended without delivery")
    finally:
        arm.rec.save(arm)
    return dict(
        completed=game.completed,
        timed_out=game.timed_out,
        seconds=game.seconds,
        source_score=int(game.completed),
        benchmark_score=round(game.score * 100 / 12, 2),
        start=arm.start,
        events=game.events,
        notes=game.reason,
    )
