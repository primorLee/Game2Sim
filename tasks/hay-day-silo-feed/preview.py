"""Player and tool views of one recorded trial, without changing any body pose."""

import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from env.mill import status
from env.optics import render
from env.rules import HZ
from env.scene import build


def main(seed, samples):
    path = Path(f"recordings/win-{seed}.npz")
    with np.load(path, allow_pickle=False) as d:
        cfg = json.loads(str(d["layout"]))
        poses = d["qpos"]
        # One sample for every camera. Require a real two-finger lift.
        lifts = (d["action"] == "lift") & d["bilateral"].any(axis=1)
        frame = int(np.flatnonzero(lifts)[6])
        slot = int(np.flatnonzero(d["bilateral"][frame]).item())
        seconds = d["tick"][frame] / HZ
        gauges = list(zip(d["wheat"], d["corn"], d["queued"]))
    m = build(cfg)
    out = Path("media/preview")
    out.mkdir(exist_ok=True, parents=True)
    sim = mj.MjData(m)
    sim.qpos[:] = poses[frame]
    mj.mj_forward(m, sim)
    focus = sim.body(f"packet{slot}").xpos.copy()
    # Aim only the review camera. The wrist and station optics stay unchanged.
    cam = m.cam("closeup")
    cam.pos[:] = focus + [0.072, -0.218, 0.036]
    axis = cam.pos - (focus + [0, 0, 0.009])
    axis /= np.linalg.norm(axis)
    right = np.cross([0, 0, 1], axis)
    right /= np.linalg.norm(right)
    mj.mju_mat2Quat(
        cam.quat, np.column_stack((right, np.cross(axis, right), axis)).ravel()
    )
    cam.fovy[0] = 30
    mj.mj_forward(m, sim)
    status(m, *gauges[frame])
    print(
        f"Seed {seed}, sample {frame}, {seconds:.2f} s, slot {slot}, {cfg['crops'][slot]}"
    )
    size = (1080, 1920) if samples > 2 else (540, 960)
    with mj.Renderer(m, *size, max_geom=2200) as r:
        for camera in (
            "front",
            "detail",
            "closeup",
            "overview",
            "wrist",
            "scale_view",
            "station",
        ):
            r.update_scene(sim, camera=camera)
            image = Image.fromarray(render(r, samples=samples))
            image.save(out / (camera + ".jpg"), quality=95, subsampling=0)
            print(camera, int(frame), flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
