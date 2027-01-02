"""Estimate sliding friction capacity in the first seed during actual carrying steps."""

from collections import defaultdict

import mujoco as mj
import numpy as np

from env.layout import PARTS
from env.trial import build
from policies.plans import win


def measure():
    robot = build(0, record=False)
    model, data = robot.m, robot.d
    step = robot.after_step
    jaws = [model.body(n + "_finger").id for n in ("left", "right")]
    samples = defaultdict(list)
    loads = {model.body(n).id: n for n in PARTS}
    scratch = np.zeros(6)

    def instrument(action):
        # Read the just-solved forces before the detector refreshes the contact list.
        if action == "carry":
            normal = np.zeros(2)
            capacity = 0.0
            obj = None
            for j, contact in enumerate(data.contact):
                a, b = model.geom_bodyid[contact.geom]
                if a in loads:
                    a, b = b, a
                if b in loads and a in jaws:
                    obj = int(b)
                    mj.mj_contactForce(model, data, j, scratch)
                    normal[jaws.index(a)] += scratch[0]
                    capacity += contact.friction[0] * scratch[0]
            if obj is None:
                raise RuntimeError(f"Nothing in contact at {data.time} s")
            samples[loads[obj]].append(
                (
                    min(normal),
                    capacity,
                    model.body_mass[obj] * 9.81,
                    abs(data.qvel[:7]).max(),
                )
            )
        step(action)

    robot.after_step = instrument
    win(robot)
    assert robot.game.completed
    print(
        "Item | steps | median weaker jaw N | median friction bound N | weight N | peak rad/s | min bound N | one-sided frames"
    )
    for name, values in samples.items():
        a = np.array(values)
        print(
            name,
            len(a),
            *np.median(a[:, :3], axis=0).round(4),
            round(a[:, 3].max(), 4),
            round(a[:, 1].min(), 4),
            int((a[:, 0] == 0).sum()),
        )


if __name__ == "__main__":
    measure()
