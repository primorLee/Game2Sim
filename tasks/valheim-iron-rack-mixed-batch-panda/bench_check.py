"""Independent capacity check. Transport and slide one standard load on a bare bench."""

import json

import mujoco as mj
import numpy as np

from env.cuts import configure
from env.pipeline.hardware import DECK
from env.pipeline.session import Controller, Simulation, variant
from env.pipeline.stage import Bench

MASS = 0.200
HALF = (0.026, 0.035, 0.024)
FEED = -0.260


class Log:
    def __init__(self):
        self.ticks = 0
        self.score = 0
        self.limit = 10000
        self.over = False

    def tell(self, event, **data):
        if event == "fault":
            raise AssertionError(data)

    def end(self, reason):
        raise AssertionError(reason)


class Stand(Simulation):
    def __init__(self):
        key = variant()
        bench = Bench(key, -0.24)
        # Keep the two sliding joints that define the end of the robot state.
        configure(bench)
        bench.drawer(-0.390)
        bench.plunger((0, -0.506))
        bench.stock("gauge", (0.398, -0.614), HALF, MASS, friction=0.85)
        super().__init__(key, 0, Log(), {"base": -0.24}, bench)
        self.test = self.m.geom("gauge").id
        self.partners = set()
        self.pressures = []
        self.margin = []
        self.at_height = []
        self.wheel_force = []

    def at(self, name):
        return self.d.body(name).xpos.copy()

    def half_height(self, name):
        return HALF[2]

    def holding(self, name):
        return self.robot.has_both(self.partners) and self.partners <= self.fingers

    def contact_names(self, name):
        return [self.m.geom(i).name for i in self.partners]

    def observe(self, pairs, finger_contacts, stroke):
        self.partners.clear()
        force = np.zeros(6)
        normal = friction = 0
        for index, (a, b) in enumerate(pairs):
            if self.test not in (a, b):
                continue
            other = b if a == self.test else a
            self.partners.add(other)
            if other in self.fingers:
                mj.mj_contactForce(self.m, self.d, index, force)
                normal += abs(force[0])
                friction += abs(force[0]) * min(self.d.contact[index].friction[:2])
        if self.in_transit:
            if not self.holding("gauge"):
                raise AssertionError("lost test load")
            self.margin.append(float(friction / (MASS * 9.81)))
            self.at_height.append(float(self.at("gauge")[2]))
        elif normal and self._phase.startswith("Push"):
            self.pressures.append(float(normal))
        if self.key == "stretch" and self.in_transit:
            self.wheel_force.append(float(abs(self.d.actuator_force[:2]).max()))


def run():
    sim = Stand()
    control = Controller(sim)
    sim.robot.ready(sim.step)
    start = sim.at("gauge")
    control.transfer("gauge", "test", (FEED, -0.406))
    release = sim.at("gauge")
    control.push(FEED)
    finish = sim.at("gauge")
    travel = float(release[1] - finish[1])
    if min(sim.margin) < 2 or travel < 0.093 or abs(finish[2] - DECK - HALF[2]) > 0.004:
        raise ValueError("failed capacity check")
    return dict(
        model=sim.key,
        load_kg=MASS,
        size_m=[2 * x for x in HALF],
        start_m=start.tolist(),
        release_m=release.tolist(),
        finish_m=finish.tolist(),
        carried_s=len(sim.margin) / 100,
        minimum_center_z_m=min(sim.at_height),
        minimum_friction_to_weight=min(sim.margin),
        push_travel_m=travel,
        median_normal_on_push_N=float(np.median(sim.pressures)),
        peak_normal_on_push_N=max(sim.pressures),
        peak_wheel_actuator_load=max(sim.wheel_force, default=None),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
