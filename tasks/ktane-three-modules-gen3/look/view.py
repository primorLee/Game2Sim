"""Draws the workshop with the Filament renderer of MuJoCo.

    from look.view import View
    view = View(plan, wide=1280, high=720)
    picture = view.picture(data.qpos, world.shown(), "bench")      # an array of high x wide x 3 bytes

Needs Python 3.12, because the renderer of MuJoCo 4.2.0 does. On a computer without a graphics card, set G2S_SOFTWARE=1. Then the processor draws, which is slow. G2S_API chooses
"opengl" or "vulkan", if the default does not work. A view has one size for its whole life, and look/windows.py says why.
"""

import atexit
import gc
import os
import sys
import weakref

import mujoco
import numpy as np

from look.windows import MOST, windows
from look.bomb import place_all
from look.workshop import dress

open_views = weakref.WeakSet()


@atexit.register
def close_all():
    for view in list(open_views):
        view.close()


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
        self.drawer = self.seen = None
        self.pixels = np.zeros((high, wide, 3), np.uint8)
        open_views.add(self)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        """Gives the renderer back: first the scene that hangs on it, and then the renderer itself."""
        self.seen = None
        gc.collect()
        self.drawer = None
        gc.collect()

    def pose(self, qpos, shown):
        """Puts everything where it was in one row of a recording, and lights what was lit."""
        self.data.qpos[:] = qpos
        mujoco.mj_kinematics(self.model, self.data)
        place_all(self.model, self.data, self.plan, [int(v) for v in shown])
        mujoco.mj_kinematics(self.model, self.data)
        mujoco.mj_camlight(self.model, self.data)

    def picture(self, qpos, shown, camera):
        """`camera` is the name of a camera of the level, or an MjvCamera."""
        if self.drawer is None:
            self.start()
        self.pose(qpos, shown)
        self.seen.update(self.data)
        from mujoco.rendering.filament.renderer import View as Shot

        eye = camera
        if isinstance(camera, str):
            eye = mujoco.MjvCamera()
            eye.type, eye.fixedcamid = int(mujoco.mjtCamera.mjCAMERA_FIXED), self.model.camera(camera).id
        self.drawer.render([Shot(scene="workshop", target="picture", camera=mujoco.mjv_camera2GLCamera(self.model, self.data, eye))])
        if (windows() or 0) > MOST:
            self.close()
            raise RuntimeError("the renderer piles up windows, so we stop")
        return self.pixels.copy()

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
        self.drawer.target("picture", self.pixels)
        self.seen = ModelScene(context, self.model, self.drawer.scene("workshop"))
