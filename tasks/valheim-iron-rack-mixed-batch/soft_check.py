"""Measure unconstrained flex transport across an otherwise clear test surface."""

import json

import numpy as np

from bench_check import Log
from env.cuts import MASSES, RADIUS, SIZES, configure, flex
from env.pipeline.hardware import DECK
from env.pipeline.session import Controller, Simulation, variant
from env.pipeline.stage import Bench


class Stand(Simulation):
    def __init__(self, key, name):
        bench = Bench(key, -0.24)
        configure(bench)
        self.kind = name[0]
        self.height = SIZES[self.kind][2] / 2
        # Put the unused fixtures beyond the reach targets.
        bench.drawer(-0.39)
        bench.plunger((0.410, -0.470))
        flex(bench.world, name, (0.292, -0.381, DECK + self.height + 0.00025))
        super().__init__(key, 0, Log(), {"base": -0.24}, bench)
        self.contacts = set()
        self.samples = []

    def at(self, name):
        return self.d.flexvert_xpos.mean(axis=0)

    def half_height(self, name):
        return self.height

    def holding(self, name):
        return self.robot.has_both(self.contacts) and self.contacts <= self.fingers

    def contact_names(self, name):
        return [self.m.geom(i).name for i in self.contacts if i >= 0]

    def observe(self, pairs, fingers, stroke):
        self.contacts.clear()
        for (a, b), (i, j) in zip(pairs, self.d.contact.flex):
            if i == 0:
                self.contacts.add(int(b))
            if j == 0:
                self.contacts.add(int(a))
        if self.in_transit:
            if not self.holding(self.in_transit):
                raise AssertionError("Transport lost pad contact")
            p = self.d.flexvert_xpos
            width = np.linalg.norm(p[22] - p[4]) + 2 * RADIUS
            self.samples.append((width, p[:, 2].min() - RADIUS))


def run(key, name):
    s = Stand(key, name)
    try:
        c = Controller(s)
        s.robot.ready(s.step)
        s.robot.grip_hold = {"panda": 99.0, "xarm": 132.0, "stretch": 0.003}[key]
        if key == "stretch":
            s.robot.grip_open = 0.016
        start = s.at(name)
        target = (-0.139, -0.601)
        c.transfer(name, "test", target, offset=-0.007 if key == "stretch" else 0)
        end = s.at(name)
        error = np.linalg.norm(end[:2] - target)
        distance = np.linalg.norm(end[:2] - start[:2])
        width, clear = np.array(s.samples).T
        size = SIZES[s.kind][0]
        recover = np.linalg.norm(s.d.flexvert_xpos[22] - s.d.flexvert_xpos[4]) + 2 * RADIUS
        if not (
            distance > 0.45
            and error < 0.012
            and width.mean() < 0.98 * size
            and clear.min() > DECK + 0.05
            and abs(recover - size) < 0.002
        ):
            raise ValueError((key, s.kind, distance, error, width.mean(), clear.min(), recover))
        return dict(
            item=name,
            mass_kg=MASSES[s.kind],
            rest_width_m=size,
            travel_m=float(distance),
            placement_error_m=float(error),
            unloaded_width_m=float(recover),
            loaded_width_m=float(width.mean()),
            minimum_clearance_m=float(clear.min() - DECK),
            carry_samples=len(clear),
        )
    finally:
        s.close()


if __name__ == "__main__":
    print(json.dumps([run(variant(), name) for name in ("B1", "L1")], indent=2))
