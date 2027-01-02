"""Reproducible 400 Hz bench tests using original prop and curtain MJCF.

Run with a single task folder as the argument. The drop height changes only
at reset. The test jaws use force-limited servos throughout contact. The
fixed bench and jaws are test gear. Force measurements are the mean
contact normals over the final 100 ms of a 400 ms dwell. Residuals are
relative to the initial rest position 20 s after withdrawal.
"""

import argparse
import importlib.util
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np


def source(path, module):
    spec = importlib.util.spec_from_file_location(module, path / "env" / f"{module}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def model(assets, scene, probes=()):
    mats = "".join(
        f'<material name="van_{key}"/>' for key in ("blind", "steel", "light", "nickel", "rubber")
    )
    drives = ""
    for i, (pos, axis, halfsize) in enumerate(probes):
        scene += (
            f'<body pos="{pos}"><joint type="slide" name="guide{i}" axis="{axis}" damping=".6"/>'
            f'<geom name="test{i}" type="box" size="{halfsize}" mass=".08" solref=".006 1"/></body>'
        )
        drives += f'<position joint="guide{i}" kp="950" kv="14" forcerange="-6 6"/>'
    xml = (
        '<mujoco><compiler angle="radian" autolimits="true"/>'
        '<option timestep=".0025" integrator="implicitfast" iterations="16" cone="elliptic" tolerance="1e-8"/>'
        f"<asset>{mats}{assets}</asset><worldbody>{scene}</worldbody><actuator>{drives}</actuator></mujoco>"
    )
    return mj.MjModel.from_xml_string(xml)


def press(m, stroke, read):
    """Two opposite moving jaws. Compare equilibria at rest, under load, and released."""
    d = mj.MjData(m)
    gauges = [m.geom(f"test{i}").id for i in range(2)]
    # Offset gravity on the measuring jaws alone. The specimens see full gravity.
    preload = np.array([-0.08 * (m.opt.gravity @ m.joint(f"guide{i}").axis) / 950 for i in range(2)])
    d.ctrl[:] = preload
    mj.mj_step(m, d, nstep=200)
    mj.mj_forward(m, d)
    start = read(d)
    force = np.zeros(2)
    wrench = np.empty(6)
    for direction in (1, -1):
        for u in np.linspace(0.0, 1.0, 200):
            d.ctrl[:] = preload + np.asarray(stroke) * (u if direction > 0 else 1 - u)
            mj.mj_step(m, d)
        if direction > 0:
            mj.mj_step(m, d, nstep=120)
            for _ in range(40):
                mj.mj_step(m, d)
                for j, pair in enumerate(d.contact.geom):
                    mj.mj_contactForce(m, d, j, wrench)
                    for k, g in enumerate(gauges):
                        if g in pair:
                            force[k] += wrench[0] / 40
            mj.mj_forward(m, d)
            held = read(d)
    mj.mj_step(m, d, nstep=8000)
    mj.mj_forward(m, d)
    released = read(d)
    assert not d.warning.number.any()
    assert min(force) > 0.001, force
    return held - start, released - start, force.round(4).tolist()


def curtain(panel):
    scene = panel.panel((0.0, 0.0, 0.0), "1 0 0 0", 0)
    m = model(
        panel.panel_asset(),
        scene,
        [
            ("0 -.08 .70", "0 1 0", ".040 .010 .025"),
            ("0 .08 .41", "0 -1 0", ".040 .010 .025"),
        ],
    )

    def read(d):
        # Band centers at two different heights deflected in opposite directions.
        return np.array([d.body(f"curtain_0_{i}").xipos[1] for i in (3, 5)]) * 1000

    held, released, force = press(m, (0.09, 0.09), read)
    print(
        "curtain",
        json.dumps(
            dict(held_mm=held.round(3).tolist(), residual_mm=released.round(3).tolist(), opposed_N=force)
        ),
        flush=True,
    )
    assert held[0] > 1 and held[1] < -1 and np.max(abs(released)) < np.max(abs(held)) * 0.25


def squeeze(assets, scene, i):
    # Remove neighbors and tray in the isolated squeeze fixture.
    root = ET.fromstring(f"<worldbody>{scene}</worldbody>").find(f".//body[@name='fruit_{i}_2']")
    x, y, _ = np.fromstring(root.attrib["pos"], sep=" ")
    m = model(
        assets,
        ET.tostring(root, encoding="unicode"),
        [
            (f"{x} {y} .004", "0 0 1", ".145 .090 .007"),
            (f"{x} {y} .10", "0 0 -1", ".014 .027 .007"),
        ],
    )

    def read(d):
        return 1000 * np.array(
            [d.joint(f"fruit_{i}_{side}_compress").qpos[0] for side in ("bottom", "top")]
        )

    held, released, force = press(m, (0.002, 0.049), read)
    print(
        "fruit",
        i,
        json.dumps(
            dict(
                compression_mm=held.round(3).tolist(),
                total_mm=round(float(held.sum()), 3),
                residual_mm=released.round(3).tolist(),
                opposed_N=force,
            )
        ),
        flush=True,
    )
    assert held.sum() > 0.1 and abs(released.sum()) < 0.25 * held.sum()


def drop(assets, scene):
    floor = '<geom type="box" pos="-.558 -.335 -.025" size=".4 .4 .025"/>'
    m = model(assets, scene + floor)
    d = mj.MjData(m)
    bodies = [m.body(f"fruit_{i}_2").id for i in range(3)]
    for i in range(3):
        d.joint(f"fruit_{i}_free").qpos[2] += 0.035
    mj.mj_forward(m, d)
    start = d.xpos[bodies].copy()
    mass = m.body_subtreemass[bodies]
    mj.mj_step(m, d, nstep=20)
    mj.mj_forward(m, d)
    fall = 1000 * (start[:, 2] - d.xpos[bodies, 2])
    mj.mj_step(m, d, nstep=1580)
    mj.mj_forward(m, d)
    # Check each specimen actually rests on the tray at 4 s.
    contacts = [{m.geom(int(k)).name for k in pair} for pair in d.contact.geom]
    for i in range(3):
        assert any(
            any(n.startswith("tray_") for n in pair) and any(n.startswith(f"fruit_{i}_") for n in pair)
            for pair in contacts
        )
    heights = d.xpos[bodies, 2] * 1000
    speed = max(np.linalg.norm(d.joint(f"fruit_{i}_free").qvel[:3]) for i in range(3))
    print(
        "drop",
        json.dumps(
            dict(
                mass_g=(mass * 1000).round(2).tolist(),
                fall_50ms_mm=fall.round(2).tolist(),
                final_center_mm=heights.round(2).tolist(),
                max_speed_mm_s=round(1000 * speed, 3),
            )
        ),
    )
    assert (
        not d.warning.number.any()
        and min(fall) > 8
        and min(heights) > 20
        and max(heights) < 100
        and speed < 0.005
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    args = parser.parse_args()
    curtain(source(args.task, "drapes"))
    assets, scene = source(args.task, "props").tray()
    drop(assets, scene)
    for i in range(3):
        squeeze(assets, scene, i)
