"""Trial runner and model-facing Session interface for DREDGE cargo hold."""

from typing import Iterable

from env.layout import make_layout, validate_layout
from policies import plans

LONGEST_S = 420.0


def describe(seed: int) -> dict:
    return validate_layout(make_layout(seed))


def run(plan, seed: int, rules_off: Iterable[str] = (), recorder=None) -> dict:
    from env.world import HarborWorld, WRIST_BASE_Z

    world = HarborWorld(seed=seed, rules_off=rules_off, recorder=recorder)
    try:
        start = world.start_state()
        moves = (plan if callable(plan) else getattr(plans, plan))(world)
        finished = False
        while not world.game.over and world.game.seconds < LONGEST_S:
            if not finished:
                try:
                    next(moves)
                except StopIteration:
                    finished = True
            if finished and not world.game.over:
                world.active_action = "idle"
                cur = world.ctrl_cmd
                world.step_ctrl(cur[0], cur[1], cur[2], cur[3] + WRIST_BASE_Z, cur[4], cur[5])
        notes = "safety cap reached" if not world.game.over else ""
        return {
            "completed": world.game.completed,
            "timed_out": world.game.timed_out,
            "seconds": round(world.game.seconds, 3),
            "source_score": world.game.score,
            "benchmark_score": world.game.benchmark_score,
            "start": start,
            "events": world.game.events,
            "notes": notes,
        }
    finally:
        world.close()


class Session:
    """Camera + tool interface for model-facing agents."""

    def __init__(self, seed: int, rules_off: Iterable[str] = ()):
        from env.world import HarborWorld

        self.world = HarborWorld(seed=seed, rules_off=rules_off)

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        self.world.close()

    def observation(self, width: int = 640, height: int = 480) -> dict:
        w = self.world
        outcome = "completed" if w.game.completed else ("timeout" if w.game.timed_out else ("failed" if w.game.over else "playing"))
        return {
            "overview_rgb": w.render("overview_cam", width=width, height=height),
            "head_rgb": w.render("d435i_camera_rgb", width=width, height=height),
            "wrist_rgb": w.render("d405_rgb", width=width, height=height),
            "hud": {
                "seconds": round(w.game.seconds, 2),
                "hatch_opened": w.game.hatch_opened,
                "hatch_deg": round(w.hatch_deg(), 1),
                "packed_items": list(w.game.packed_items),
                "stacked_items": list(w.game.stacked_items),
                "hatch_latched": w.game.hatch_latched,
                "source_score": w.game.score,
                "benchmark_score": w.game.benchmark_score,
                "outcome": outcome,
            },
            "joints": {
                "base_x": round(w.joint("base_x"), 4),
                "base_y": round(w.joint("base_y"), 4),
                "base_yaw": round(w.joint("base_yaw"), 4),
                "joint_lift": round(w.joint("joint_lift"), 4),
                "arm_ext": round(w.arm_ext(), 4),
                "joint_gripper_slide": round(w.joint("joint_gripper_slide"), 4),
                "hatch_hinge": round(w.joint("hatch_hinge"), 4),
                "latch_slide": round(w.joint("latch_slide"), 4),
            },
        }

    def act(self, tool: str, *args, **kwargs) -> dict:
        w = self.world
        if tool == "drive_to":
            gen = w.drive_to(*args, **kwargs)
        elif tool == "open_hatch":
            gen = w.open_hatch()
        elif tool == "close_hatch":
            gen = w.close_hatch()
        elif tool == "pick":
            gen = w.pick_item(*args, **kwargs)
        elif tool == "place_in_hold":
            gen = w.place_in_hold(*args, **kwargs)
        elif tool == "press_latch":
            gen = w.press_latch()
        elif tool == "wait":
            gen = w.wait_s(*args, **kwargs)
        else:
            raise ValueError(f"unknown tool: {tool}")
        for _ in gen:
            if w.game.over:
                break
        return self.observation()
