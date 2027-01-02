"""Render recorded poses from the first actual pickup on evaluation seed 6."""

import argparse
from pathlib import Path
from shutil import copyfile

import mujoco as mj
import numpy as np
from PIL import Image

from env.layout import OFFSET, X, Z, layout
from env.optics import render
from env.sim import Sim, Tools


def view(target, distance, azimuth, elevation):
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.lookat[:] = target
    cam.distance = distance
    cam.azimuth = azimuth
    cam.elevation = elevation
    return cam


def sync_reset_views(out):
    """Keep the original public URLs in sync with the two reset views."""
    copyfile(out / "greenhouse.jpg", out.parent / "greenhouse.jpg")
    copyfile(out / "robot.png", out.parent / "start.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--width", type=int, choices=(640, 960, 1280, 1920), default=1920)
    ap.add_argument("--samples", type=int, default=4)
    args = ap.parse_args()
    out = Path("media/preview")
    out.mkdir(exist_ok=True, parents=True)
    s = Sim(layout(6), visual=True)
    m, d = s.m, s.d
    y = s.beds[2][0]
    target = (X, y - OFFSET, Z + 0.101)
    with np.load("dataset/win-6.npz", allow_pickle=False) as data:
        import json

        from env.plots import indicate

        events = json.loads(str(data["events"]))
        ticks = data["tick"]
        yields = data["units"]
        poses = data["qpos"]
        high = poses[:, m.jnt_qposadr[m.body("crop2").jntadr[0]] + 2] > Z + 0.16
        lifted = int(np.flatnonzero(high & data["bilateral"][:, 2])[0])
        print("Recorded lift", lifted, float(data["tick"][lifted] / 100))
    with mj.Renderer(m, args.width * 9 // 16, args.width, max_geom=5000) as r:
        for name, camera in [
            ("greenhouse", "row"),
            ("start", "robot"),
            ("bench", view((0.48, -0.30, 0.69), 1.17, 32, -17)),
            ("vine", view(target, 0.39, 34, -12)),
            ("approach", "robot"),
            ("aisle", view((0.35, -0.04, 0.69), 1.79, 43, -16)),
            ("gripper", view((0.46, y - 0.062, 0.779), 0.54, 37, -13)),
        ]:
            # Vine and start show reset. The four work views share one sample.
            d.qpos[:] = poses[0 if name in ("vine", "start", "greenhouse") else lifted]
            at = 0 if name in ("vine", "start", "greenhouse") else lifted
            picked = {
                e["plot"]
                for e in events
                if e["event"] == "harvest" and e["t"] <= ticks[at] / 100
            }
            indicate(m, yields[at], picked, set())
            mj.mj_forward(m, d)
            r.update_scene(d, camera=camera)
            frame = render(r, args.samples)
            Image.fromarray(frame).save(
                out / (name + ".jpg"), quality=96, subsampling=0
            )
            print(name, r.scene.ngeom, flush=True)
    # Preserve the actual policy input at its native resolution and sampling rate.
    with mj.Renderer(m, 360, 640, max_geom=5000) as r:
        r.update_scene(d, camera="robot")
        Image.fromarray(render(r, 4)).save("media/robot.png")
    robot = Sim(layout(6))
    try:
        Image.fromarray(Tools(robot).observe()["rgb"]).save(out / "robot.png")
    finally:
        if robot.renderer is not None:
            robot.renderer.close()
    sync_reset_views(out)


if __name__ == "__main__":
    main()
