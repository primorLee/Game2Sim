"""Compare the fourth admission in two real paired recordings, no retiming."""

import json
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw

from env.mill import status
from env.optics import render
from env.scene import build
from film import font


def main():
    out = Image.new("RGB", (1800, 880), "#142631")
    d = ImageDraw.Draw(out)

    def label(x, y, s, pt, ink="#f7f3e7"):
        d.text((x, y), s, font=font(pt), fill=ink, anchor="lm")

    label(36, 46, "Both silos are full. Only one mill can run.", 45)
    label(
        36,
        105,
        "Seed 1000    /    Fourth delivery    /    Two orders already queued    /    Recipe requires 2 wheat + 1 corn",
        24,
        "#b7cbd0",
    )
    for k, plan in enumerate(("win", "lose")):
        x = 36 + k * 879
        name = f"{plan}-1000.npz"
        path = Path("recordings") / name
        if not path.exists():
            path = Path("dataset") / name
        with np.load(path, allow_pickle=False) as f:
            cfg = json.loads(str(f["layout"]))
            idx = np.flatnonzero(f["admitted"].sum(axis=1) == 4)[0]
            w, c, n = (int(f[key][idx]) for key in ("wheat", "corn", "queued"))
            assert (w, c, n) == [(2, 2, 2), (4, 0, 2)][k]
            if k == 0:
                start = cfg
            assert cfg == start
            m = build(cfg)
            # A fixed review camera looks past the gripper at the four lamps.
            cam = m.cam("scale_view")
            cam.pos[:] = [0.165, 0.048, 0.142]
            axis = cam.pos - np.array([0.351, 0.286, 0.19])
            axis /= np.linalg.norm(axis)
            right = np.cross([0, 0, 1], axis)
            right /= np.linalg.norm(right)
            mj.mju_mat2Quat(
                cam.quat, np.column_stack((right, np.cross(axis, right), axis)).ravel()
            )
            cam.fovy[0] = 39
            sim = mj.MjData(m)
            sim.qpos[:] = f["qpos"][idx]
            mj.mj_forward(m, sim)
            status(m, w, c, n)
            with mj.Renderer(m, 480, 848, max_geom=2200) as r:
                r.update_scene(sim, camera="scale_view")
                out.paste(Image.fromarray(render(r, 4)), (x, 155))
            label(
                x,
                684,
                ("Corn first" if k == 0 else "Wheat first")
                + f"    /    {int(f['tick'][idx]) / 400:.2f} s",
                29,
                "#99edcc" if k == 0 else "#ffb58b",
            )
            for j in range(4):
                a = x + j * 213
                d.rounded_rectangle(
                    (a, 728, a + 201, 782),
                    radius=7,
                    fill="#d78343" if j < w else "#ffe046",
                )
                label(a + 56, 755, "Wheat" if j < w else "Corn", 25, "#132430")
            label(
                x,
                829,
                "The next press frees three spaces."
                if k == 0
                else "No corn in stock and no space for it.",
                27,
            )
    out.save("media/preview/choice.jpg", quality=95, subsampling=0)


if __name__ == "__main__":
    main()
