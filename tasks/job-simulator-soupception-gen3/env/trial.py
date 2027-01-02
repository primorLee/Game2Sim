"""Simulator integration for the Game2Sim runner and external policy interface."""

from env.layout import PARTS, TAP, layout
from env.layout import describe as describe
from env.rules import Game


def build(seed, plan="interactive", rules_off=(), record=True):
    import mujoco as mj

    from env.arm import Arm
    from env.detect import Detector
    from env.physics import model, transform
    from env.record import Recorder

    class Kitchen(Arm):
        def __init__(self):
            self.seed = seed
            self.loose, self.plate = layout(seed)
            self.game = Game(rules_off)
            super().__init__(model(seed), TAP)
            self.detector = Detector(self.m)
            self.frames = 0
            self.active = set(range(3))
            self.free_joints = [
                self.m.jnt_qposadr[self.m.body(part).jntadr[0]] for part in PARTS
            ]
            self.blank_samples = 0
            self.held = ""
            self.start = dict(initial=self.d.qpos.round(6).tolist(), plate=self.plate)
            self.rec = Recorder(plan, seed, rules_off, self) if record else None
            if self.rec:
                self.rec.sample(self, "reset")

        def after_step(self, action):
            self.frames += 1
            if self.frames % 5 == 0:
                mj.mj_fwdPosition(self.m, self.d)
                for i in self.active:
                    if self.d.qpos[self.free_joints[i] + 2] < -0.05:
                        self.game.seconds = round(self.d.time, 6)
                        self.game.happen("part_lost", part=PARTS[i])
                        self.game.finish("part fell off counter")
                        return
                inputs = self.detector.sample(self.d)
                self.blank_samples = 0 if self.detector.held else self.blank_samples + 1
                if self.detector.held != self.held and (
                    self.detector.held or self.blank_samples >= 3
                ):
                    self.game.seconds = round(self.d.time, 6)
                    self.held = self.detector.held
                    self.game.happen("grip_change", object=self.held)
                swap = self.game.tick(
                    self.d.time,
                    *inputs[:-1],
                    *self.detector.controls.engaged,
                    tap=inputs[-1],
                )
                if swap:
                    transform(self.d, *swap)
                    self.active.difference_update(swap[0])
                    self.active.add(swap[1])
                    mj.mj_fwdPosition(self.m, self.d)
            if self.rec and self.frames % 25 == 0:
                self.rec.sample(self, action)

    return Kitchen()


def run(plan, seed, rules_off=()):
    from policies import plans

    robot = build(seed, plan, rules_off)
    game = robot.game
    try:
        getattr(plans, plan)(robot)
        if not game.over:
            # A returned policy can end between the detector samples at 100 Hz.
            game.seconds = round(robot.d.time, 6)
            game.finish(
                "pot dry at handoff" if not game.water else "no nested soup at handoff"
            )
    finally:
        robot.rec.save(robot)
    return dict(
        completed=game.completed,
        timed_out=game.timed_out,
        seconds=game.seconds,
        source_score=int(game.completed),
        benchmark_score=game.score * 10,
        start=robot.start,
        events=game.events,
        notes=game.reason,
    )
