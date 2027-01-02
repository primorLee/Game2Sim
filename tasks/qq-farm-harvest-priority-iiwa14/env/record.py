"""Compact, pickle-free replay at 20 Hz with the final sample at the exact end."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def save(sim, plan, seed, off):
    tag = "-".join([plan, *sorted(off), str(seed)])
    path = ROOT / "recordings" / (tag + ".npz")
    path.parent.mkdir(exist_ok=True)
    ticks, qpos, qvel, ctrl, skills, score, contacts, units, grip = zip(*sim.frames)
    m = sim.m
    held = np.zeros((len(contacts), 5), dtype=bool)
    for frame, pairs in enumerate(contacts):
        touches = [set() for _ in range(5)]
        for a, b in pairs:
            if a in sim.fruit:
                touches[sim.fruit[a]].add(m.geom_bodyid[b])
            if b in sim.fruit:
                touches[sim.fruit[b]].add(m.geom_bodyid[a])
        held[frame] = [all(f in group for f in sim.fingers) for group in touches]
    np.savez_compressed(
        path,
        seed=seed,
        plan=plan,
        disabled=",".join(sorted(off)),
        beds=sim.beds,
        tick=np.array(ticks, dtype="i2"),
        qpos=np.array(qpos, dtype="f8"),
        qvel=np.array(qvel, dtype="f4"),
        ctrl=np.array(ctrl, dtype="f4"),
        action=skills,
        score=score,
        units=units,
        lift_ticks=grip,
        bilateral=held,
        joint_names=[m.joint(i).name for i in range(m.njnt)],
        qpos_addresses=m.jnt_qposadr,
        geom_names=[m.geom(i).name for i in range(m.ngeom)],
        events=json.dumps(sim.game.events),
        camera_pos=m.cam_pos,
        camera_quat=m.cam_quat,
        camera_parent=m.cam_bodyid,
        contact_pairs=np.concatenate(contacts).astype("i2"),
        contact_offsets=np.cumsum([0] + [len(c) for c in contacts]),
        geom_bodies=m.geom_bodyid,
        bodies=[m.body(i).name for i in range(m.nbody)],
    )
