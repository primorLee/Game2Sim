"""Run a win with a passive force and motion probe. No controller changes."""

import json
from collections import defaultdict

import mujoco as mj
import numpy as np

from env.cuts import MASSES, RADIUS, SIZES
from env.detect import Hearth as Scene
from env.pipeline.session import End, variant
from env.rules import Game
from policies.plans import win


class Meter(Scene):
    def __init__(self, model, seed):
        super().__init__(model, seed, Game())
        self.series = defaultdict(list)
        self.motion = []
        self.last_tip = self.robot.center()
        self.load = defaultdict(list)
        self.peak_velocity = np.zeros(self.nv)
        self.peak_force = np.zeros(self.m.nu)

    def aperture(self):
        # Distance between inner faces, projected onto the closing axis.
        boxes = []
        for side in self.robot.sides:
            indices = list(side)
            x = self.d.geom_xpos[indices, 0]
            a = abs(self.d.geom_xmat[indices, :3])
            h = (self.m.geom_size[indices] * a).sum(axis=1)
            boxes.append((min(x - h), max(x + h)))
        boxes.sort()
        return boxes[1][0] - boxes[0][1]

    def step(self, ctrl, phase="policy"):
        try:
            super().step(ctrl, phase)
        finally:
            if not self.motion or self.motion[-1][0] != phase:
                self.motion.append([phase, 0])
            self.motion[-1][1] += 1
            self.peak_velocity = np.maximum(self.peak_velocity, abs(self.d.qvel[: self.nv]))
            self.peak_force = np.maximum(self.peak_force, abs(self.d.actuator_force))
            if self.game.ticks % 2 == 0:
                self.readout(phase)

    def readout(self, phase):
        values = self.series
        centre = self.robot.center()
        speed = np.linalg.norm(centre - self.last_tip) * 50
        self.last_tip = centre
        values["tip_height_m"].append(centre[2])
        values["speed_held_m_s" if self.in_transit else "speed_other_m_s"].append(speed)
        if self.key == "stretch":
            values["extension_m"].append(self.d.ctrl[3])
            values["base_speed_m_s"].append(abs(self.d.qvel[0]))
        else:
            values["mount_to_flange_xy_m"].append(
                np.linalg.norm(self.d.body("link7").xpos[:2] - self.d.xpos[1, :2])
            )
            values["mount_to_tool_xy_m"].append(np.linalg.norm(centre[:2] - self.d.xpos[1, :2]))
            values["mount_to_flange_m"].append(
                np.linalg.norm(self.d.body("link7").xpos - self.d.xpos[1])
            )
        if self.in_transit:
            # Conservative horizontal extents of visible robot shapes and the load.
            body = self.bodies["wood"].id if self.in_transit == "wood" else -1
            ids = self.m.geom_bodyid
            active = (
                (ids > 0) & (ids < self.m.body("drawer").id) & (self.m.geom_group != 3)
            ) | (ids == body)
            q = self.d.geom_xmat[active].reshape((-1, 3, 3))[:, 0, :]
            bounds = self.m.geom_aabb[active]
            x = self.d.geom_xpos[active, 0] + (q * bounds[:, :3]).sum(axis=1)
            half = (abs(q) * bounds[:, 3:]).sum(axis=1)
            left, right = (x - half).min(), (x + half).max()
            if body < 0:
                name = self.in_transit
                vs = self.flanks[name]
                left = min(left, vs[:, 0].min() - RADIUS)
                right = max(right, vs[:, 0].max() + RADIUS)
                # Width between lateral face centres is invariant under rigid rotation.
                width = np.linalg.norm(vs[22] - vs[4]) + 2 * RADIUS
                axial = 1 - width / SIZES[name[0]][0]
                values["cut_compression_fraction"].append(axial)
                values["loaded_width_m"].append(width)
            values["loaded_x_span_m"].append(right - left)
        if phase.endswith("reach"):
            values["aperture_m"].append(self.aperture())
        name = self.in_transit
        if (
            "Push into" not in phase
            and "Open the" not in phase
            and phase != "Press"
            and not name
        ):
            return
        normal, friction = 0.0, 0.0
        force = np.empty(6)
        for index, contact in enumerate(self.d.contact):
            a, b = contact.geom
            if a not in self.fingers and b not in self.fingers:
                continue
            if name == "wood" and self.log not in (a, b):
                continue
            if (
                name
                and name != "wood"
                and name not in (self.flex_id.get(int(g)) for g in contact.flex)
            ):
                continue
            if not name:
                target = (
                    self.log
                    if "Push into" in phase
                    else self.button
                    if phase == "Press"
                    else self.rail
                )
                if target not in (a, b):
                    continue
            mj.mj_contactForce(self.m, self.d, index, force)
            normal += abs(force[0])
            friction += abs(force[0]) * min(contact.friction[0], contact.friction[1])
        if name:
            mass = (
                self.m.body_subtreemass[self.bodies[name].id]
                if name == "wood"
                else MASSES[name[0]]
            )
            values["normal_N"].append(normal)
            values["grip_margin"].append(friction / (mass * 9.81))
            values["payload_kg"].append(mass)
            self.load[name].append(normal)
        elif normal:
            values[phase + "_N"].append(normal)


def summary(series):
    return {
        k: dict(
            n=len(a),
            minimum=round(float(min(a)), 6),
            median=round(float(np.median(a)), 6),
            maximum=round(float(max(a)), 6),
        )
        for k, a in sorted(series.items())
    }


def probe(model, seed=0):
    robot = Meter(model, seed)
    try:
        win(robot)
    except End:
        pass
    assert robot.game.completed, robot.game.events[-3:]
    times = defaultdict(list)
    for name, steps in robot.motion:
        times[name.split(" • ")[-1]].append(steps / 100)
    return dict(
        robot=model,
        seed=seed,
        seconds=robot.game.ticks / 100,
        measures=summary(robot.series),
        normal_by_cargo_N=summary(robot.load),
        seconds_by_action=summary(times),
        max_abs_joint_velocities=robot.peak_velocity.round(5).tolist(),
        max_abs_actuator_forces=robot.peak_force.round(5).tolist(),
    )


if __name__ == "__main__":
    print(json.dumps(probe(variant()), indent=2))
