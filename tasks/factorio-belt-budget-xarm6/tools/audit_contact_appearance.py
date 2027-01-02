"""Compare 2,000 independently sampled camera-mesh/Bullet rays per carried object."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pybullet as p

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from env.visuals import part_primitives


def faces(v, triangles):
    return np.asarray(v, float)[np.asarray(triangles)]


def obj_mesh(name):
    v, triangles = [], []
    for line in (Path(__file__).resolve().parents[1] / "env" / "models" / f"{name}.obj").read_text().splitlines():
        data = line.split()
        if data[0] == "v":
            v.append(np.array(data[1:], dtype=float) * [0.7667, 0.7778, 1])
        if data[0] == "f":
            ids = [int(word.split("/")[0])-1 for word in data[1:]]
            triangles.extend((ids[0], a, b) for a, b in zip(ids[1:], ids[2:]))
    return faces(v, triangles)


def visual_mesh(name):
    out = []
    for kind, center, half, radius, length, _, rotation in part_primitives(name):
        if kind == p.GEOM_BOX:
            v = np.asarray([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) * half
            n = 4
        else:
            n = 64
            ring = [(radius * math.cos(i*math.tau/n), radius * math.sin(i*math.tau/n)) for i in range(n)]
            v = np.asarray([(x, y, z) for z in (-length/2, length/2) for x, y in ring])
        triangles = [(0, i, i+1) for i in range(1, n-1)] + [(n, n+i, n+i+1) for i in range(1, n-1)]
        for i in range(n):
            j = (i+1) % n
            triangles += [(i, j, n+i), (j, n+j, n+i)]
        matrix = np.asarray(p.getMatrixFromQuaternion(rotation)).reshape(3, 3)
        out.extend(faces(v @ matrix.T + center, triangles))
    return np.asarray(out)


def mesh_depth(starts, ends, mesh):
    """First visible triangle intersection; two-sided to match actual solids."""
    a = mesh[:, 0]
    e1, e2 = mesh[:, 1]-a, mesh[:, 2]-a
    directions = ends-starts
    output = []
    for start, direction in zip(starts, directions):
        h = np.cross(direction, e2)
        det = np.einsum("ij,ij->i", e1, h)
        valid = np.abs(det) > 1e-10
        inv = np.divide(1, det, out=np.zeros_like(det), where=valid)
        s = start-a
        u = inv * np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = inv * (q @ direction)
        distance = inv * np.einsum("ij,ij->i", e2, q)
        mask = valid & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (distance > 0) & (distance < 1)
        output.append(np.min(distance[mask]) if np.any(mask) else np.nan)
    return np.asarray(output)


def summarize(starts, ends, visible, collision, limit_mm):
    hits = np.isfinite(visible) & np.isfinite(collision)
    delta = (visible[hits]-collision[hits])*np.linalg.norm((ends-starts)[hits],axis=1)*1000
    return {"rays":len(starts),"both_hit":int(hits.sum()),"hit_disagreement":int((np.isfinite(visible) ^ np.isfinite(collision)).sum()),
            "collision_early_over_limit":int((delta>limit_mm).sum()),
            "absolute_over_limit":int((np.abs(delta)>limit_mm).sum()),"limit_mm":limit_mm,
            "p95_absolute_mm":round(float(np.quantile(np.abs(delta),.95)),3),
            "max_absolute_mm":round(float(np.amax(np.abs(delta))),3)}


def main():
    rng=np.random.default_rng(20517)
    n=1000
    t=rng.uniform(0,math.tau,n)
    direction=np.c_[np.cos(t),np.sin(t),np.zeros(n)]
    tangent=np.c_[-np.sin(t),np.cos(t),np.zeros(n)]
    origin=tangent*rng.uniform(-.018,.018,(n,1))
    origin[:,2]=rng.uniform(-.0229,.016,n)
    side=(origin+.12*direction,origin-.12*direction)
    direction=rng.normal(size=(n,3)); direction/=np.linalg.norm(direction,axis=1,keepdims=True)
    origin=rng.uniform(-.012,.012,(n,3))
    general=(origin+.12*direction,origin-.12*direction)
    client=p.connect(p.DIRECT)
    try:
        # Read the collision-shape construction used by the live scene. All five
        # variants share it; actual contact traces are reviewed separately.
        from env.factory import Factory
        sim=Factory(41)
        try:
            probe=sim.call("createMultiBody",0,sim.part_collision,-1,(0,0,4))
            desc=sim.call("getCollisionShapeData",probe,-1)[0]
            def depth(origins,destinations):
                offset=np.array([0,0,4])
                rays=sim.call("rayTestBatch",(origins+offset).tolist(),(destinations+offset).tolist(),numThreads=1)
                return np.asarray([r[2] if r[0]==probe else np.nan for r in rays])
            bands={}
            for kind in ("ore","coal","plate","gear","belt"):
                mesh=obj_mesh(kind) if kind in ("ore","coal") else visual_mesh(kind)
                bands[kind]={}
                for label,rays,limit in (("grasp_band",side,3),("body_all_angles",general,10)):
                    bands[kind][label]=summarize(*rays,mesh_depth(*rays,mesh),depth(*rays),limit)
            report={"objects":bands,"collision_shape_dimensions_m":desc[3],
                    "note":"Mesh-ray discrepancy is checked separately from trajectories. An irregular display top is not an exact collision cast; jaws grip the common cylinder."}
            print(json.dumps(report,indent=2))
            for band in bands.values():
                for result in band.values():
                    assert result["hit_disagreement"]==0 and result["absolute_over_limit"]==0,result
        finally:
            sim.close()
    finally:
        p.disconnect(physicsClientId=client)


if __name__=="__main__":
    main()
