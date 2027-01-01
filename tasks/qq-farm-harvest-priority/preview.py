"""Render inspection views directly from the greenhouse model without stepping physics."""

import argparse
from pathlib import Path

import mujoco as mj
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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--width", type=int, choices=(640, 960, 1280, 1920), default=1920)
    ap.add_argument("--samples", type=int, default=16)
    args = ap.parse_args()
    out = Path("media/preview")
    out.mkdir(exist_ok=True, parents=True)
    s = Sim(layout(6), visual=True)
    m, d = s.m, s.d
    y = s.beds[2][0]
    target = (X, y - OFFSET, Z + 0.101)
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
            if name == "approach":
                d.qpos[0] = y
                mj.mj_forward(m, d)
            if name == "gripper":
                from env.motion import solve

                d.qpos[1:8] = solve(m, -OFFSET, 0.159)
                mj.mj_forward(m, d)
            r.update_scene(d, camera=camera)
            frame = render(r, args.samples)
            Image.fromarray(frame).save(
                out / (name + ".jpg"), quality=96, subsampling=0
            )
            print(name, r.scene.ngeom, flush=True)
    # Preserve the actual policy input at its native resolution and sampling rate.
    robot = Sim(layout(6))
    try:
        Image.fromarray(Tools(robot).observe()["rgb"]).save(out / "robot.png")
    finally:
        if robot.renderer is not None:
            robot.renderer.close()


if __name__ == "__main__":
    main()
