"""Draws one moment of a recorded trial from fixed views, with the renderer Filament of MuJoCo. Nothing is played again.

    python tools/picture.py <plan> <seed> <seconds> <folder> [plain]

Writes <view>.png for each view. `plain` draws the boxes without the finished look. Needs Python 3.12, pillow, a graphics card with
Vulkan, and the recording of the trial in recordings/.
"""

import sys
from pathlib import Path

import mujoco
import numpy as np
from mujoco import mjrf
from mujoco.rendering.filament.model_scene import ModelScene
from mujoco.rendering.filament.renderer import Renderer, View
from PIL import Image

FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FOLDER))

from env.level import make  # noqa: E402
from env.scene import build  # noqa: E402
from env.trial import crates_of  # noqa: E402

VIEWS = {  # the point it looks at, from the doorway; distance, direction, and height angle in degrees
    "hall": ((-0.35, 0, 0.6), 3.1, 38, -20),
    "above": ((-0.15, 0, 0.5), 3.4, -42, -38),
    "lamps": ((-0.6, 0, 1.4), 7.5, 30, -12),
}
WIDE, HIGH = 1280, 720


def main(plan, seed, seconds, out, plain=""):
    seed, out = int(seed), Path(out)
    rows = np.load(FOLDER / "recordings" / f"{plan}-{seed}.npz")["rows"]
    level = make(seed, crates_of(seed))
    model = build(level, plain == "plain")
    data = mujoco.MjData(model)
    data.qpos[:] = rows[min(np.searchsorted(rows[:, 0], float(seconds)), len(rows) - 1), 1:]
    mujoco.mj_forward(model, data)
    renderer = Renderer(mjrf.Context(mjrf.ContextConfig(graphics_api=mjrf.GraphicsApi.GRAPHICS_API_VULKAN)))
    drawn = ModelScene(renderer.context, model, renderer.scene("room"))  # the room is empty again as soon as this is gone
    drawn.update(data)
    picture = np.zeros((HIGH, WIDE, 3), np.uint8)
    renderer.target("picture", picture)
    scene, option, camera = mujoco.MjvScene(model, 2000), mujoco.MjvOption(), mujoco.MjvCamera()
    out.mkdir(parents=True, exist_ok=True)
    for name, (at, camera.distance, camera.azimuth, camera.elevation) in VIEWS.items():
        camera.lookat[:] = level.places[0][0] + at[0], level.places[0][1] + at[1], at[2]
        mujoco.mjv_updateScene(model, data, option, None, camera, mujoco.mjtCatBit.mjCAT_ALL, scene)
        renderer.render([View("room", "picture", camera=mujoco.mjv_averageCamera(*scene.camera))])
        if picture.std() < 2:
            sys.exit(f"the picture {name} is empty")
        Image.fromarray(picture).save(out / f"{name}.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
