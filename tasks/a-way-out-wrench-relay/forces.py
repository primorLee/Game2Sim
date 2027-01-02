"""Inspect resolved contact forces at 500 Hz during the seed-zero baseline."""

from collections import defaultdict

import mujoco as mj
import numpy as np

from env.trial import build
from policies.plans import win


def measure():
    r = build(0, record=False)
    m, d = r.m, r.d
    names = [m.body(m.geom_bodyid[i]).name for i in range(m.ngeom)]
    samples = defaultdict(list)
    step = r.after_step
    force = np.zeros(6)

    def instrument(action):
        if action in (
            "push bin",
            "offer",
            "pull through",
            "offer through bars",
            "extract from bars",
        ):
            capacity = push = 0.0
            for j, c in enumerate(d.contact):
                pair = {names[c.geom1], names[c.geom2]}
                if "cart" in pair or "wrench" in pair:
                    mj.mj_contactForce(m, d, j, force)
                    if "cart" in pair and "B_hand" in pair:
                        push += force[0]
                    if "wrench" in pair and any("finger" in k for k in pair):
                        capacity += force[0] * c.friction[0]
            if action == "push bin":
                if push:
                    samples[action].append(push)
            else:
                samples[action].append(capacity)
        step(action)

    r.after_step = instrument
    win(r)
    assert r.game.completed
    print("Tool weight in N", m.body("wrench").mass[0] * 9.81)
    for key, x in samples.items():
        print(key, "steps", len(x), "median and peak N", np.median(x), max(x))


if __name__ == "__main__":
    measure()
