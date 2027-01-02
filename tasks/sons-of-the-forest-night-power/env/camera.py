"""A single renderer for policy observations, proposal stills and trajectory videos."""

import mujoco as mj
import numpy as np

from env.appearance import update
from env.physics import model


class Camera:
    def __init__(self, seed, width=960, height=540):
        self.model = model(seed, True)
        self.d = mj.MjData(self.model)
        self.renderer = mj.Renderer(self.model, height=height, width=width, max_geom=5000)
        self.phase = 0
        self.texture = self.model.tex("forest").id
        start = self.model.tex_adr[self.texture]
        self.sky = self.model.tex_data[
            start : start
            + 3 * self.model.tex_height[self.texture] * self.model.tex_width[self.texture]
        ]
        self.day = self.sky.copy()

    def close(self):
        self.renderer.close()

    def frame(self, qpos, view, camera="robot"):
        m = self.model
        self.d.qpos[:] = qpos
        mj.mj_forward(m, self.d)
        update(m, view)
        phase = int(view[-1])
        if phase != self.phase:
            self.phase = phase
            t = phase / 12
            factors = np.array(
                [
                    1 - 0.935 * t + 0.50 * t * (1 - t),
                    1 - 0.885 * t,
                    1 - 0.79 * t - 0.55 * t * (1 - t),
                ],
                dtype=np.float32,
            )
            self.sky.reshape(-1, 3)[:] = self.day.reshape(-1, 3) * factors
            # MuJoCo 3.3.7 caches the sky texture on the GPU.
            if self.renderer._gl_context:
                self.renderer._gl_context.make_current()
            mj.mjr_uploadTexture(m, self.renderer._mjr_context, self.texture)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render().copy()
