"""A single Isaac Lab temple. RTX settings adapted from Game2Sim Arctic Station (Apache-2.0)."""

import carb
import isaaclab.sim as sim_utils
import numpy as np
from isaaclab.assets import (
    RigidObjectCfg,
    RigidObjectCollection,
    RigidObjectCollectionCfg,
)
from isaaclab.sensors import Camera, CameraCfg
from isaaclab.sim import activate_contact_sensors

from env.isaac.robot import FINGER_PATHS, Robot, draw_robot
from env.isaac.stage import Stage
from env.robot import CONTROL_S, root
from env.rules import ROBOTS, value
from env.temple_scene import FLOORS, PATHS, build_physics

PHYSICS_S = 0.005

LOOK = {
    "/rtx/rendermode": "RealTimePathTracing",
    "/rtx/rtpt/maxBounces": 8,
    "/rtx/rtpt/maxSpecularAndTransmissionBounces": 12,
    "/rtx/rtpt/samplesPerPixel": 2,
    "/rtx/sceneDb/ambientLightIntensity": 0.0,  # else everything is lit evenly, which looks like a toy
    "/rtx/raytracing/fractionalCutoutOpacity": True,  # for leaves and clear glass
    "/rtx/translucency/enabled": True,  # else nothing clear is drawn at all
    "/rtx/translucency/maxRefractionBounces": 12,
    "/rtx/translucency/reflectAtAllBounce": True,
    "/rtx/reflections/enabled": True,
    "/rtx/indirectDiffuse/enabled": True,
    "/rtx/shadows/enabled": True,
    "/rtx/directLighting/sampledLighting/enabled": True,
    "/rtx/directLighting/sampledLighting/samplesPerPixel": 8,
    "/rtx/post/dlss/execMode": 2,
    "/rtx-transient/dldenoiser/enabled": True,
    "/rtx/post/aa/op": 3,
    "/rtx/post/tonemap/op": 6,
    "/rtx/post/tonemap/filmIso": 620.0,
    "/rtx/post/histogram/enabled": False,
    "/rtx/post/lensFlares/enabled": False,
}


