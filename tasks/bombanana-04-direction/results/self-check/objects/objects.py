"""Seed-zero MuJoCo geometry inventory. Optional win replay uses only robot commands."""
import argparse
from collections import Counter
import copy
import csv
import importlib.util
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def report(*fields):
    print(*fields, file=sys.stderr, flush=True)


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
               fmt([m.body_mass[b]]), fmt([m.body_gravcomp[b]]), *joint,
               int(bool(m.geom_contype[i] or m.geom_conaffinity[i])),
               fmt(m.geom_quat[i]), fmt([m.body_subtreemass[b]]))


def load_task(task, robot):
    # Separate package namespaces prevent cross-task imports of robot assets.
    name = "team_" + robot
    spec = importlib.util.spec_from_file_location(name, task / "env" / "__init__.py")
    package = importlib.util.module_from_spec(spec)
    sys.modules[name] = package
    spec.loader.exec_module(package)
    return importlib.import_module(name + ".runtime")


def label(m, g):
    return m.geom(g).name or f"#{g}"


def healthy(d):
    if d.warning.number.any() or not np.isfinite(d.qpos).all():
        raise RuntimeError(f"t={d.time} warning={d.warning.number}")


def travel(sim):
    # Same model, fresh data. Controls are used with the cover open.
    m, d = sim.m, copy.copy(sim.d)
    d.qfrc_applied[sim.f_drift] = 1.6
    mj.mj_step(m, d, nstep=round(.5/m.opt.timestep))
    healthy(d)
    report("  closed-lid drift at 1.6 N, m", d.qpos[sim.drift])
    assert abs(d.qpos[sim.drift] - m.joint("drift").range[1]) < .0005
    d = copy.copy(sim.d)
    d.qpos[sim.lid] = 1.73
    controls = {"key_" + k: 5 for k in ("up", "down", "left", "right")}
    controls.update(lamp_trip=1.4, radio_trip=1.4)
    motors = [m.actuator(f"dot_motor{i}").id for i in range(6)]
    slides = {f"slot{i}": 1.1 for i in range(4)}
    slides["drift"] = 1.6
    for j in range(m.njnt):
        name = m.joint(j).name
        if name.startswith("van_"):
            slides[name] = .039 if name.startswith("van_tuner") else 6
    assert len(slides) == 18, "missing furniture joints"
    failed = []
    for sign in (1, -1):
        loads = {k: sign*v for k,v in slides.items()}
        loads.update({k: (v if sign > 0 else 0.) for k,v in controls.items()})
        for k,v in loads.items():
            d.qfrc_applied[m.joint(k).dofadr[0]] = v
        targets = {k: m.joint(k).range[int(sign > 0)] for k in loads}
        for i, a in enumerate(motors):
            targets[f"dot_stroke{i}"] = d.ctrl[a] = m.actuator_ctrlrange[a, int(sign > 0)]
        bodies = {m.joint(k).bodyid[0] for k in targets}
        touched = set()
        for _ in range(round(1.5 / m.opt.timestep)):
            mj.mj_step(m, d)
            touched.update((i,j) for i,j in d.contact.geom
                           if m.geom_bodyid[i] in bodies or m.geom_bodyid[j] in bodies)
        healthy(d)
        report("  travel 1.5 s, joint, N or Nm (servo for pins), target, measured SI, body kg")
        for k, target in targets.items():
            actual = d.joint(k).qpos[0]
            report(" ", k, loads.get(k, "servo"), fmt([target, actual, m.body_mass[m.joint(k).bodyid[0]]]))
            if abs(actual - target) > (.03 if k.startswith("van_tuner") else .0005):
                failed.append(k)
        report("  travel contacts", [(label(m,i),label(m,j)) for i,j in sorted(touched)])
    return failed


