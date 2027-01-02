"""Takes pictures of a trial with the Filament renderer of MuJoCo. Playing a trial does not need it."""

import math

import mujoco
import numpy as np
from mujoco import mjrf
from mujoco.rendering.filament.model_scene import ModelScene
from mujoco.rendering.filament.renderer import Renderer, View

from env.look import GLOW


class Pictures:
    """`cut` leaves out the ceiling and the upper half of the walls, for the view from above."""

    def __init__(self, model, width=1280, height=720, cut=False):
        self.model, self.cut, self.normal = model, cut, model.light_diffuse.copy()
        self.pixels = np.zeros((height, width, 3), np.uint8)
        config = mjrf.ContextConfig()
        config.graphics_api = mjrf.GraphicsApi.GRAPHICS_API_OPENGL
        self.renderer = Renderer(mjrf.Context(config))
        self.scene = ModelScene(self.renderer.context, model, self.renderer.scene("ship"))
        self.scene.scene.set_msaa(4)
        self.renderer.target("picture", self.pixels)
        option = mujoco.MjvOption()
        option.geomgroup[:] = [1, 1, 1, 0, not cut, 0]
        self.scene._renderables.set_options(option)
        self.option, self.view = option, mujoco.MjvScene(model, 20000)

    def close(self):
        """Gives the parts back in the right order. Python would otherwise do it in any order when it ends, and crash."""
        for part in ("_renderables", "_lights", "_scene", "_resources"):
            self.scene.__dict__.pop(part, None)
        self.renderer._reads.clear()
        self.renderer._scenes.clear()

    def _lights_of(self, data, alarm):
        """A scanner turns green while it is held. During the alarm, the lamps are low and the beacons go on and off."""
        for wall in ("upper", "lower"):
            held = data.joint(f"plate {wall}").qpos[0] > 0.01
            self.model.material(f"hand lamps {wall}").rgba[:3] = GLOW["green" if held else "amber"]
        pulse = 0.5 + 0.5 * math.sin(data.time * 2 * math.pi / 1.2)
        for light in range(self.model.nlight):
            name = self.model.light(light).name
            if name.startswith("beacon"):
                self.model.light_diffuse[light] = np.array(GLOW["red"]) * (0.35 + 0.65 * pulse) * alarm
            elif name.startswith(("lamp", "bounce")):
                self.model.light_diffuse[light] = self.normal[light] * (0.32 if alarm else 1)

    def take(self, data, camera, alarm=False):
        """A camera of the model by its name, or a free camera."""
        if isinstance(camera, str):
            name, camera = camera, mujoco.MjvCamera()
            camera.type, camera.fixedcamid = mujoco.mjtCamera.mjCAMERA_FIXED, self.model.camera(name).id
        self._lights_of(data, alarm)
        self.scene.update(data)
        mujoco.mjv_updateScene(self.model, data, self.option, None, camera, mujoco.mjtCatBit.mjCAT_ALL, self.view)
        self.renderer.render([View("ship", "picture", camera=mujoco.mjv_averageCamera(*self.view.camera))])
        return self.pixels.copy()


def free(at, distance, elevation, azimuth):
    camera = mujoco.MjvCamera()
    camera.lookat[:], camera.distance, camera.elevation, camera.azimuth = at, distance, elevation, azimuth
    return camera
