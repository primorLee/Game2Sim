"""Run in any installed task with one win-400.jsonl.gz argument."""

import gzip
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path.cwd()))
from env.arm import FINGERS
from env.layout import layout
from env.scene import build

model = build(layout(400))
data = mj.MjData(model)
with gzip.open(sys.argv[1]) as recording:
    for line in recording:
        sample = json.loads(line)
        for event in sample["events"]:
            if event["event"] != "grasp":
                continue
            data.qpos[:] = sample["q"]
            mj.mj_forward(model, data)
            cup = model.body("cup" + str(event["portion"])).id
            for name in FINGERS:
                finger = model.body(name).id
                points = []
                vectors = []
                loads = []
                for con in data.contact:
                    a, b = model.geom_bodyid[con.geom]
                    if {a, b} != {cup, finger} or con.efc_address < 0:
                        continue
                    load = data.efc_force[con.efc_address]
                    if load < 0.005:
                        continue
                    points.append(con.pos.copy())
                    vectors.append(con.frame[:3].copy() * (1 if a == cup else -1))
                    loads.append(load)
                if not points:
                    print(event["t"], name, "no loaded contact at sampled time")
                    continue
                center = np.average(points, axis=0, weights=loads)
                normal = np.average(vectors, axis=0, weights=loads)
                normal /= np.linalg.norm(normal)
                origin = center - normal * 0.010
                hits = []
                for i in np.where(model.geom_bodyid == finger)[0]:
                    if (
                        model.geom_type[i] == mj.mjtGeom.mjGEOM_MESH
                        and model.geom_rgba[i, 3] > 0
                        and model.geom_group[i] != 3
                    ):
                        distance = mj.mj_rayMesh(model, data, i, origin, normal)
                        if distance >= 0:
                            hits.append(distance)
                offset = round(1000 * (min(hits) - 0.010), 3) if hits else "miss"
                print(event["t"], name, round(float(sum(loads)), 3), offset)
