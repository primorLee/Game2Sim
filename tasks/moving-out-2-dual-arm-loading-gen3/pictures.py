"""Render reviewer views and the live callback images from a single saved trial."""

import argparse
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw

from env.arm import MODEL, NAMES
from env.rules import Game
from env.scene import scene
from env.tools import VIEWS, Cameras, stay, visible
from film import font, read


def render(path, out):
    out.mkdir(parents=True, exist_ok=True)
    meta, ts, qpos, _ = read(path)
    assert meta["robot"] == MODEL
    m = scene(True)
    data = mj.MjData(m)

    def pose(sec):
        j = int(np.argmin(abs(ts - sec)))
        data.qpos[:] = qpos[j]
        mj.mj_forward(m, data)
        return j

    def shot(label, sec, lookat, angle, distance, elevation):
        j = pose(sec)
        cam = mj.MjvCamera()
        cam.type = mj.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = lookat
        cam.azimuth = angle
        cam.distance = distance
        cam.elevation = elevation
        view.update_scene(data, camera=cam, scene_option=visible())
        Image.fromarray(view.render()).save(
            out / (label + ".jpg"), quality=95, subsampling=0
        )
        print(label, ts[j])

    with mj.Renderer(m, width=1440, height=900, max_geom=3000) as view:
        shot("scene", 0, (0.0, -0.88, 0.64), 97, 6.69, -38)
        shot("close", 1.80, (-0.155, qpos[0, 25], 0.762), 74, 1.08, -27)
        j = int(np.argmin(abs(qpos[:, 25] - 0.045)))
        shot("carry", ts[j], (0.0, qpos[j, 25], 0.91), 101, 3.35, -22)
        push = next(e["t"] for e in meta["events"] if e.get("phase") == "push")
        shot("push", push + 1.65, (0.0, 3.09, 0.77), 82, 1.84, -26)
        shot("finish", ts[-1], (0.0, 2.04, 0.93), 90, 3.26, -32)
    cameras = Cameras()

    def observe(obs):
        grid = Image.new("RGB", (968, 716), "#101c28")
        d = ImageDraw.Draw(grid)
        for n, key in enumerate(VIEWS):
            x, y = (n % 2) * 488, (n // 2) * 360
            grid.paste(Image.fromarray(obs["rgb"][key]), (x, y + 34))
            d.text(
                (x + 10, y + 7),
                ("LEFT" if n < 2 else "RIGHT")
                + "  /  "
                + ("WRIST" if n % 2 else "MAST")
                + "     "
                + NAMES[MODEL],
                font=font(16),
                fill="#cfede5",
            )
        grid.save(out / "onboard.jpg", quality=95, subsampling=0)
        return stay(obs)

    try:
        j = pose(1.80)
        with np.load(path, allow_pickle=False) as z:
            cameras.act(observe, qpos[j], z["qvel"][j], Game(), int(z["k"][j]))
    finally:
        cameras.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    cli.add_argument("--out", type=Path, default=Path("media"))
    args = cli.parse_args()
    render(args.file, args.out)
