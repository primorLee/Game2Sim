"""Show the separate station operations at measured contact in the winning trial."""

import json
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from env.mill import status
from env.optics import render
from env.scene import build


def main():
    with np.load("dataset/win-1000.npz", allow_pickle=False) as file:
        data = dict(file)
    model = build(json.loads(str(data["layout"])))
    state = mj.MjData(model)
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.azimuth = 115
    camera.elevation = -24
    camera.distance = 0.59
    ops = [
        ("push", "shutter", ("shuttertrim", "shutterbar"), 0.074),
        ("pull", "latch", ("latchtrim", "latchbar"), 0.074),
        ("press", "travel", ("cap",), 0.009),
    ]
    offsets = data["contact_offsets"]
    pairs = data["contact_pairs"]
    with mj.Renderer(model, 540, 960, max_geom=5000) as r:
        for verb, joint, parts, target in ops:
            if verb == "press":
                camera.elevation = -49
                camera.azimuth = 64
            hits = []
            for i in np.flatnonzero(data["action"] == verb):
                names = data["geom_names"][pairs[offsets[i] : offsets[i + 1]]]
                if any(name in names for name in parts):
                    hits.append(i)
            column = model.joint(joint).qposadr[0]
            frame = min(hits, key=lambda i: abs(data["qpos"][i, column] - target))
            state.qpos[:] = data["qpos"][frame]
            mj.mj_forward(model, state)
            status(
                model, *[data[field][frame] for field in ("wheat", "corn", "queued")]
            )
            camera.lookat[:] = state.site("tcp").xpos
            r.update_scene(state, camera=camera)
            path = Path("media/preview") / (verb + ".jpg")
            Image.fromarray(render(r, 4)).save(path, quality=96, subsampling=0)
            print(
                verb,
                data["tick"][frame] / 400,
                "s",
                round(data["qpos"][frame, column] * 1000, 1),
                "mm",
            )


if __name__ == "__main__":
    main()
