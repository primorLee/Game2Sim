"""Entry points for the Game2Sim runner, layout scan and RGB policy interface."""

from env.layout import PARTS, layout
from env.layout import describe as describe
from env.rules import Game


def build(seed, plan="interactive", rules_off=(), record=True):
    import mujoco as mj

    from env.arm import Arm
    from env.detect import Detector
    from env.physics import model
    from env.record import Recorder

    class Station(Arm):
        def __init__(self):
            self.seed = seed
            self.loose, self.bus = layout(seed)
            self.game = Game(self.bus, rules_off)
            super().__init__(model(seed), self.loose[0])
            self.detector = Detector(self.m)
            self.frames = 0
            self.active = set(range(6))
            self.free_joints = [
                self.m.jnt_qposadr[self.m.body(part).jntadr[0]] for part in PARTS
            ]
            self.blank_samples = 0
            self.held = ""
            self.start = dict(initial=self.d.qpos.round(6).tolist(), bus=self.bus)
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
                connected, isolated = self.detector.controls.engaged
                deployed = (
                    min(self.d.joint(j).qpos[0] for j in ("tilt0", "tilt1")) >= 0.48
                )
                self.game.tick(self.d.time, *inputs, connected and deployed, isolated)
            if self.rec and self.frames % 25 == 0:
                self.rec.sample(self, action)

    return Station()


def run(plan, seed, rules_off=()):
    from policies import plans

    robot = build(seed, plan, rules_off)
    game = robot.game
    try:
        getattr(plans, plan)(robot)
        if not game.over:
            game.finish("plan ended before test")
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
