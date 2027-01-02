"""Inspect the per-body translations of every recorded sample on a win."""

import gzip
import json

import numpy as np

from env.sim import Trip

with gzip.open("recordings/v8.1-rtx/win-0.jsonl.gz") as f:
    rows = [json.loads(line) for line in f]
dt = np.diff([r["t"] for r in rows])
xyz = np.array([r["bodies"] for r in rows])
assert np.isfinite(xyz).all() and (dt >= 0).all()
dist = np.linalg.norm(np.diff(xyz, axis=0), axis=2)
print(len(rows), dt.max().round(4), dist.max().round(5), rows[-1]["t"])
m = Trip(0, (), 0.002, None).m
for subset in (range(m.nbody), [m.body(f"case{j}").id for j in range(6)]):
    i, k = np.unravel_index(np.argmax(dist[:, subset]), dist[:, subset].shape)
    print(
        rows[i]["t"],
        rows[i]["action"],
        m.body(subset[k]).name,
        dist[i, subset[k]].round(5),
    )
