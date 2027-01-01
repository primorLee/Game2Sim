"""A round can be played interactively or through the repository's paired runner."""

from env.layout import describe, layout  # noqa: F401
from env.rules import Game
from policies import plans


class Session:
    def __init__(self, seed, rules_off=(), observe=None):
        from env.detect import Station

        self.scene = layout(seed)
        self.game = Game(self.scene, rules_off)
        self.world = Station(self.scene)
        self.observe = observe
        self.action = ("reset",)
        if observe:
            try:
                observe(self)
            except BaseException:
                self.world.close()
                raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.world.close()

    def picture(self, width=384, height=216, view="station"):
        from view.scene import picture

        return picture(self.world, self.game, width, height, view)

    def observation(self):
        return {
            "main": self.picture(1280, 720),
            "wrist": self.picture(640, 360, view="wrist"),
            "display": self.game.display(),
            "outcome": self.game.outcome,
        }

    def act(self, tool, *args):
        self.advance(tool, *args)
        return self.observation()

    def advance(self, tool, *args):
        g = self.game
        if g.outcome != "playing":
            raise RuntimeError("This round is over")
        self.action = (tool, *args)
        if tool == "submit":
            if args:
                raise ValueError("No arguments for submit")
            g.end("incomplete")
            if self.observe:
                self.observe(self)
            return
        step = self.world.action(tool, *args)
        g.event(tool, command=list(args))
        for _ in step:
            self.world.b.stepSimulation()
            g.tick += 1
            self.world.evaluate(g)
            if g.tick >= g.limit and g.outcome == "playing":
                g.end("administrative_timeout")
            if self.observe:
                self.observe(self)
            if g.outcome != "playing":
                break

    def result(self):
        g = self.game
        return {
            "completed": g.outcome == "complete",
            "timed_out": g.outcome == "administrative_timeout",
            "start": self.scene,
            "events": g.events,
            "seconds": g.seconds,
            "source_score": g.source_score(),
            "benchmark_score": g.progress(),
        }


def run(plan, seed, rules_off=(), *, observe=None):
    with Session(seed, rules_off, observe) as session:
        policy = plan if callable(plan) else getattr(plans, plan)
        for action in policy(session.scene):
            session.advance(*action)
            if session.game.outcome != "playing":
                break
        if session.game.outcome == "playing":
            session.advance("submit")
        return session.result()
