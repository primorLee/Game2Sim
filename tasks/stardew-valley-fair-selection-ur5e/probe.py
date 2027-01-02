"""Lift-and-place calibration on an otherwise empty board."""

from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from env import layout
from env.arm import SPEEDS, Arm, base_xml, compile_robot, numbers


def run(w, h, mass, start, end):
    root, world = base_xml()
    ET.SubElement(world, "geom", name="base", type="box", pos=".35 0 -.025", size=".5 .5 .025")
    t = ET.SubElement(world, "body", name="sample", pos=numbers([*start, h / 2]))
    ET.SubElement(t, "freejoint")
    ET.SubElement(
        t,
        "geom",
        type="box",
        size=numbers([w / 2, w / 2, h / 2]),
        mass=str(mass),
        friction=".85 .003 .0001",
        solref=".006 1",
    )
    m = compile_robot(root)
    d = mj.MjData(m)
    a = Arm(m, d)
    z = h * 0.56
    peak = 0.0
    vel = 0.0
    rate = 0.0
    f = np.zeros(6)
    maximum = 0.0
    held = 0
    total = 0
    low = 1.0
    for x, y, target, opening, dur, kind in [
        (*start, 0.185, 0.077, 1.4, "above"),
        (*start, z, 0.077, 0.78, "down"),
        (*start, z, 0.003, 0.6, "grip"),
        (*start, 0.185, 0.003, 0.8, "lift"),
        (*end, 0.185, 0.003, 1.65, "carry"),
        (*end, z + 0.003, 0.003, 0.88, "lower"),
        (*end, z + 0.003, 0.077, 0.64, "open"),
        (*end, 0.185, 0.077, 0.75, "retreat"),
    ]:
        for _ in a.segment([x, y, target], opening, dur):
            mj.mj_step(m, d)
            peak = max(peak, d.body("sample").xpos[2] - h / 2)
            vel = max(vel, np.linalg.norm(d.qvel[9:12]))
            rate = max(rate, max(abs(d.qvel[:7]) / SPEEDS))
            if kind == "carry":
                counts = set()
                total += 1
                for i, c in enumerate(d.contact):
                    names = [m.body(m.geom_bodyid[g]).name for g in c.geom]
                    if "sample" in names and any("finger" in n for n in names):
                        counts.update(names)
                        mj.mj_contactForce(m, d, i, f)
                        maximum = max(maximum, f[0])
                held += int(len(counts) == 3)
                low = min(low, d.body("sample").xpos[2] - h / 2)
    err = np.linalg.norm(d.body("sample").xpos[:2] - end)
    print(
        f"{w * 1000:.1f}x{h * 1000:.1f}mm {mass * 1e3:.0f}g {start} -> {end}, time={d.time:.3f} peak_lift={peak * 1e3:.1f} mm carry_min={low * 1e3:.1f} mm speed={vel:.3f} max_vel_fraction={rate:.3f} two_finger={held}/{total} force={maximum:.2f} final_xy={err * 1e3:.3f} mm"
    )
    return peak > 0.125 and err < 0.005 and held == total


if __name__ == "__main__":
    runs = [(0.044, 0.064, 0.110), (0.044, 0.064, 0.085), (0.044, 0.064, 0.090), (0.044, 0.064, 0.120)]
    if layout.KIND == "pots":
        runs = [(0.044, 0.044, 0.075), (0.044, 0.044, 0.082), (0.044, 0.044, 0.065)]
    xy = [
        ((0.530, -0.337), (0.330, 0.278)),
        ((0.326, -0.048), (0.528, 0.276)),
        ((0.432, -0.142), (0.422, 0.064)),
        ((0.330, -0.340), (0.528, 0.067)),
    ]
    if not all([run(*s, *xy[j]) for j, s in enumerate(runs)]):
        raise SystemExit("A lift or placement failed")
