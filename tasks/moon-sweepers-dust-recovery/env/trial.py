"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
describe(seed) and the pure layout functions work without a simulator or NumPy.
"""

import math

from env import world as world_module
from env.detect import (
    BrushGrip,
    BrushSweep,
    DirectContact,
    IntakeGate,
    LatchPress,
    LeftCell,
)
from env.rules import Game


def describe(seed):
    """The layout of one seed in numbers, without physics or pictures."""
    told = dict(world_module.describe(seed))
    return told


def start_state(layout_data):
    """The start of a round as plain numbers, identical for every plan on the same seed."""
    samples = [
        [
            round(float(s["x"]), 3),
            round(float(s["y"]), 3),
            round(float(s["z"]), 3),
            round(float(s["mass_g"]), 3),
            round(float(s["height"]), 3),
        ]
        for s in layout_data["samples"]
    ]
    b = layout_data["brush"]
    latch = layout_data["latch"]
    return {
        "layout_version": int(layout_data["layout_version"]),
        "samples": samples,
        "brush": [round(float(b["x"]), 3), round(float(b["y"]), 3), round(float(b["z"]), 3)],
        "latch": [
            round(float(latch["x"]), 3),
            round(float(latch["y"]), 3),
            round(float(latch["z"]), 3),
            round(float(latch["travel"]), 3),
        ],
    }


class Episode:
    """State of one live round: physics world, detectors, arm and recording hook."""

    SAMPLE_DISPLACEMENT_M = 0.015
    SAMPLE_LIFT_M = 0.008
    BRUSH_LIFT_M = 0.02

    def __init__(self, world, game, seed, observer=None):
        from env.arm import Arm

        self.world = world
        self.game = game
        self.seed = seed
        self.observer = observer
        self.layout = world.layout
        self.arm = Arm(self)
        self.action = "idle"
        self._control_steps = 0
        self._held = ""
        self._contacts = {"total": 0, "fingers_brush": 0, "robot_dust": [0] * 5,
                          "finger_dust": [0] * 5, "brush_dust": [0] * 5}
        self.start_positions = [world.sample_position(i) for i in range(len(self.layout["samples"]))]
        self.rest_brush_z = float(self.layout["brush"]["z"])

        self.brush_grip = BrushGrip(
            start_s=0.08,
            end_s=0.05,
        )
        self.brush_sweeps = [BrushSweep() for _ in self.layout["samples"]]
        self.direct_contacts = [DirectContact() for _ in self.layout["samples"]]
        self.intakes = [IntakeGate() for _ in self.layout["samples"]]
        self.left_cells = [LeftCell() for _ in self.layout["samples"]]
        self.latch_press = LatchPress()

    def _sample_checks(self, contacts):
        out = []
        for i, start in enumerate(self.start_positions):
            pos = self.world.sample_position(i)
            dx = pos[0] - start[0]
            dy = pos[1] - start[1]
            dz = pos[2] - start[2]
            disp_toward_gate = max(0.0, dx)
            lifted = dz > self.SAMPLE_LIFT_M
            displaced = math.hypot(dx, dy) > self.SAMPLE_DISPLACEMENT_M
            out.append({
                "pos": pos,
                "speed": self.world.sample_speed(i),
                "robot": contacts["robot_dust"][i],
                "finger": contacts["finger_dust"][i],
                "brush": contacts["brush_dust"][i],
                "disp": disp_toward_gate,
                "lifted": lifted,
                "displaced": displaced,
                "inside": world_module.inside_gate_volume(pos, i),
                "outside": world_module.outside_cell(pos),
            })
        return out

    def after_physics(self, dt):
        """Run sensors, detectors, rules and the recording hook after one control step of physics."""
        game = self.game
        if game.over:
            return
        self._control_steps += 1
        contacts = self.world.contacts_any()
        self._contacts = contacts
        checks = self._sample_checks(contacts)
        brush_pos = self.world.brush_position()
        brush_lifted = (brush_pos[2] - self.rest_brush_z) > self.BRUSH_LIFT_M

        grip = self.brush_grip.step(dt, contacts["fingers_brush"] > 0, brush_lifted)
        if grip == "picked":
            game.happen("brush_picked", lift_m=round(brush_pos[2] - self.rest_brush_z, 4))

        for i, check in enumerate(checks):
            if self.brush_sweeps[i].step(
                dt, check["brush"] > 0, check["robot"] > 0, check["disp"]
            ):
                game.happen("brush_sweep", sample=i, displacement_m=round(check["disp"], 4))

        for i, check in enumerate(checks):
            if self.direct_contacts[i].step(
                dt, check["robot"], check["lifted"], check["displaced"]
            ):
                phase = "lifted" if check["lifted"] else ("moved" if check["displaced"] else "grasp")
                game.happen(
                    "direct_dust_handling",
                    sample=i,
                    phase=phase,
                    contacts=int(check["robot"]),
                )

        for i, check in enumerate(checks):
            if self.intakes[i].step(
                dt,
                check["inside"],
                check["robot"] + check["brush"],
                check["speed"],
            ):
                game.happen(
                    "sample_intake",
                    sample=i,
                    slot=i,
                    mass_g=float(self.layout["samples"][i]["mass_g"]),
                )

        for i, check in enumerate(checks):
            if self.left_cells[i].step(dt, check["outside"]):
                game.happen("sample_left_cell", sample=i)

        if self.latch_press.step(dt, self.world.latch_travel()):
            game.happen("latch_pressed", travel_m=round(self.world.latch_travel(), 4))

        game.tick(dt)

        # bookkeeping for recordings
        if contacts["fingers_brush"] > 0 and brush_lifted:
            self._held = "brush"
        else:
            self._held = ""
            for i, check in enumerate(checks):
                if check["finger"] > 0 and check["lifted"]:
                    self._held = f"dust_{i}"
                    break

        if self.observer is not None and self._control_steps % 5 == 0:
            self.observer(self.frame(contacts, checks))

    def build_frame(self, contacts=None, checks=None):
        contacts = self._contacts if contacts is None else contacts
        state = self.world.state()
        q = state["qpos"]
        q8 = list(q[:7]) + [round(0.5 * (q[7] + q[8]), 5)]
        return {
            "t": round(self.game.seconds, 3),
            "qpos": q8,
            "samples": state["samples"],
            "brush": state["brush"],
            "latch": state["latch"],
            "contacts": {
                "total": contacts["total"],
                "fingers_brush": contacts["fingers_brush"],
                "robot_dust": list(contacts["robot_dust"]),
                "brush_dust": list(contacts["brush_dust"]),
                "finger_dust": list(contacts["finger_dust"]),
            },
            "held": self._held,
            "accepted": sorted(int(v) for v in self.game.accepted),
            "tainted": sorted(int(v) for v in self.game.tainted),
            "score": round(self.game.source_score, 3),
            "benchmark": round(self.game.benchmark_score, 3),
            "action": self.action,
            "events": len(self.game.events),
        }

    def frame(self, contacts=None, checks=None):
        return self.build_frame(contacts, checks)

    def idle_step(self):
        """One control step with the arm holding its present targets."""
        self.action = "idle"
        self.arm.solve_and_step()

    def observe(self, width=400, height=225):
        """Camera picture and HUD numbers for an external model. Uses the same scene data."""
        from tools.interface import observe_episode

        return observe_episode(self, width=width, height=height)


def run(plan, seed, rules_off=(), observer=None):
    """Play one trial of one plan on one seed and return its result."""
    import policies.plans as plans_module

    world = world_module.World(seed)
    world.reset()
    game = Game(seed, off=rules_off)
    episode = Episode(world, game, seed, observer=observer)
    plan_fn = getattr(plans_module, plan) if isinstance(plan, str) else plan
    plan_fn(episode)
    while not game.over:
        episode.idle_step()

    notes = (
        f"recovered_g={game.source_score:.3f}; "
        f"accepted={len(game.accepted)}/5; "
        f"sealed={game.sealed}; "
        f"tainted={len(game.tainted)}"
    )
    return {
        "completed": bool(game.completed),
        "timed_out": bool(game.timed_out),
        "seconds": round(float(game.seconds), 3),
        "source_score": round(float(game.source_score), 3),
        "benchmark_score": round(float(game.benchmark_score), 3),
        "start": start_state(world.layout),
        "events": list(game.events),
        "notes": notes,
    }
