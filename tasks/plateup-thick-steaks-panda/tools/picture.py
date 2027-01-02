"""Draws one moment of a recorded trial, with the renderer Filament of MuJoCo. Nothing is played again.

    python tools/picture.py <recording> <seconds> <folder>

<recording> is the name of a file in recordings/ without its ending, such as win-0. Writes <view>.png for each view and robot.png, the
picture of the camera on the robot. Needs Python 3.12, what env/requirements.txt names, pillow, and a graphics card with Vulkan.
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
from env.world import paint  # noqa: E402

VIEWS = {  # the point it looks at, distance, direction, and height angle in degrees
    "room": ((0.3, 0.1, 0.45), 4.7, 90, -48),
    "counter": ((1.12, 0, 0.78), 1.9, 20, -32),
    "tables": ((-1.35, 0, 0.8), 2.5, 180, -22),
    "guests": ((-1.5, 0.8, 0.95), 1.15, 205, -14),
    "sink": ((1.12, None, 0.78), 0.85, 35, -38),
    "hobs": ((1.12, 0.3, 0.78), 0.75, 35, -35),
}
WIDE, HIGH = 1280, 720


class Painter:
    """Draws moments of one trial into a picture that is used again and again."""

    def __init__(self, seed):
        self.model = model = build(make(seed))
        self.data, self.steaks = mujoco.MjData(model), len(make(seed).steaks)
        self.renderer = Renderer(mjrf.Context(mjrf.ContextConfig(graphics_api=mjrf.GraphicsApi.GRAPHICS_API_VULKAN)))
        self.room = ModelScene(self.renderer.context, model, self.renderer.scene("room"))
        self.picture = np.zeros((HIGH, WIDE, 3), np.uint8)
        self.renderer.target("picture", self.picture)
        self.scene, self.option, self.camera = mujoco.MjvScene(model, 4000), mujoco.MjvOption(), mujoco.MjvCamera()

    def draw(self, pose, stages, dirt=(), at=None, distance=0, azimuth=0, elevation=0):
        """Without a point to look at it shows what the camera of the robot sees."""
        self.data.qpos[:] = pose
        paint(self.model, stages, dirt)
        mujoco.mj_forward(self.model, self.data)
        self.room.update(self.data)
        if at is None:
            self.camera.type, self.camera.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, self.model.camera("robot").id
        else:
            self.camera.type = mujoco.mjtCamera.mjCAMERA_FREE
            self.camera.lookat[:], self.camera.distance, self.camera.azimuth, self.camera.elevation = at, distance, azimuth, elevation
        mujoco.mjv_updateScene(self.model, self.data, self.option, None, self.camera, mujoco.mjtCatBit.mjCAT_ALL, self.scene)
        self.renderer.render([View("room", "picture", camera=mujoco.mjv_averageCamera(*self.scene.camera))])
        if self.picture.std() < 2:
            sys.exit("the picture is empty")
        return Image.fromarray(self.picture)


def main(name, seconds, out):
    saved, out = np.load(FOLDER / "recordings" / f"{name}.npz"), Path(out)
    rows, painter = saved["rows"], Painter(int(name.split("-")[1]))
    k = min(np.searchsorted(rows[:, 0], float(seconds)), len(rows) - 1)
    out.mkdir(parents=True, exist_ok=True)
    sink = make(int(name.split("-")[1])).brush[1]
    for view, (at, *way) in VIEWS.items():
        at = [sink if n is None else n for n in at]
        painter.draw(rows[k, 1:], saved["stages"][k], saved["dirt"][k], at, *way).save(out / f"{view}.png")
    painter.draw(rows[k, 1:], saved["stages"][k], saved["dirt"][k]).save(out / "robot.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
