"""Read the numeric export. No simulator, pickles or scene graph required."""

import json
from pathlib import Path
import numpy as np


def unpack(a):
    q = np.cumsum(a, axis=0, dtype="i2").astype("f4")
    q[..., :3] /= 5000
    q[..., 3:] /= 32000
    return q


def read(path):
    with np.load(Path(path), allow_pickle=False) as data:
        d = {k: data[k] for k in data.files}
    for k in ("report", "actions", "off"):
        d[k] = json.loads(str(d[k]))
    for k in ("links", "items"):
        d[k] = unpack(d[k])
    for k in ("q", "targets"):
        d[k] = d[k].cumsum(axis=0, dtype="f8")
    d["ledger"] = d["ledger"].cumsum(axis=0, dtype="i4")
    d["time"] = np.rint(d["step"] * 1000 * float(d["dt"])) / 1000
    return d