def compliance(sim):
    # All three specimens per family (four for cloth), full scene, no game logic.
    m = sim.m
    out = []
    for sign in (0, 1, -1):
        d = copy.copy(sim.d)
        for i in range(3):
            d.xfrc_applied[m.body(f"wire{i}_2").id, 2] = sign*.35
            for side in ("top", "bottom"):
                d.qfrc_applied[m.joint(f"fruit_{i}_{side}_compress").dofadr[0]] = abs(sign)*2
        for i in range(4):
            for j, f in ((3, .12), (5, -.12)):
                b = m.body(f"curtain_{i}_{j}").id
                d.xfrc_applied[b, :3] = sign*f*d.xmat[b].reshape(3,3)[:,1]
        mj.mj_step(m, d, nstep=round(.5/m.opt.timestep))
        mj.mj_forward(m, d)
        healthy(d)
        lid = d.body("cover")
        wire = [(d.body(f"wire{i}_3").xpos - lid.xpos) @ lid.xmat.reshape(3,3)[:,2] for i in range(3)]
        fruit = [sum(d.joint(f"fruit_{i}_{s}_compress").qpos[0] for s in ("top","bottom"))
                 for i in range(3)]
        cloth = [d.joint(f"curtain_{i}_3_bend").qpos[0] for i in range(4)]
        out.append(np.r_[np.multiply(wire+fruit, 1000), cloth])
    report("  wire mid-z in cover mm / pinch mm / curtain hinge 3 rad")
    for sign, v in zip((0,1,-1), out):
        report("  sign", sign, fmt(v))
    delta = out[1] - out[2]
    return [label for label, values in (("wires", delta[:3]), ("fruit", (out[1]-out[0])[3:6]),
                                       ("curtains", delta[6:])) if min(abs(values)) < .001]


def drop(sim):
    m, d = sim.m, copy.copy(sim.d)
    names = ["lamp_free", "radio_free"] + [f"fruit_{i}_free" for i in range(3)]
    for k in names:
        d.joint(k).qpos[2] += .035  # drop height at reset only
    z = np.array([d.joint(k).qpos[2] for k in names])
    mj.mj_step(m, d, nstep=round(.05/m.opt.timestep))
    fall = z - [d.joint(k).qpos[2] for k in names]
    mj.mj_step(m, d, nstep=round(1.95/m.opt.timestep))
    mj.mj_forward(m,d)
    healthy(d)
    failed = []
    for k, dist in zip(names, fall):
        b = m.joint(k).bodyid[0]
        supports = {label(m,j) for pair in d.contact.geom for i,j in (pair, pair[::-1])
                    if m.body_rootid[m.geom_bodyid[i]] == b}
        speed = np.linalg.norm(d.joint(k).qvel[:3])
        report("  drop", k, "kg, fall@50ms, speed@2s, xyz@2s",
               fmt([m.body_subtreemass[b], dist, speed, *d.joint(k).qpos[:3]]), sorted(supports))
        support = "tray_inlay" if k.startswith("fruit") else k.replace("_free", "_ledge")
        if dist < .008 or support not in supports or speed > .005:
            failed.append(k)
    return failed