class World:
    """The only live physics context. No state-setting API is used to move objects in a trial."""

    # The standalone calibration stand reuses the same robot builder, solver
    # and contact reader, with its own small set of test instruments.
    fixture = staticmethod(build_physics)
    paths = PATHS
    beds = FLOORS

    def __init__(self, layout, cameras=None, dt=PHYSICS_S, samples=2):
        self.dt = dt
        self.substeps = round(CONTROL_S / dt)
        if abs(self.substeps * dt - CONTROL_S) > 1e-8:
            raise ValueError("physics steps must divide the control period")
        if sim_utils.SimulationContext.instance() is not None:
            raise RuntimeError("a new temple needs a new Kit process")
        self.sim = sim_utils.SimulationContext(
            sim_utils.SimulationCfg(
                device="cpu",
                dt=dt,
                render_interval=self.substeps,
                physx=sim_utils.PhysxCfg(
                    enable_enhanced_determinism=True,
                    enable_external_forces_every_iteration=True,
                    friction_correlation_distance=0.00625,
                    bounce_threshold_velocity=0.2,
                ),
            )
        )
        settings = carb.settings.get_settings()
        settings.set_bool("/physics/disableContactProcessing", False)
        for name, setting in LOOK.items():
            settings.set(name, setting)
        # Kit 107 exposes its own RTPT sample count alongside the reference LOOK setting.
        settings.set_int("/rtx/rtpt/samplesPerPixel", samples)
        settings.set_int("/rtx/rtpt/spp", samples)
        self.draw = Stage(self.sim.stage)
        self.drives, self.latch = self.fixture(self.draw, layout)
        self.targets = dict.fromkeys(self.drives, False)
        self.latched = False
        self.robots = []
        for i, name in enumerate(ROBOTS):
            draw_robot(self.draw, i, bool(cameras))
            self.robots.append(Robot(name, layout["robots"][i]))
        for path in self.paths:
            activate_contact_sensors(path)
        self.loose = RigidObjectCollection(
            RigidObjectCollectionCfg(
                rigid_objects={
                    path.rsplit("/", 1)[-1]: RigidObjectCfg(prim_path=path, spawn=None)
                    for path in self.paths
                }
            )
        )
        self.cameras = {}
        self._last_time = None
        self._last_visible = {}
        if cameras:
            from env.visuals import Temple

            self.temple = Temple(self.draw, layout, cameras)
            for name, (width, height) in cameras.items():
                self.cameras[name] = Camera(
                    CameraCfg(
                        prim_path=self.temple.camera_paths[name],
                        spawn=None,
                        width=width,
                        height=height,
                        data_types=["rgb"],
                    )
                )
        self.sim.reset()
        for robot in self.robots:
            robot.begin()
        self.moving = self.loose.root_physx_view
        filters = [
            *FINGER_PATHS,
            *(root(name) + "/base" for name in ROBOTS),
            "/World/stone_crate",
            *self.beds,
        ]
        self.touches = self.sim.physics_sim_view.create_rigid_contact_view(
            self.paths, filter_patterns=[filters] * len(self.paths)
        )
        self.forces = np.zeros((len(self.paths), len(filters)))
        self.net = np.zeros((len(self.paths), 3))
        self.settle()
        self.peak_contact = np.zeros_like(self.forces)
        self.peak_at = np.zeros_like(self.forces, dtype=float)
        self.steps = 0

    def actuate(self, game):
        """Only set servo targets. The measured joint pose can lag or be obstructed."""
        for name, target in game.open.items():
            if target != self.targets[name]:
                self.drives[name].Set(value("gate_travel") if target else 0.0)
                self.targets[name] = target
        if game.lever and not self.latched and "lever_latches" not in game.off:
            self.latch.Set(56.0)
            self.latched = True

    def settle(self):
        for _ in range(round(0.5 / self.dt)):
            self.sim.step(render=False)
        self.measure()
        for robot in self.robots:
            robot.update()

    def measure(self):
        """Raw tensor views use xyzw. The recording, geometry and detectors use wxyz."""
        xyzq = self.moving.get_transforms().numpy()
        self.poses = xyzq[:, (0, 1, 2, 6, 3, 4, 5)].astype(float)
        self.vel = self.moving.get_velocities().numpy()
        self.net = self.touches.get_net_contact_forces(self.dt).numpy().reshape(-1, 3)
        pairs = (
            self.touches.get_contact_force_matrix(self.dt)
            .numpy()
            .reshape(len(self.paths), -1, 3)
        )
        self.forces = np.linalg.norm(pairs, axis=2)

    def step(self, on_physics):
        for _ in range(self.substeps):
            self.sim.step(render=False)
            self.measure()
            self.steps += 1
            self.peak_at[self.forces > self.peak_contact] = self.steps * self.dt
            np.maximum(self.peak_contact, self.forces, out=self.peak_contact)
            if on_physics(self):
                break
        for robot in self.robots:
            robot.update()

    def pictures(self, frames=6):
        self.sim.forward()
        # Discard stale geometry and highlights in RTX reconstruction history
        # at visibility changes, backward seeks and gaps in sparse observations.
        now = self.temple.time
        if (
            self._last_time is None
            or not 0 <= now - self._last_time <= 0.25
            or self._last_visible != self.temple.visible
        ):
            carb.settings.get_settings().set_bool(
                "/rtx-transient/post/dlss/forceParamReset", True
            )
            frames = max(frames, 20)
            self._last_visible = self.temple.visible.copy()
        self._last_time = now
        for _ in range(frames):
            self.sim.render()
        result = {}
        for name, camera in self.cameras.items():
            camera.update(0.0, force_recompute=True)
            result[name] = (
                camera.data.output["rgb"][0].cpu().numpy()[..., :3].astype(np.uint8)
            )
        return result
