"""At reset only, raise all loose goods 50 mm above their pickup supports."""

import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def measure(path):
    sys.path.insert(0, str(Path(path).resolve()))
    from env.arm import MODEL
    from env.control import MOTORS, command, reset
    from env.layout import DT, ITEMS, layout
    from env.motion import Request, schedule
    from env.scene import scene

    m = scene()
    d = mj.MjData(m)
    source, _ = layout(6101)
    action = schedule(6101, Request(mode="idle"))[0][0]
    reset(m, d, source, action)
    d.qpos[26::7] += 0.05
    gains = m.actuator_gainprm[MOTORS, 0]
    stand = m.geom("source").id
    bid = [m.body(x).id for x in ITEMS]
    fall = {}
    for k in range(500):
        command(d, action, gains)
        mj.mj_step(m, d)
        for c in d.contact:
            if (
                stand in c.geom
                and c.efc_address >= 0
                and d.efc_force[c.efc_address] > 0
            ):
                idx = m.geom_bodyid[sum(c.geom) - stand]
                if idx in bid:
                    fall.setdefault(ITEMS[bid.index(idx)], round(k * DT, 3))
    err = d.qpos[26::7] - np.array(source)[:, 2]
    assert len(fall) == 5 and max(abs(err)) < 0.001
    print(MODEL, fall, "final errors in mm", np.round(1e3 * err, 4))


if __name__ == "__main__":
    measure(sys.argv[1])
