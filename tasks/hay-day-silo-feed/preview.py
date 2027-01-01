"""Player and tool views of one recorded trial, without changing any body pose."""

import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from env.mill import status
from env.optics import render
from env.scene import build


def main(seed, samples):
    path = Path(f"recordings/win-{seed}.npz")
    with np.load(path, allow_pickle=False) as d:
        cfg = json.loads(str(d["layout"]))
        poses = d["qpos"]
        actions = d["action"]
        gauges = list(zip(d["wheat"], d["corn"], d["queued"]))
    m = build(cfg)
    out = Path("media/preview")
    out.mkdir(exist_ok=True, parents=True)
    sim = mj.MjData(m)
    lift = np.flatnonzero(actions == "lift")[10]
    transport = np.flatnonzero(actions == "carry")[16]
    # The wrist view and the work view share the same simulation instant.
    size = (1080, 1920) if samples > 2 else (540, 960)
    with mj.Renderer(m, *size, max_geom=2200) as r:
        for camera, frame in [
            ("front", int(np.flatnonzero(actions == "grasp")[3])),
            ("detail", 0),
            ("fabric", 0),
            ("overview", transport),
            ("wrist", transport),
            ("scale_view", lift),
            ("station", 0),
        ]:
            sim.qpos[:] = poses[frame]
            mj.mj_forward(m, sim)
            status(m, *gauges[frame])
            r.update_scene(sim, camera=camera)
            image = Image.fromarray(render(r, samples=samples))
            image.save(out / (camera + ".jpg"), quality=95, subsampling=0)
            print(camera, int(frame), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
