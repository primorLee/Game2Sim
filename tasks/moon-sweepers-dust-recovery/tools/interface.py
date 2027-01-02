"""Restricted camera-and-tools interface for an external model.

The model gets a wrist camera picture and the HUD numbers a player can see, and acts through a few
bounded tools. It never sees the seed, exact object coordinates, or internal rule switches.

    from tools.interface import Session
    with Session(seed=0) as session:
        seen = session.observe()
        seen = session.act("servo_to", x=0.50, y=-0.20, z=0.95, seconds=0.6)
        seen = session.act("grip", opening=0.0, seconds=0.5)
        seen = session.act("wait", seconds=0.2)
"""

from env import world as W
from env.rules import Game
from env.trial import Episode

CALL_LIMIT = 400


class Session:
    def __init__(self, seed=0, rules_off=(), width=400, height=225):
        self.width = int(width)
        self.height = int(height)
        self.world = W.World(int(seed))
        self.world.reset()
        self.game = Game(int(seed), off=tuple(rules_off))
        self.episode = Episode(self.world, self.game, int(seed), observer=None)
        self.calls = 0
        self._renderer = None
        self._closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None
        self._closed = True

    def _render_obs(self):
        import capture

        if self._renderer is None:
            self._renderer = capture.RenderScene(high_fidelity=True)
        frame = self.episode.build_frame()
        rgb = self._renderer.render("wrist", self.width, self.height, frame, layout=self.episode.layout)
        lines = [
            f"t={self.game.seconds:.2f}s rem={max(0.0, 180.0 - self.game.seconds):.1f}s",
            f"accepted={len(self.game.accepted)}/5 recovered={self.game.source_score:.1f}g",
            f"sealed={self.game.sealed} completed={self.game.completed}",
        ]
        image = capture.annotate(rgb, lines, wrist_np=None, font_size=14 if self.width >= 400 else 11, hud=True)
        import numpy as np

        return np.asarray(image, dtype="uint8"), self._renderer.high

    def observe(self):
        rgb, high = self._render_obs()
        return {
            "rgb": rgb,
            "elapsed_s": round(float(self.game.seconds), 3),
            "remaining_s": round(max(0.0, 180.0 - float(self.game.seconds)), 3),
            "accepted": len(self.game.accepted),
            "recovered_g": round(float(self.game.source_score), 3),
            "sealed": bool(self.game.sealed),
            "completed": bool(self.game.completed),
            "timed_out": bool(self.game.timed_out),
            "high_fidelity": bool(high),
        }

    def act(self, tool, **kwargs):
        if self.calls >= CALL_LIMIT:
            raise RuntimeError("call_limit")
        if self.game.over:
            return dict(self.observe(), call_limit=False)
        if tool == "observe":
            return self.observe()
        import numpy as np
        from env import arm as skills

        if tool == "servo_to":
            for key in ("x", "y", "z", "seconds"):
                if key not in kwargs:
                    raise ValueError(f"servo_to needs {key}")
            target, seconds = W.validate_servo_target((kwargs["x"], kwargs["y"], kwargs["z"]), kwargs["seconds"])
            self.calls += 1
            self.episode.action = "servo_to"
            start = self.episode.arm.tcp_pos().copy()
            end = np.array(target, dtype=float)
            steps = max(1, int(round(seconds / 0.01)))
            for k in range(steps):
                if self.game.over:
                    break
                frac = (k + 1) / steps
                self.episode.arm.solve_and_step(start + (end - start) * frac, skills.DOWN_ROT)
            return self.observe()
        if tool == "grip":
            for key in ("opening", "seconds"):
                if key not in kwargs:
                    raise ValueError(f"grip needs {key}")
            opening, seconds = W.validate_grip(kwargs["opening"], kwargs["seconds"])
            self.calls += 1
            self.episode.action = "grip"
            arm = self.episode.arm
            before = arm.grip_cmd
            steps = max(1, int(round(seconds / 0.01)))
            for k in range(steps):
                if self.game.over:
                    break
                arm.set_grip_target(before + (opening - before) * (k + 1) / steps)
                arm.solve_and_step()
            arm.set_grip_target(opening)
            return self.observe()
        if tool == "wait":
            if "seconds" not in kwargs:
                raise ValueError("wait needs seconds")
            seconds = W.validate_wait(kwargs["seconds"])
            self.calls += 1
            self.episode.action = "wait"
            steps = max(0, int(round(seconds / 0.01)))
            for _ in range(steps):
                if self.game.over:
                    break
                self.episode.arm.solve_and_step()
            return self.observe()
        raise ValueError(f"unknown tool {tool}; use servo_to, grip, wait or observe")
