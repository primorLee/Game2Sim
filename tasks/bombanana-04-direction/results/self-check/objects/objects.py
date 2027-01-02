"""Seed-zero MuJoCo geometry inventory. Optional win replay uses only robot commands."""
import argparse
import copy
import csv
import importlib.util
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def fmt(values):
    return " ".join(f"{v:.7g}" for v in values)


def inventory(m):
    # These models use opaque materials, no explicit pairs and at most one
    # joint per body. A welded child can still move with its nearest joint.
    assert np.all(m.mat_rgba[:, 3] == 1) and not m.npair and max(m.body_jntnum) <= 1
    groups = mj.MjvOption().geomgroup.copy()
    probe = m.geom("A_probe").id
    for i in range(m.ngeom):
        b = m.geom_bodyid[i]
        parent = b
        while parent and not m.body_jntnum[parent]:
            parent = m.body_parentid[parent]
        joint = ["fixed", "", "", "", "", ""]
        if parent:
            j = m.body_jntadr[parent]
            dof = m.jnt_dofadr[j]
            n = 6 if m.jnt_type[j] == mj.mjtJoint.mjJNT_FREE else 1
            joint = [m.joint(j).name, mj.mjtJoint(m.jnt_type[j]).name[6:].lower(),
                     fmt(m.jnt_range[j]) if m.jnt_limited[j] else "unlimited",
                     fmt(m.dof_frictionloss[dof:dof+n]), fmt(m.dof_damping[dof:dof+n]),
                     fmt([m.jnt_stiffness[j]])]
        visible = groups[m.geom_group[i]] and m.geom_rgba[i, 3] > 0
        mask = (m.geom_contype[i] & m.geom_conaffinity[probe] or
                m.geom_conaffinity[i] & m.geom_contype[probe])
        mesh = m.mesh(m.geom_dataid[i]).name if m.geom_type[i] == mj.mjtGeom.mjGEOM_MESH else ""
        yield (i, m.geom(i).name, m.body(b).name or f"#{b}", int(visible), m.geom_group[i],
               m.geom_contype[i], m.geom_conaffinity[i], int(bool(mask)),
               mj.mjtGeom(m.geom_type[i]).name[7:].lower(), mesh,
               fmt(m.geom_pos[i]), fmt(m.geom_size[i]), fmt(m.geom_friction[i]),
               fmt([m.body_mass[b]]), fmt([m.body_gravcomp[b]]), *joint)


def load_task(task, robot):
    # Separate package namespaces prevent cross-task imports of robot assets.
    name = "team_" + robot
    spec = importlib.util.spec_from_file_location(name, task / "env" / "__init__.py")
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    return importlib.import_module(name + ".runtime")


def load_test(sim):
    # Isolated copy, no game logic. Constant axial forces test mechanical travel.
    m, d = sim.m, copy.copy(sim.d)
    keys = ["key_" + k for k in ("up", "down", "left", "right")]
    for name in keys:
        d.qfrc_applied[m.joint(name).dofadr[0]] = 5
    mj.mj_step(m, d, nstep=round(.5 / m.opt.timestep))
    touches = {m.geom(i).name for pair in d.contact.geom if m.geom("case").id in pair for i in pair}
    print("  5 N for 0.5 s, U/D/L/R mm", fmt(1000*d.joint(n).qpos[0] for n in keys),
          "case contacts", sorted(touches - {"case"}), file=sys.stderr)
    for sign in (-1, 1):
        d = copy.copy(sim.d)
        loads = {f"slot{i}": sign * 1.1 for i in range(4)}
        loads.update(drift=1.6, lamp_trip=1.4, radio_trip=1.4)
        for name, force in loads.items():
            d.qfrc_applied[m.joint(name).dofadr[0]] = force
        for k in range(6):
            d.ctrl[m.actuator(f"dot_motor{k}").id] = .0068
        mj.mj_step(m, d, nstep=round(.5 / m.opt.timestep))
        names = list(loads) + [f"dot_stroke{k}" for k in range(6)]
        print("  0.5 s, slots/drift/targets/pins mm",
              fmt(1000*d.joint(n).qpos[0] for n in names), file=sys.stderr)


