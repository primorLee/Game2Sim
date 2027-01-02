import json
import math
import sys

import mujoco as mj
import numpy as np

from env.cast import FIRES
from env.layout import scene
from env.station import build, reset
from policies.plans import choose

DAWN = 212.0
BONUS = 105.0
START = np.array([40.0, 72.0, 98.0])


def run(seed, policy, *, enforce_expiry=True, record=True):
    name_policy = policy
    if policy == "no-burn":
        policy = "nearest"
        enforce_expiry = False
    if policy not in ("guard", "nearest", "nothing", "one_round"):
        raise ValueError("Unknown policy")
    if not __debug__:
        raise RuntimeError("Simulation checks require assertions")
    layout = scene(seed)
    m = build(layout)
    d = reset(m)
    d.qpos[0] = -0.51
    mj.mj_forward(m, d)
    expiry = START.copy()
    used = set()
    shots = []
    events = []
    delivered = [0] * 3

    class Lost(Exception):
        pass

    def step(n, action):
        for _ in range(n):
            mj.mj_step(m, d)
            if record and round(d.time * 500) % 25 == 0:
                shots.append((d.time, d.qpos.copy(), expiry.copy(), action, site))
            if enforce_expiry and min(expiry) <= d.time:
                raise Lost

    def drive(x, action):
        for k in range(24000):
            e = x - d.qpos[0]
            if abs(e) < 0.0025:
                break
            u = np.clip(110 * e, -min(6, k * 0.018), min(6, k * 0.018))
            turn = np.clip(-35 * d.qpos[6], -1, 1)
            d.ctrl[:2] = [u - turn, u + turn]
            step(1, action)
        else:
            raise RuntimeError("drive timeout")
        d.ctrl[:2] = 0
        step(180, action)

    def lift(v, n, action):
        start = d.ctrl[2]
        for j in range(n):
            d.ctrl[2] = start + (v - start) * (j + 1) / n
            step(1, action)

    site = 1
    try:
        if policy != "nothing":
            lift(0.54, 500, "SURVEY")
        while min(expiry) <= DAWN:
            site = choose(policy, d.time, d.qpos[0], layout, expiry, delivered, DAWN)
            if site is None:
                site = int(np.argmin(expiry))
                break
            i = 2 * site + delivered[site]
            name = f"item{i}"
            x, y = layout["wood"][i]
            drive(x, "FIND WOOD")
            d.ctrl[3] = np.clip(-y + d.qpos[1] - 0.121, 0.22, 0.51)
            lift(0.155, 870, "REACH")
            step(350, "ALIGN")
            d.ctrl[7] = -0.006
            step(350, "GRASP")
            for pad in ["rubber_tip_left", "rubber_tip_right"]:
                assert any(
                    {m.body(m.geom(g).bodyid[0]).name for g in c.geom} == {pad, name}
                    for c in d.contact
                ), (pad, name)
            lift(0.355, 430, "LIFT")
            d.ctrl[3] = 0.42
            lift(0.54, 430, "LIFT")
            step(310, "LIFT")
            assert d.body(name).xpos[2] > 0.3
            drive(FIRES[site] + 0.021 + [-0.046, 0.046][delivered[site]], "CARRY")
            assert d.body(name).xpos[2] > 0.29
            d.ctrl[7] = 0.021
            step(430, "REFUEL")
            p = d.body(name).xpos
            assert (
                i not in used
                and np.linalg.norm(p[:2] - [FIRES[site], -0.539]) < 0.2
                and p[2] < 0.17
            ), p
            used.add(i)
            delivered[site] += 1
            expiry[site] += BONUS
            events.append((round(d.time, 3), site, i))
            print(events[-1], expiry, flush=True)
        step(math.ceil((DAWN - d.time) * 500), "GUARD")
        assert d.time >= DAWN and (not enforce_expiry or min(expiry) > DAWN)
        lost = -1
    except Lost:
        lost = int(np.argmin(expiry))
        shots.append((d.time, d.qpos.copy(), expiry.copy(), "EXTINGUISHED", lost))
    print("end", d.time, lost, flush=True)
    report_data = dict(lost=lost, events=events, end=d.time, survivors=6 if lost < 0 else 4)
    if not record:
        return report_data
    root = f"{name_policy}-{seed}"
    np.savez_compressed(
        root + ".npz",
        q=[s[1] for s in shots],
        t=[s[0] for s in shots],
        deadlines=[s[2] for s in shots],
        action=[s[3] for s in shots],
        target=[s[4] for s in shots],
    )
    with open(root + ".json", "w") as report:
        json.dump(report_data, report, indent=2)
    return report_data


if __name__ == "__main__":
    run(int(sys.argv[1]), sys.argv[2])
