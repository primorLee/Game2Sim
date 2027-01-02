"""A single renderer for policy observations, proposal stills and trajectory videos."""

import mujoco as mj

from env.appearance import update
from env.physics import model


class Camera:
    def __init__(self, seed, width=960, height=540):
        self.model = model(seed, True)
        self.d = mj.MjData(self.model)
        self.origins = self.model.cam_pos.copy()
        self.renderer = mj.Renderer(
            self.model, height=height, width=width, max_geom=5000
        )

    def close(self):
        self.renderer.close()

    def frame(self, qpos, view, camera="robot"):
        m = self.model
        self.d.qpos[:] = qpos
        # Follow the measured rail encoder, not the scripted phase. Wrist cameras
        # are already mounted on the moving links.
        if camera not in ("wrist", "B_wrist", "route", "cache"):
            i = m.camera(camera).id
            travel = qpos[10] if camera == "receiver" else qpos[0]
            m.cam_pos[i, 1] = self.origins[i, 1] - travel
        mj.mj_forward(m, self.d)
        update(m, view)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render().copy()
