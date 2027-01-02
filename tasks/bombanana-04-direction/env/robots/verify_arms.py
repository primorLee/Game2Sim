"""Standalone, optional robot integration tests independent of the benchmark.

Run with Python from this directory or any working directory. A synthetic
spring key is the only fixture. Cases exercise the entire homogeneous team.
No real hardware performance, policy accuracy or game outcome is inferred.
"""

import json
import math
import sys
from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from arms import Arm, parts

BASES = (((0, -0.475, 0), math.pi / 2), ((0.65, 0.005, 0), math.pi), ((0, 0.8, 0), -math.pi / 2))
B_WAIT = (0.38, 0.12, 0.32)
A_WAIT = (-0.12, -0.10, 0.15)
TARGETS = (
    tuple(product((-0.155, 0, 0.155), (-0.105, 0, 0.09), (0.075, 0.15, 0.23))),
    (B_WAIT, (0.12, 0, 0.085)),
    tuple(product((-0.1, 0, 0.1), (0.39,), (0.22, 0.32, 0.42))),
)


def scene(model, key=False):
    files = [parts(model, r, *base) for r, base in zip("ABC", BASES)]
    assets, bodies, servos, extras = ("".join(block) for block in zip(*files))
    fixture = (
        """
      <body pos="0 0 .08" gravcomp="1">
        <joint type="slide" name="button" range="0 .007" axis="0 0 -1"
               damping="3" stiffness="150"/>
        <geom name="key" size=".021 .021 .005" mass=".02" type="box" solref=".005 1"/>
      </body>"""
        if key
        else ""
    )
    xml = f"""<mujoco><compiler angle="radian" autolimits="true"/>
         <option timestep=".004" integrator="implicitfast"/>
         <asset>{assets}</asset>
         <worldbody>{bodies}{fixture}</worldbody>
         <actuator>{servos}</actuator>{extras}</mujoco>"""
    m = mj.MjModel.from_xml_string(xml)
    d = mj.MjData(m)
    return m, d, [Arm(m, d, r, model) for r in "ABC"]


def grid(model):
    m, d, arms = scene(model)
    count = 0
    peak = 0.0
    for arm, pts in zip(arms, TARGETS):
        arm.reset(arm.ik(pts[0]))
    for i, (arm, pts) in enumerate(zip(arms, TARGETS)):
        if i == 1:
            arms[0].reset(arms[0].ik(A_WAIT))
        for target in pts:
            arm.reset(arm.ik(target))
            mj.mj_forward(m, d)
            assert not d.ncon, f"initial contact at {target}"
            assert np.allclose(d.site_xmat[arm.site][6:], [0, 0, -1], atol=1e-6)
            assert abs(abs(d.site_xmat[arm.site][0]) - 1) < 1e-6
            mj.mj_step(m, d, nstep=100)
            err = np.linalg.norm(arm.tcp() - target)
            assert err < 1e-5 and not d.ncon, (model, target, err)
            count += 1
            peak = max(peak, err)
    return {"poses": count, "max_error_mm": round(peak * 1000, 7)}


def key_trial(model):
    m, d, arms = scene(model, key=True)
    a, b, c = arms
    a.reset(a.ik((0, 0, 0.145)))
    b.reset(b.ik(B_WAIT))
    c.reset(c.ik((0, 0.39, 0.32)))
    mj.mj_forward(m, d)
    peak = 0.0
    count = 0
    active = False
    tips = set()
    for step in range(600):
        phase = (step % 300) / 300
        t = np.interp(phase, [0, 0.10, 0.40, 0.60, 0.90, 1], [0, 0, 1, 1, 0, 0])
        z = 0.145 + (0.079 - 0.145) * (3 - 2 * t) * t * t
        a.command(a.ik((0, 0, z)))
        mj.mj_step(m, d)
        travel = float(d.joint("button").qpos[0])
        peak = max(travel, peak)
        hits = []
        for contact in d.contact:
            names = {m.geom(idx).name for idx in contact.geom}
            assert "key" in names, names
            names.remove("key")
            pad = names.pop()
            assert pad.startswith("A_tip_"), pad
            hits.append(pad)
        tips.update(hits)
        if hits and travel > 0.004 and not active:
            count += 1
            active = True
        if active and travel < 0.001:
            active = False
    assert count == 2 and not active, (model, count, peak)
    assert not np.any(d.warning.number)
    return {"presses": count, "max_travel_mm": round(peak * 1000, 3), "fingers": sorted(tips)}


if __name__ == "__main__":
    root = Path(__file__).parent
    result = {
        m: {"grid": grid(m), "key": key_trial(m)}
        for m, p in [("panda", "panda"), ("xarm7", "xarm"), ("ur5e", "ur5e")]
        if (root / p / "robot.xml").exists()
    }
    if not result:
        raise RuntimeError("No robot packages installed")
    print(json.dumps(result, indent=2))