def replay(sim, runtime, recording):
    with np.load(recording, allow_pickle=False) as f:
        meta = json.loads(str(f["metadata"]))
        commands, q, t = f["motor_commands"], f["qpos"], f["t"]
        assert int(f["controller_hz"]) == 100 and meta["seed"] == 0 and meta["plan"] == "win"
        assert meta["robot"] == sim.robot and meta["profile"] == "shifted"
    m, d = sim.m, sim.d
    assert meta["robot_motors"] == [m.actuator(i).name for i in sim.motor_ids]
    assert meta["geoms"] == [m.geom(i).name for i in range(m.ngeom)]
    worst = (0.,)
    pairs = set()
    for command in commands:
        d.ctrl[sim.motor_ids] = command
        try:
            sim.advance()
        except runtime.End:
            pass
        if d.ncon:
            k = int(d.contact.dist.argmin())
            if d.contact.dist[k] < worst[0]:
                worst = (float(d.contact.dist[k]), round(d.time, 3),
                         *(m.geom(i).name or f"#{i}" for i in d.contact.geom[k]))
            pairs.update(map(tuple, d.contact.geom))
        if sim.game.over:
            break
    if abs(sim.rows[-1][0]-d.time) > 1e-8:
        sim.logframe()
    print("  commands", sim.step, "cleared", sim.game.completed, "states", len(sim.rows),
          "worst contact (m, s, pair)", worst, file=sys.stderr)
    assert len(t) == len(sim.rows) and np.allclose(t, [r[0] for r in sim.rows])
    error = np.max(np.abs(q - np.array([r[1] for r in sim.rows])))
    print("  max qpos difference", error, "recorded joint extrema (m or rad)", file=sys.stderr)
    for name in meta["joints"]:
        if name.startswith(("A_", "B_", "C_")) or name.endswith("_free"):
            continue
        values = q[:, m.joint(name).qposadr[0]]
        print(" ", name, fmt([values.min(), values.max()]), file=sys.stderr)
    for name in ("lamp_free", "radio_free"):
        i = m.joint(name).qposadr[0]
        print(" ", name, "min z", fmt([q[:, i+2].min()]), "end", fmt(q[-1, i:i+3]), file=sys.stderr)
    for i, j in sorted(pairs):
        a, b = m.geom(i).name, m.geom(j).name
        if a and b and (a.startswith(("A_", "B_", "C_")) != b.startswith(("A_", "B_", "C_"))
                       or "pellet" in a+b):
            print("  contact", a, b, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, nargs="+")
    parser.add_argument("--wins", type=Path, help="directory containing TASK/recordings/win-0.npz")
    args = parser.parse_args()
    rows = {}
    for task in args.tasks:
        robot = json.loads((task / "task.json").read_text())["arm_model"]
        runtime = load_task(task.resolve(), robot)
        sim = runtime.Run(robot, 0, "win", record=bool(args.wins))
        m = sim.m
        geoms = list(inventory(m))
        for row in geoms:
            rows.setdefault(row, []).append(robot)
        counts = [sum((r[3], r[7]) == pair for r in geoms) for pair in ((1,1),(1,0),(0,1),(0,0))]
        print(robot, "geoms", m.ngeom, "visible+mask, visible only, hidden+mask, neither", counts,
              "flex, mocap, equality", m.nflex, m.nmocap, m.neq, file=sys.stderr)
        load_test(sim)
        if args.wins:
            replay(sim, runtime, args.wins / task.name / "recordings" / "win-0.npz")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("models id geom body visible group contype conaffinity probe_mask kind mesh "
                    "local_pos size friction body_kg gravcomp nearest_joint type range "
                    "frictionloss damping stiffness".split())
    for row, models in rows.items():
        writer.writerow([" ".join(models), *row])


if __name__ == "__main__":
    main()
