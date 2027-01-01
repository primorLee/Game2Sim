"""Isaac Lab bank. RTX settings adapted from Game2Sim Arctic Station (Apache-2.0)."""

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

from env.bank_scene import PATHS, build_physics
from env.isaac.robot import FINGER_PATHS, Robot, draw_robot
from env.isaac.stage import Stage
from env.robot import CONTROL_S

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

    def __init__(self, layout, cameras=None, calibration=False, dt=PHYSICS_S, samples=2):
        self.dt = dt
        self.substeps = round(CONTROL_S / dt)
        if abs(self.substeps * dt - CONTROL_S) > 1e-8:
            raise ValueError("physics steps must divide the control period")
        if sim_utils.SimulationContext.instance() is not None:
            raise RuntimeError("a new bank needs a new Kit process")
        self.sim = sim_utils.SimulationContext(
            sim_utils.SimulationCfg(
                device="cpu",
                dt=dt,
                render_interval=self.substeps,
                enable_scene_query_support=True,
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
        for name, value in LOOK.items():
            settings.set(name, value)
        # Kit 107 exposes its own RTPT sample count alongside the reference LOOK setting.
        settings.set_int("/rtx/rtpt/samplesPerPixel", samples)
        settings.set_int("/rtx/rtpt/spp", samples)
        self.draw = Stage(self.sim.stage)
        build_physics(self.draw, layout, calibration)
        draw_robot(self.draw)
        self.robot = Robot(layout["spawn"])
        self.security = None
        if not calibration:
            from env.isaac.security import Security, mount

            mount(self.draw, layout)
            self.security = Security(layout)
        for path in PATHS:
            activate_contact_sensors(path)
        self.loose = RigidObjectCollection(
            RigidObjectCollectionCfg(
                rigid_objects={
                    path.rsplit("/", 1)[-1]: RigidObjectCfg(prim_path=path, spawn=None) for path in PATHS
                }
            )
        )
        self.cameras = {}
        if cameras:
            from env.visuals import Bank

            self.bank = Bank(self.draw, layout, cameras)
            for name, (width, height) in cameras.items():
                self.cameras[name] = Camera(
                    CameraCfg(
                        prim_path=self.bank.camera_paths[name],
                        spawn=None,
                        width=width,
                        height=height,
                        data_types=["rgb"],
                    )
                )
        self.sim.reset()
        self.robot.begin()
        if self.security:
            self.security.begin(self.sim)
            self.base_link = self.robot.arm.body_names.index("base_link")
        self.moving = self.loose.root_physx_view
        self.touches = self.sim.physics_sim_view.create_rigid_contact_view(
            PATHS, filter_patterns=[FINGER_PATHS] * len(PATHS)
        )
        self.forces = np.zeros((len(PATHS), 2))
        self.net = np.zeros((len(PATHS), 3))
        self.settle()

    def settle(self):
        for _ in range(round(0.5 / self.dt)):
            self.sim.step(render=False)
        self.measure()
        self.robot.update()

    def measure(self):
        """Raw tensor views use xyzw. The recording, geometry and detectors use wxyz."""
        xyzq = self.moving.get_transforms().numpy()
        self.poses = xyzq[:, (0, 1, 2, 6, 3, 4, 5)].astype(float)
        self.vel = self.moving.get_velocities().numpy()
        self.net = self.touches.get_net_contact_forces(self.dt).numpy().reshape(-1, 3)
        pairs = self.touches.get_contact_force_matrix(self.dt).numpy().reshape(len(PATHS), 2, 3)
        self.forces = np.linalg.norm(pairs, axis=2)
        if self.security:
            self.watch = self.security.state()
            self.bump = float(self.security.contact(self.dt))
            self.base = self.robot.arm.root_physx_view.get_link_transforms().numpy()[0, self.base_link].copy()

    def step(self, on_physics):
        for _ in range(self.substeps):
            self.sim.step(render=False)
            self.measure()
            if on_physics(self):
                break
        self.robot.update()

    def pictures(self, frames=6):
        self.sim.forward()
        for _ in range(frames):
            self.sim.render()
        result = {}
        for name, camera in self.cameras.items():
            camera.update(0.0, force_recompute=True)
            result[name] = camera.data.output["rgb"][0].cpu().numpy()[..., :3].astype(np.uint8)
        return result
