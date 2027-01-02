"""Load recorded robot poses without advancing or repairing the simulation."""

import json
import numpy as np


def read(path):
    with np.load(path, allow_pickle=False) as f:
        d = {k: f[k] for k in f.files}
    report = json.loads(str(d["report"]))
    d["t"] = d["step"] * report["events"][0]["dt_s"]
    for n, k in (("xyz", 5000.0), ("xyzw", 32000.0), ("balls", 5000.0), ("q", 8000.0)):
        d[n] = np.cumsum(d[n], axis=0, dtype=np.int16).astype(float) / k
    d["links"] = np.concatenate((d.pop("xyz"), d.pop("xyzw")), axis=-1)
    return d, report
