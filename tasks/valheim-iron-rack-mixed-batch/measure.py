"""Replay one success with a passive, 10 Hz contact and motion probe."""

import json
from collections import defaultdict

import mujoco as mj
import numpy as np

from env.detect import Batch, End
from env.rules import Game
from policies.plans import win


class Meter(Batch):
    def __init__(self):
        super().__init__(0, Game())
        self.readings = defaultdict(list)
        self.loads = defaultdict(list)
        self.ownership = self.ids

    def step(self, ctrl, phase="policy"):
        super().step(ctrl, phase)
        if self.game.ticks % 10:
            return
        values = self.readings
        values["reach_m"].append(self.d.ctrl[3])
        values["base_speed_m_s"].append(abs(self.d.qvel[0]))
        if phase.endswith("_ready"):
            values["approach_speed_m_s"].append(abs(self.d.qvel[0]))
        if phase.endswith("_lower"):
            a, b = self.d.geom_xpos[self.tips]
            values["opening_m"].append(abs(a[0] - b[0]))
        n = self.in_transit
        if n is None:
            return
        force = 0.0
        for index, contact in enumerate(self.d.contact):
            a, b = contact.geom
            if not any(
                self.ownership.get(x) == n and y in self.tips
                for x, y in [(a, b), (b, a)]
            ):
                continue
            f = np.zeros(6)
            mj.mj_contactForce(self.m, self.d, index, f)
            force += f[0] * contact.friction[0]
        mass = float(self.m.body(self.bodies[n].id).mass[0])
        self.loads[self.m.body(self.bodies[n].id).name].append(force)
        values["carry_speed_m_s"].append(abs(self.d.qvel[0]))
        values["carry_height_m"].append(self.at(n)[2])
        values["friction_estimate_N"].append(force)
        values["friction_to_weight"].append(force / (mass * 9.81))
        values["payload_kg"].append(mass)


def summary(series):
    return {
        k: {
            "n": len(a),
            "minimum": round(float(min(a)), 6),
            "median": round(float(np.median(a)), 6),
            "maximum": round(float(max(a)), 6),
        }
        for k, a in sorted(series.items())
    }


def main():
    robot = Meter()
    try:
        win(robot)
    except End:
        pass
    finally:
        robot.close()
    assert robot.game.score == 5
    print(
        json.dumps(
            {
                "seed": 0,
                "period_s": 0.1,
                "seconds": robot.game.ticks / 100,
                "measurements": summary(robot.readings),
                "friction_estimate_N_by_object": summary(robot.loads),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
