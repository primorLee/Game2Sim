"""MuJoCo Filament offscreen. Both policy and film call exactly the same path."""

import mujoco as mj
import numpy as np
from mujoco import mjrf
from mujoco.rendering.filament import model_scene, renderer

from . import scene

_CONTEXT = None


def context():
    global _CONTEXT
    if _CONTEXT is None:
        _CONTEXT = mjrf.Context(mjrf.ContextConfig())
    return _CONTEXT


class Offscreen:
    def __init__(self, m):
        self.m = m
        self.ctx = context()
        self.engine = renderer.Renderer(self.ctx)
        self.scene = model_scene.ModelScene(self.ctx, m, self.engine.scene("live"))
        self.buffers = {}
        self.vc = mj.MjvCamera()
        mj.mjv_defaultFreeCamera(m, self.vc)
        self.vc.type = int(mj.mjtCamera.mjCAMERA_FIXED)
        self.scene.scene.set_msaa(4)
        self.scene.get_light(0).set_shadow_map_size(1536)

    def read(self, d, name, w=480, h=480):
        self.vc.fixedcamid = self.m.camera(name).id
        key = f"{w}x{h}"
        if key not in self.buffers:
            pixels = np.zeros((h, w, 3), np.uint8)
            self.buffers[key] = pixels
            self.engine.target(key, pixels)
        view = renderer.View(
            scene="live",
            target=key,
            camera=mj.mjv_camera2GLCamera(self.m, d, self.vc),
            shadows=True,
            reflections=False,
            haze=False,
            skybox=True,
        )
        self.scene.update(d)
        # Ceiling softbox, side window, rear window and indirect fill.
        # Filament applies these on the same scene for policy and report.
        daylight = (42000.0, 14100.0, 11800.0, 15100.0)
        emergency = (0.0, 1450.0, 660.0, 290.0)
        values = daylight if self.m.light_active[0] else emergency
        for i, flux in enumerate(values):
            lamp = self.scene.get_light(i)
            lamp.set_active(bool(flux))
            lamp.set_intensity(flux)
        self.engine.render([view])
        return self.buffers[key].copy()

    def shield(self, pixels, d, name):
        """Mask the entire private tactile cell in agent views.

        The mask projects the static casing, identical for all nine symbols.
        No depth, plunger height or contact flag is returned to a policy.
        """
        aperture = np.array(
            [[x, y, z] for x in (0.126, 0.154) for y in (-0.021, 0.021) for z in (0.064, 0.079)]
        )
        c = d.cam(name)
        xyz = (aperture - c.xpos) @ c.xmat.reshape(3, 3)
        if np.any(xyz[:, 2] >= -0.01):
            return pixels
        h, w = pixels.shape[:2]
        f = 0.5 * h / np.tan(np.radians(self.m.cam(name).fovy[0] / 2))
        uv = xyz[:, :2] / (-xyz[:, 2:]) * [f, -f] + [w / 2.0, h / 2.0]
        x, y = np.maximum(np.floor(uv.min(axis=0)).astype(int) - 2, 0)
        X, Y = np.minimum(np.ceil(uv.max(axis=0)).astype(int) + 3, [w, h])
        if x < X and y < Y:
            pixels[y:Y, x:X] = 4
        return pixels

    def observe(self, d, name, state, mobile=False, w=480, h=480):
        m = self.m
        scene.paint(m, d, state)
        # Only spectator cameras show the indicator paint. The operator
        # reads the plungers with a physical probe, without an image decoder.
        if name in ("relay", "station", "wrist"):
            for k in range(6):
                m.geom(f"braille{k}").rgba[:3] = (0.05, 0.05, 0.05)
        render_cam = "relay" if name == "station" and mobile else name
        if name == "wrist":
            # Remove residual color-by-luminance information before edge extraction.
            ids = [m.geom(k).id for k in ("cap0", "cap1", "cap2", "cap3", "clue_light")]
            keep = m.geom_rgba[ids].copy()
            m.geom_rgba[ids, :3] = 0.55
            try:
                edge = scene.restricted(self.read(d, render_cam, w, h))
                return self.shield(edge, d, render_cam) if state.get("case_open") else edge
            finally:
                m.geom_rgba[ids] = keep
        image = self.read(d, render_cam, w, h)
        if name in ("relay", "station", "reader") and state.get("case_open"):
            return self.shield(image, d, render_cam)
        return image

    def close(self):
        self.scene = None
        self.engine = None
        self.buffers.clear()
