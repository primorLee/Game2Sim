"""Draws the booth with the Filament renderer of MuJoCo.

    from look.view import View
    with View(plan, wide=1280, high=720) as view:
        picture = view.picture(data.qpos, "desk", turn=0, marks=[])      # an array of high x wide x 3 bytes

On a computer without a graphics card, set G2S_SOFTWARE=1. Then the processor draws, which is slow. G2S_API chooses "opengl" or "vulkan",
if the default does not work. MuJoCo 4.2.0 offers no other choice.

Every picture of a view fills its whole canvas, and there is no way to ask for a smaller one. Before it draws, MuJoCo 4.2.0 compares the width
and the height of the VIEWPORT, not those of the target, with the last ones (FilamentContext::ValidateSwapChains). If they differ, it makes a
new swap chain, which is a hidden window on a Mac. The old window is handed to an event loop that Python does not run, so it stays. A small
picture in a corner of a large canvas does exactly that. Make small pictures from large ones, with shrunk().

A process makes one renderer and no more, so a second view needs a process of its own. Other light needs no new renderer, and other colors do
(G2S_TONE), so those need a new process too. Use `with View(...) as view:`, so that the renderer goes away at the end, and also after an error.
"""

import gc
import os

import mujoco
import numpy as np

from look import windows
from look.booth import dress, show


def from_to(eye, at):
    """A free camera at `eye` that looks at `at`."""
    way = np.subtract(at, eye)
    camera = mujoco.MjvCamera()
    camera.type, camera.lookat, camera.distance = int(mujoco.mjtCamera.mjCAMERA_FREE), at, float(np.linalg.norm(way))
    camera.azimuth = float(np.degrees(np.arctan2(way[1], way[0])))
    camera.elevation = float(np.degrees(np.arcsin(way[2] / camera.distance)))
    return camera


def shrunk(picture, times):
    """A smaller copy of a picture. Each new pixel is the mean of times x times old ones."""
    high, wide = picture.shape[0] // times, picture.shape[1] // times
    return picture[:high * times, :wide * times].reshape(high, times, wide, times, 3).mean((1, 3)).round().astype(np.uint8)


class View:
    """The booth with the papers of all travellers of a shift, or of those in `turns`."""

    renderers = 0  # made in this process

    def __init__(self, plan, wide, high, turns=None, surroundings=True, small=None):
        self.wide, self.high = wide, high
        self.model = dress(plan, turns, surroundings, small).compile()
        self.data = mujoco.MjData(self.model)
        self.drawer, self.seen = None, None
        self.canvas = np.zeros((high, wide, 3), np.uint8)
        self.first_count = None  # windows of this process after the first picture
        self.light = {}  # how many times as strong as in look/booth.py each light is: "sun", "sky light", and "lamps" for the rest

    def picture(self, qpos, camera, turn=0, marks=(), events=(), now=0.0, pace=1.0):
        """`camera` is the name of a camera of the level, or an MjvCamera. `turn` counts the travellers from 0. The rest is as for show() in look/booth.py."""
        if self.drawer is None:
            self.start()
        show(self.model, turn, marks, events, now, pace)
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
        self.drawer.render([Shot(scene="booth", target="canvas", camera=mujoco.mjv_camera2GLCamera(self.model, self.data, eye))])
        now = windows.count()
        if self.first_count is None:
            self.first_count = now
        elif now is not None and now > self.first_count:
            raise SystemExit(f"STOPPED: a later picture opened another window, {self.first_count} before and {now} now")
        return self.canvas.copy()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        """Lets go of the renderer. The scene and the targets go first, because they need it."""
        self.seen = None
        self.drawer = None
        gc.collect()

    def start(self):
        from mujoco import mjrf
        from mujoco.rendering.filament.model_scene import ModelScene
        from mujoco.rendering.filament.renderer import Renderer

        if View.renderers:
            raise RuntimeError("this process has made a renderer before. Start a new process for another one")
        View.renderers += 1
        name = "GRAPHICS_API_" + os.environ.get("G2S_API", "default").upper()
        if not hasattr(mjrf.GraphicsApi, name):
            raise SystemExit(f"this version of MuJoCo has no {name}")
        config = mjrf.ContextConfig()
        config.software_rendering = os.environ.get("G2S_SOFTWARE") == "1"
        config.graphics_api = getattr(mjrf.GraphicsApi, name)
        context = mjrf.Context(config)
        self.drawer = Renderer(context)
        self.drawer.target("canvas", self.canvas)
        self.seen = ModelScene(context, self.model, self.drawer.scene("booth"))
