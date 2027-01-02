"""Run from the Panda task root. No recording or display is required."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from env.appearance import update
from env.physics import model
from env.trial import build
from policies.plans import win


def draw_mask(m):
    """Initial renderer eligibility. Occlusion and camera frustum are not tested."""
    return (mj.MjvOption().geomgroup[m.geom_group] > 0) & (m.geom_rgba[:, 3] > 0)


def dump(m, label):
    mask = draw_mask(m)
    contact = (m.geom_contype | m.geom_conaffinity) != 0
    print(
        label,
        "geoms",
        m.ngeom,
        "draw",
        mask.sum(),
        "contact",
        contact.sum(),
        "both",
        (mask & contact).sum(),
        "flex",
        m.nflex,
        "mocap",
        m.nmocap,
        "gravcomp",
        np.count_nonzero(m.body_gravcomp),
        "equality",
        m.neq,
    )
    for i in range(m.ngeom):
        g, b = m.geom(i), m.body(m.geom_bodyid[i])
        j = int(b.jntadr[0])
        joint = "fixed"
        if j >= 0:
            k = m.jnt_dofadr[j]
            joint = (
                f"{m.joint(j).name or j} {mj.mjtJoint(m.jnt_type[j]).name} "
                f"range={m.jnt_range[j].tolist() if m.jnt_limited[j] else 'free'} "
                f"frictionloss={m.dof_frictionloss[k]} damping={m.dof_damping[k]} "
                f"stiffness={m.jnt_stiffness[j]}"
            )
        print(
            i,
            b.name,
            g.name or f"geom#{i}",
            mj.mjtGeom(m.geom_type[i]).name,
            f"draw={int(mask[i])} contact={m.geom_contype[i]}/{m.geom_conaffinity[i]}",
            f"kg={b.mass[0]:g}",
            joint,
            "xyz",
            *m.geom_pos[i],
            "size",
            *m.geom_size[i],
        )


def bodies(m):
    return {
        m.body(m.jnt_bodyid[j]).name: int(m.jnt_qposadr[j])
        for j in range(m.njnt)
        if m.jnt_type[j] == mj.mjtJoint.mjJNT_FREE
    }


def probes():
    # Isolated initial conditions and force tests, never in the winning trial.
    r = build(0, record=False)
    free = bodies(r.m)
    for q in free.values():
        r.d.qpos[q + 2] += 0.02
    before = r.d.qpos.copy()
    mj.mj_forward(r.m, r.d)
    r.wait(0.35)
    print(
        "drop_mm",
        {
            k: round(float(1000 * (before[q + 2] - r.d.qpos[q + 2])), 3)
            for k, q in free.items()
        },
    )
    for joint, load in [
        ("travel", 1),
        ("angle", 0.025),
        ("plunger", 3.2),
        ("pour_slide", 1),
        ("slide", 1.5),
        ("shutter", 0.7),
    ]:
        if mj.mj_name2id(r.m, mj.mjtObj.mjOBJ_JOINT, joint) < 0:
            continue
        r = build(0, record=False)
        r.d.qfrc_applied[r.m.joint(joint).dofadr[0]] = load
        r.wait(1.8)
        print(
            "force_probe",
            joint,
            load,
            "N_or_Nm",
            float(r.d.joint(joint).qpos[0]),
            {
                k: float(r.d.joint(k).qpos[0])
                for k in ("tilt0", "tilt1", "pour_tilt")
                if mj.mj_name2id(r.m, mj.mjtObj.mjOBJ_JOINT, k) >= 0
            },
        )


def geometry(m, mask):
    groups = defaultdict(list)
    for i in np.where(mask)[0]:
        if m.geom_type[i] == mj.mjtGeom.mjGEOM_MESH:
            continue
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, m.geom_quat[i])
        groups[m.body(m.geom_bodyid[i]).name].append(
            (m.geom_pos[i], rot, m.geom_size[i], m.geom_type[i])
        )
    return groups


def hit(geoms, origin, direction):
    ts = (mj.mju_rayGeom(p, R, s, origin, direction, kind) for p, R, s, kind in geoms)
    return min((t for t in ts if t >= 0), default=None)


def check(r, visual):
    m, d = r.m, r.d
    free = bodies(m)
    freeq = np.array(list(free.values()))[:, None] + np.arange(3)
    previous = d.qpos[freeq]
    names = [m.body(k).name for k in m.geom_bodyid]
    ids = [m.geom(i).name or names[i] for i in range(m.ngeom)]
    shapes = geometry(visual, draw_mask(visual))
    physical = geometry(m, (m.geom_contype | m.geom_conaffinity) != 0)
    # Extra centerline probes run in the local frame of one body.
    for name, xyz in [
        ("wrench", (-0.174, 0.0, 0.1)),
        ("cup", (0.0, 0.0, 0.1)),
        ("world", (0.038, -0.359, 0.15)),
    ]:
        if name in shapes and (name != "world" or "battery" in free):
            print(
                "vertical_ray",
                name,
                "contact_visual_m",
                *(
                    hit(g[name], np.array(xyz), np.array([0.0, 0.0, -1.0]))
                    for g in (physical, shapes)
                ),
            )
    if "wrench" in free:
        for i in range(m.ngeom):
            if "_bar" in ids[i] or ids[i].startswith("bar"):
                p = m.geom_pos[i] - [0.05, 0, 0]
                print(
                    "bar_ray",
                    ids[i],
                    "contact_visual_m",
                    *(
                        hit(g["world"], p, np.array([1.0, 0.0, 0.0]))
                        for g in (physical, shapes)
                    ),
                )
    max_step = np.zeros(len(free))
    peak = d.qpos.copy()
    depth = [0.0, 0.0, "", ""]
    misses, hits, pairs = Counter(), defaultdict(list), Counter()
    unsupported, high = Counter(), Counter()
    gaps, current = Counter(), Counter()
    after = r.after_step

    def inspect(action):
        nonlocal previous
        after(action)
        xyz = d.qpos[freeq]
        delta = np.linalg.norm(xyz - previous, axis=1)
        previous = xyz
        for i in np.where(delta > 0.01)[0]:
            print(
                "step_above_10mm", round(d.time, 5), list(free)[i], round(delta[i], 6)
            )
            delta[i] = 0
        np.maximum(max_step, delta, out=max_step)
        np.maximum(peak, d.qpos, out=peak)
        touched = set()
        for c in d.contact:
            i, j = c.geom1, c.geom2
            if c.dist < depth[0]:
                depth[:] = [c.dist * 1.0, round(d.time, 5), ids[i], ids[j]]
            if "finger" in names[j]:
                i, j = j, i
            if "finger" not in names[i]:
                continue
            name = names[j]
            touched.add(name)
            if r.frames % 25 or not shapes.get(name) or name == "world":
                continue
            pairs[ids[i], ids[j]] += 1
            b = m.geom_bodyid[j]
            Rt = d.xmat[b].reshape(3, 3).T
            u = Rt @ c.frame[:3] * (1 if i == c.geom1 else -1)
            p = Rt @ (c.pos - d.xpos[b]) - 0.010 * u
            t, v = hit(physical[name], p, u), hit(shapes[name], p, u)
            if t is None or v is None:
                misses[name] += 1
            else:
                hits[name].append(abs(t - v) * 1000)
        for k, z in zip(free, xyz[:, 2]):
            if z > 0.06:
                high[k] += 1
                unsupported[k] += int(k not in touched)
            current[k] = current[k] + 1 if z > 0.06 and k not in touched else 0
            gaps[k] = max(gaps[k], current[k])

    r.after_step = inspect
    win(r)
    assert r.game.completed
    print("win", r.frames, "steps", round(d.time, 5), "s", "min_contact_m", depth)
    print(
        "largest_step_mm_under_10", dict(zip(free, (1000 * max_step).round(4).tolist()))
    )
    print(
        "high_steps", dict(high), "no_fingers", dict(unsupported), "longest", dict(gaps)
    )
    print(
        "joint_max",
        {
            m.joint(j).name: round(float(peak[m.jnt_qposadr[j]]), 6)
            for j in range(m.njnt)
            if m.jnt_limited[j]
        },
    )
    print("sampled_finger_pairs", dict(pairs))
    for k in sorted(set(hits) | set(misses)):
        a = hits[k]
        print(
            "rays",
            k,
            len(a),
            "miss",
            misses[k],
            "over_or_equal_3mm",
            sum(t >= 3 for t in a),
            "median_max_mm",
            np.round([np.median(a), max(a)], 3) if a else None,
        )


if __name__ == "__main__":
    robot = build(0, record=False)
    camera = model(0, True)
    update(camera, robot.game.view())
    dump(robot.m, "dynamics")
    dump(camera, "camera")

    def contacts(m):
        return Counter(
            (
                m.body(m.geom_bodyid[i]).name,
                m.geom(i).name,
                int(m.geom_type[i]),
                tuple(np.round(m.geom_pos[i], 6)),
                tuple(np.round(m.geom_size[i], 6)),
                tuple(np.round(m.geom_quat[i], 6)),
                int(m.geom_contype[i]),
                int(m.geom_conaffinity[i]),
            )
            for i in range(m.ngeom)
            if m.geom_contype[i] or m.geom_conaffinity[i]
        )

    print("matching_contact_descriptors", contacts(robot.m) == contacts(camera))
    print(
        "arm_kg",
        sum(
            robot.m.body(n).mass[0]
            for n in [f"link{i}" for i in range(8)]
            + ["hand", "left_finger", "right_finger"]
        ),
    )
    probes()
    check(robot, camera)
