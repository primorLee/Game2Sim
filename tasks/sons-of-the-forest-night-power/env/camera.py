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
        self.night = False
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
        dark = bool(view[1])
        if dark != self.night:
            self.night = dark
            if dark:
                self.sky.reshape(-1, 3)[:] = self.day.reshape(-1, 3) * np.array(
                    [0.065, 0.115, 0.21], dtype=np.float32
                )
            else:
                self.sky[:] = self.day
            # MuJoCo 3.3.7 caches the sky texture on the GPU.
            if self.renderer._gl_context:
                self.renderer._gl_context.make_current()
            mj.mjr_uploadTexture(m, self.renderer._mjr_context, self.texture)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render().copy()
