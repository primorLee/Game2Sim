"""Compact, pickle-free replay at 20 Hz with the final sample at the exact end."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def save(sim, plan, seed, off):
    tag = '-'.join([plan,*sorted(off),str(seed)])
    path = ROOT / 'recordings' / (tag + '.npz')
    path.parent.mkdir(exist_ok=True)
    ticks,qpos,qvel,ctrl,skills,score,contacts,units,grip = zip(*sim.frames)
    m = sim.m
    np.savez_compressed(path, seed=seed, plan=plan, disabled=','.join(sorted(off)),
                        beds=sim.beds, tick=np.array(ticks,dtype='i2'),
                        qpos=np.array(qpos,dtype='f4'), qvel=np.array(qvel,dtype='f4'),
                        ctrl=np.array(ctrl,dtype='f4'), action=skills, score=score, units=units,
                        lift_ticks=grip, events=json.dumps(sim.game.events),
                        camera_pos=m.cam_pos, camera_quat=m.cam_quat, camera_parent=m.cam_bodyid,
                        contact_pairs=np.concatenate(contacts).astype('i2'),
                        contact_offsets=np.cumsum([0]+[len(c) for c in contacts]),
                        geom_bodies=m.geom_bodyid,
                        bodies=[m.body(i).name for i in range(m.nbody)])
