"""Trial runner and model-facing Session interface for Untitled Goose Game picnic."""

from typing import Iterable

from env.layout import make_layout, validate_layout
from policies import plans

LONGEST_S = 360.0


def describe(seed: int) -> dict:
    return validate_layout(make_layout(seed))


def run(plan, seed: int, rules_off: Iterable[str] = (), recorder=None) -> dict:
    from env.world import GardenWorld, WRIST_BASE_Z

    world = GardenWorld(seed=seed, rules_off=rules_off, recorder=recorder)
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
        from env.world import GardenWorld

        self.world = GardenWorld(seed=seed, rules_off=rules_off)

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        self.world.close()

    def observation(self, width: int = 640, height: int = 480) -> dict:
        w = self.world
        outcome = "completed" if w.game.completed else ("timeout" if w.game.timed_out else ("spotted" if w.game.over else "playing"))
        return {
            "overview_rgb": w.render("overview_cam", width=width, height=height),
            "head_rgb": w.render("d435i_camera_rgb", width=width, height=height),
            "wrist_rgb": w.render("d405_rgb", width=width, height=height),
            "hud": {
                "seconds": round(w.game.seconds, 2),
                "gate_opened": w.game.gate_opened,
                "delivered": sorted(w.game.delivered),
                "gardener_state": w.gardener_fsm.state,
                "distract_left_s": round(w.gardener_fsm.remaining_s(), 1),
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
                "gate_hinge": round(w.joint("gate_hinge"), 4),
            },
        }

    def act(self, tool: str, *args, **kwargs) -> dict:
        w = self.world
        if tool == "drive_to":
            gen = w.drive_to(*args, **kwargs)
        elif tool == "open_gate":
            gen = w.open_gate()
        elif tool == "press_faucet":
            gen = w.press_faucet()
        elif tool == "pick":
            gen = w.pick_item(*args, **kwargs)
        elif tool == "place_on_blanket":
            gen = w.place_on_blanket(*args, **kwargs)
        elif tool == "wait":
            gen = w.wait_s(*args, **kwargs)
        else:
            raise ValueError(f"unknown tool: {tool}")
        for _ in gen:
            if w.game.over:
                break
        return self.observation()
