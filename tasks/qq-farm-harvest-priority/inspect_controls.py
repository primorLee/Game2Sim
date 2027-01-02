"""Show the separate station operations at measured contact in the winning trial."""

from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from env.layout import OFFSET, START, X, Z
from env.optics import render
from env.scene import build


def main():
    with np.load("dataset/win-6.npz", allow_pickle=False) as file:
        data = dict(file)
    model = build(data["beds"], True)
    state = mj.MjData(model)
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.azimuth = 38
    camera.elevation = -24
    camera.distance = 0.52
    ops = [
        ("push", "shield", ("guard_handle",), 0.076),
        ("press", "dispatch", ("start_key",), 0.010),
    ]
    offsets = data["contact_offsets"]
    pairs = data["contact_pairs"]
    with mj.Renderer(model, 540, 960, max_geom=5000) as r:
        for verb, joint, parts, target in ops:
            hits = []
            for i in np.flatnonzero(data["action"] == verb):
                names = data["geom_names"][pairs[offsets[i] : offsets[i + 1]]]
                if any(name in names for name in parts):
                    hits.append(i)
            column = model.joint(joint).qposadr[0]
            frame = min(hits, key=lambda i: abs(data["qpos"][i, column] - target))
            state.qpos[:] = data["qpos"][frame]
            mj.mj_forward(model, state)
            camera.lookat[:] = (X, START - OFFSET - 0.035, Z + 0.248)
            r.update_scene(state, camera=camera)
            path = Path("media/preview") / (verb + ".jpg")
            Image.fromarray(render(r, 4)).save(path, quality=96, subsampling=0)
            print(
                verb,
                data["tick"][frame] / 100,
                "s",
                round(data["qpos"][frame, column] * 1000, 1),
                "mm",
            )


if __name__ == "__main__":
    main()
