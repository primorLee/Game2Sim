"""Simulator-owned RGB renderer for the fair task.

The task view is rendered from the compiled MuJoCo model and state.  No
procedural scene rasterizer is used for policy observations.
"""

import mujoco as mj
import numpy as np


class Camera:
    def __init__(self, model, size=(960, 540)):
        self.model = model
        self.renderer = mj.Renderer(model, height=size[1], width=size[0])
        self.cameras = {}

    def _camera(self, name):
        if name not in self.cameras:
            camera = mj.MjvCamera()
            mj.mjv_defaultCamera(camera)
            if name == "player":
                camera.lookat[:] = (0.36, 0.0, 0.10)
                camera.distance = 1.25
                camera.azimuth = 90.0
                camera.elevation = -35.0
            elif name == "wrist":
                camera.lookat[:] = (0.40, 0.0, 0.12)
                camera.distance = 0.46
                camera.azimuth = 90.0
                camera.elevation = -25.0
            else:
                camera.lookat[:] = (0.38, 0.0, 0.12)
                camera.distance = 0.86
                camera.azimuth = 125.0
                camera.elevation = -28.0
            self.cameras[name] = camera
        return self.cameras[name]

    def draw(self, data, camera="robot", size=(960, 540)):
        if camera not in ("robot", "wrist", "player"):
            raise ValueError("choose robot, wrist or player")
        if (self.renderer.width, self.renderer.height) != (size[0], size[1]):
            self.renderer.close()
            self.renderer = mj.Renderer(self.model, height=size[1], width=size[0])
        self.renderer.update_scene(data, self._camera(camera))
        return np.asarray(self.renderer.render(), dtype=np.uint8).copy()

    def close(self):
        self.renderer.close()
