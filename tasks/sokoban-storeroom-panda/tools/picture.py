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

VIEWS = {  # the point it looks at, from the doorway; distance, direction, and height angle in degrees
    "room": ((-0.7, 0, 0.2), 11.5, 90, -58),
    "handle": ((-0.65, 0, 0.92), 1.0, 30, -18),
    "work": ((-0.9, 0, 0.5), 3.3, 50, -22),
}
WIDE, HIGH = 1280, 720
NEAR = 0.02  # m, what is closer to a camera is not drawn


class Painter:
    """Draws the poses of one trial into a picture that is used again and again."""

    def __init__(self, model):
        self.model, self.data = model, mujoco.MjData(model)
        model.vis.map.znear = NEAR / model.stat.extent  # MuJoCo measures it in sizes of the whole hall, and then the arm in front of the camera is cut open
        self.renderer = Renderer(mjrf.Context(mjrf.ContextConfig(graphics_api=mjrf.GraphicsApi.GRAPHICS_API_VULKAN)))
        self.room = ModelScene(self.renderer.context, model, self.renderer.scene("room"))
        self.picture = np.zeros((HIGH, WIDE, 3), np.uint8)
        self.renderer.target("picture", self.picture)
        self.scene, self.option, self.camera = mujoco.MjvScene(model, 2000), mujoco.MjvOption(), mujoco.MjvCamera()

    def draw(self, pose, at=None, distance=0, azimuth=0, elevation=0):
        """Without a point to look at it shows what the camera of the robot sees."""
        self.data.qpos[:] = pose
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


def main(plan, seed, seconds, out, plain=""):
    seed, out = int(seed), Path(out)
    rows = np.load(FOLDER / "recordings" / f"{plan}-{seed}.npz")["rows"]
    level = make(seed)
    painter = Painter(build(level, plain == "plain"))
    pose = rows[min(np.searchsorted(rows[:, 0], float(seconds)), len(rows) - 1), 1:]
    out.mkdir(parents=True, exist_ok=True)
    for name, (at, *view) in VIEWS.items():
        painter.draw(pose, np.add((*level.places[0], 0), at), *view).save(out / f"{name}.png")
    painter.draw(pose).save(out / "robot.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