def replay(sim, runtime, recording):
    with np.load(recording, allow_pickle=False) as f:
        meta = json.loads(str(f["metadata"]))
        commands, q, t, xyz = f["motor_commands"], f["qpos"], f["t"], f["xpos"]
        assert int(f["controller_hz"]) == 100 and meta["seed"] == 0 and meta["plan"] == "win"
        assert meta["robot"] == sim.robot and meta["profile"] == "shifted"
    m, d = sim.m, sim.d
    assert meta["robot_motors"] == [m.actuator(i).name for i in sim.motor_ids]
    assert meta["geoms"] == [m.geom(i).name for i in range(m.ngeom)]
    assert meta["joints"] == [m.joint(i).name for i in range(m.njnt)]
    assert meta["body"] == [m.body(i).name for i in range(m.nbody)]
    assert np.allclose(xyz[0], d.xpos, atol=1e-8, rtol=0), "different starting model"
    pairs = {}
    iterations = 0
    for command in commands:
        d.ctrl[sim.motor_ids] = command
        try:
            sim.advance()
        except runtime.End:
            pass
        iterations = max(iterations, int(d.solver_niter.max()))
        for (i,j), dist in zip(d.contact.geom.tolist(), d.contact.dist.tolist()):
            if (i,j) not in pairs or dist < pairs[i,j][0]:
                pairs[i,j] = dist, d.time
        if sim.game.over:
            break
    if abs(sim.rows[-1][0]-d.time) > 1e-8:
        sim.logframe()
    healthy(d)
    report("  commands", sim.step, "cleared", sim.game.completed, "states", len(sim.rows),
           "warnings", d.warning.number.tolist(), "max solver iterations", iterations, "/", m.opt.iterations)
    assert len(t) == len(sim.rows) and np.allclose(t, [r[0] for r in sim.rows], atol=1e-9, rtol=0)
    for data, col, key in ((q,1,"qpos"), (xyz,4,"xpos")):
        actual = np.array([r[col] for r in sim.rows])
        assert data.shape == actual.shape
        err = np.max(np.abs(data - actual))
        report("  max", key, "error", err)
        assert err <= 1e-8
    report("  deepest contact per pair at controller samples, signed mm, sample s")
    for (i,j),(dist,t0) in sorted(pairs.items(), key=lambda row: row[1][0]):
        report(" ", label(m,i), label(m,j), fmt([dist*1000,t0]))
    for j, name in enumerate(meta["joints"]):
        i = m.jnt_qposadr[j]
        if m.jnt_type[j] == mj.mjtJoint.mjJNT_FREE:
            p = q[:,i:i+3]
            step = np.linalg.norm(np.diff(p,axis=0),axis=1)
            report(" ", name, "start / end / min z / max saved step m", fmt([*p[0],*p[-1],min(p[:,2]),max(step)]))
        elif not name.startswith(("A_","B_","C_")):
            report(" ", name, "range", fmt([q[:,i].min(),q[:,i].max()]))
    assert sim.game.completed and sim.step == len(commands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, nargs="+")
    parser.add_argument("--wins", type=Path, help="directory containing TASK/recordings/win-0.npz")
    args = parser.parse_args()
    rows = {}
    faults = {}
    report("MuJoCo", mj.mj_versionString())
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
        report("  shape types", dict(Counter(r[8] for r in geoms)))
        report("  visible/contact-enabled, visible/disabled, hidden/enabled, hidden/disabled",
               [sum((r[3],r[-3]) == p for r in geoms) for p in ((1,1),(1,0),(0,1),(0,0))])
        for i in range(m.neq):
            report("  equality", mj.mjtEq(m.eq_type[i]).name, m.body(m.eq_obj1id[i]).name, m.body(m.eq_obj2id[i]).name)
        for sig in m.exclude_signature:
            report("  exclude", m.body(sig >> 16).name, m.body(sig & 65535).name)
        for name in ("cover", "wire0_0", "curtain_0_0"):
            report("  subtree kg", name, fmt([m.body_subtreemass[m.body(name).id]]))
        failed = travel(sim) + compliance(sim) + drop(sim)
        report("  failed load tests", failed, "MuJoCo warnings 0")
        if failed:
            faults[robot] = failed
        if args.wins:
            replay(sim, runtime, args.wins / task.name / "recordings" / "win-0.npz")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("models id geom body visible group contype conaffinity probe_mask kind mesh "
                    "local_pos size friction body_kg gravcomp nearest_joint type range "
                    "frictionloss damping stiffness contact_enabled local_quat subtree_kg".split())
    for row, models in rows.items():
        writer.writerow([" ".join(models), *row])
    if faults:
        sys.exit(str(faults))


if __name__ == "__main__":
    main()
