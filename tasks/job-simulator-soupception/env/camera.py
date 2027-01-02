"""A single renderer for policy observations, proposal stills and trajectory videos."""

import mujoco as mj

from env.appearance import update
from env.physics import model


class Camera:
    def __init__(self, seed, width=960, height=540):
        self.model = model(seed, True)
        self.d = mj.MjData(self.model)
        self.renderer = mj.Renderer(
            self.model, height=height, width=width, max_geom=5000
        )

    def close(self):
        self.renderer.close()

    def frame(self, qpos, view, camera="robot"):
        m = self.model
        self.d.qpos[:] = qpos
        update(m, view)
        mj.mj_forward(m, self.d)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render().copy()
