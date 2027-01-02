"""Film inserts at 4 Hz, with explicit timestamps, and overview/detail stills."""

import sys
from pathlib import Path

if __name__ == "__main__" and sys.argv[1] == "render":
    from isaacsim import SimulationApp

    app = SimulationApp(
        {"headless": True, "multi_gpu": False, "renderer": "RayTracedLighting"}
    )

import numpy as np


def export(folder, plan, seed):
    from film import View, mj, shots

    view = View(seed)
    frames = []
    overviews = []
    for i, (r, _, _) in enumerate(shots(plan, seed)):
        if i % 5:
            continue
        view.data.time = r["t"]
        view.update(r["qpos"], r["damage"])
        camera = (
            "intake" if r["action"] in ("start", "scoop", "close", "lift") else "eyes"
        )
        frames.append(view.renderer.pose(view.data, camera))
        if i == 50:
            for look, dist, angle, pitch in [
                ((25, 0, 0.3), 38, 90, -58),
                ((0.345, 0, 0.91), 0.66, 146, -27),
            ]:
                c = mj.MjvCamera()
                c.lookat[:] = look
                c.distance, c.azimuth, c.elevation = dist, angle, pitch
                overviews.append(view.renderer.pose(view.data, c))
    np.save(folder / "insets.npy", frames)
    np.save(folder / "stills.npy", overviews)


def render(app, folder, art):
    from PIL import Image

    from env.isaac import Camera

    for sensor, stem in [(True, "insets"), (False, "stills")]:
        camera = Camera(app, folder, art, sensor)
        try:
            for i, pose in enumerate(np.load(folder / (stem + ".npy"))):
                image = camera.read(pose)
                Image.fromarray(image["rgb"][:, :, :3]).save(
                    folder / f"{stem}{i:04d}.jpg", quality=95, subsampling=0
                )
        finally:
            camera.close()


if __name__ == "__main__":
    if sys.argv[1] == "render":
        try:
            render(app, Path(sys.argv[2]), Path(__file__).resolve().parent / "env/art")
        finally:
            app.close()
    else:
        export(Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
