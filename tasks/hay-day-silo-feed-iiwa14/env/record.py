"""Sample the actual trajectory and preserve ragged contact pairs without pickle."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def save(s, plan, seed, off):
    path = ROOT / "recordings" / ("-".join([plan, *sorted(off), str(seed)]) + ".npz")
    path.parent.mkdir(exist_ok=True)
    ticks, q, v, u, skills, w, c, score, pairs, stored = zip(*s.frames)
    m = s.m
    grip = np.zeros((len(pairs), 5), dtype=bool)
    for k, contacts in enumerate(pairs):
        touching = [set() for _ in range(5)]
        for a, b in contacts:
            if a in s.index:
                touching[s.index[a]].add(m.geom_bodyid[b])
            if b in s.index:
                touching[s.index[b]].add(m.geom_bodyid[a])
        grip[k] = [s.fingers.issubset(t) for t in touching]
    np.savez_compressed(
        path,
        seed=seed,
        plan=plan,
        disabled=",".join(sorted(off)),
        layout=json.dumps(s.cfg),
        events=json.dumps(s.game.events),
        tick=ticks,
        sensor_columns="tick slot air touch rest down depth_or_height dx dy speed spin",
        sensors=np.asarray(s.evidence, "f4").reshape(-1, 11),
        # At near-zero separation float32 can change the active contact set.
        qpos=np.asarray(q, "f8"),
        qvel=np.asarray(v, "f4"),
        ctrl=np.asarray(u, "f4"),
        action=skills,
        wheat=w,
        corn=c,
        queued=score,
        admitted=[[i in row for i in range(5)] for row in stored],
        bilateral=grip,
        contact_pairs=np.concatenate(pairs).astype("i2"),
        contact_offsets=np.cumsum([0] + list(map(len, pairs))),
        camera_pos=m.cam_pos,
        camera_quat=m.cam_quat,
        camera_parent=m.cam_bodyid,
        geom_names=[m.geom(i).name for i in range(m.ngeom)],
        geom_bodies=m.geom_bodyid,
        bodies=[m.body(i).name for i in range(m.nbody)],
    )
