"""Draws the booth with the Filament renderer of MuJoCo.

    from look.view import View
    view = View(plan, wide=1280, high=720)
    picture = view.picture(data.qpos, "desk", turn=0, marks=[])      # an array of high x wide x 3 bytes

On a computer without a graphics card, set G2S_SOFTWARE=1. Then the processor draws, which is slow. G2S_API chooses "opengl" or "vulkan",
if the default does not work.
"""

import os

import mujoco
import numpy as np

from look.booth import dress, ink_on


def from_to(eye, at):
    """A free camera at `eye` that looks at `at`."""
    way = np.subtract(at, eye)
    camera = mujoco.MjvCamera()
    camera.type, camera.lookat, camera.distance = int(mujoco.mjtCamera.mjCAMERA_FREE), at, float(np.linalg.norm(way))
    camera.azimuth = float(np.degrees(np.arctan2(way[1], way[0])))
    camera.elevation = float(np.degrees(np.arcsin(way[2] / camera.distance)))
    return camera


class View:
    """The booth while one traveller stands at the window. Each traveller has other papers, so each one needs a view of its own."""

    def __init__(self, plan, wide, high, turn=0, surroundings=True, small=None):
        self.wide, self.high, self.turn = wide, high, turn
        self.model = dress(plan, turn, surroundings, small).compile()
        self.data = mujoco.MjData(self.model)
        self.drawer, self.pixels = None, {}
        self.light = {}  # how many times as strong as in look/booth.py each light is: "sun", "sky light", and "lamps" for the rest

    def picture(self, qpos, camera, marks=(), size=None):
        """`camera` is the name of a camera of the level, or an MjvCamera. `size` is (wide, high), if not that of the view."""
        if self.drawer is None:
            self.start()
        ink_on(self.model, marks)
        self.data.qpos[:] = qpos
        mujoco.mj_kinematics(self.model, self.data)
        mujoco.mj_camlight(self.model, self.data)
        self.seen.update(self.data)
        for i in range(self.model.nlight if self.light else 0):
            name = self.model.light(i).name
            self.seen.get_light(i).set_intensity(float(self.model.light_intensity[i]) * self.light.get(name if name in ("sun", "sky light") else "lamps", 1.0))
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
        self.drawer.render([Shot(scene="booth", target=name, camera=mujoco.mjv_camera2GLCamera(self.model, self.data, eye))])
        return self.pixels[name].copy()

    def start(self):
        from mujoco import mjrf
        from mujoco.rendering.filament.model_scene import ModelScene
        from mujoco.rendering.filament.renderer import Renderer

        config = mjrf.ContextConfig()
        config.software_rendering = os.environ.get("G2S_SOFTWARE") == "1"
        config.graphics_api = getattr(mjrf.GraphicsApi, "GRAPHICS_API_" + os.environ.get("G2S_API", "default").upper())
        context = mjrf.Context(config)
        self.drawer = Renderer(context)
        self.seen = ModelScene(context, self.model, self.drawer.scene("booth"))
