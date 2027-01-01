"""Draws the workshop with the Filament renderer of MuJoCo.

    from look.view import View
    view = View(plan, wide=1280, high=720)
    picture = view.picture(data.qpos, "level")      # an array of high x wide x 3 bytes

Needs Python 3.12, because the renderer of MuJoCo 4.2.0 does. On a computer without a graphics card, set G2S_SOFTWARE=1. Then the processor draws, which is slow. G2S_API chooses
"opengl" or "vulkan", if the default does not work.
"""

import os
import sys

import mujoco
import numpy as np

from look.workshop import dress


def from_to(eye, at):
    """A free camera at `eye` that looks at `at`."""
    way = np.subtract(at, eye)
    camera = mujoco.MjvCamera()
    camera.type, camera.lookat, camera.distance = int(mujoco.mjtCamera.mjCAMERA_FREE), at, float(np.linalg.norm(way))
    camera.azimuth = float(np.degrees(np.arctan2(way[1], way[0])))
    camera.elevation = float(np.degrees(np.arcsin(way[2] / camera.distance)))
    return camera


class View:
    def __init__(self, plan, wide, high):
        self.plan, self.wide, self.high = plan, wide, high
        self.model = dress(plan).compile()
        self.data = mujoco.MjData(self.model)
        self.drawer, self.pixels = None, {}

    def pose(self, qpos):
        self.data.qpos[:] = qpos
        mujoco.mj_kinematics(self.model, self.data)
        mujoco.mj_camlight(self.model, self.data)

    def picture(self, qpos, camera, size=None):
        """`camera` is the name of a camera of the level, or an MjvCamera. `size` is (wide, high), if not that of the view."""
        if self.drawer is None:
            self.start()
        self.pose(qpos)
        self.seen.update(self.data)
        from mujoco.rendering.filament.renderer import View as Shot

        eye = camera
        if isinstance(camera, str):
            eye = mujoco.MjvCamera()
            eye.type, eye.fixedcamid = int(mujoco.mjtCamera.mjCAMERA_FIXED), self.model.camera(camera).id
        wide, high = size or (self.wide, self.high)
        name = f"{wide} x {high}"
        if name not in self.pixels:
            self.pixels[name] = np.zeros((high, wide, 3), np.uint8)
            self.drawer.target(name, self.pixels[name])
        self.drawer.render([Shot(scene="workshop", target=name, camera=mujoco.mjv_camera2GLCamera(self.model, self.data, eye))])
        return self.pixels[name].copy()

    def start(self):
        if sys.version_info < (3, 12):
            raise SystemExit(f"Pictures need Python 3.12 or later, and this is {sys.version.split()[0]}. The trials run with 3.11 too.")
        from mujoco import mjrf
        from mujoco.rendering.filament.model_scene import ModelScene
        from mujoco.rendering.filament.renderer import Renderer

        config = mjrf.ContextConfig()
        config.software_rendering = os.environ.get("G2S_SOFTWARE") == "1"
        config.graphics_api = getattr(mjrf.GraphicsApi, "GRAPHICS_API_" + os.environ.get("G2S_API", "default").upper())
        context = mjrf.Context(config)
        self.drawer = Renderer(context)
        self.seen = ModelScene(context, self.model, self.drawer.scene("workshop"))
