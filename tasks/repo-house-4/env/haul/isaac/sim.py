"""Isaac Lab with one house in it: stepping, where everything is, and how hard things are hit.

There can be only one per process.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import NamedTuple

import carb
import isaaclab.sim as sim_utils
import numpy as np
import torch
from isaaclab.assets import RigidObjectCfg, RigidObjectCollection, RigidObjectCollectionCfg
from isaaclab.sensors import Camera, CameraCfg
from isaaclab.sim import activate_contact_sensors

from haul.arm import CONTROL_S, READY
from haul.isaac.robot import FINGER_PATHS, Robot
from haul.jolts import Jolts

PHYSICS_S = 0.005
STEPS = round(CONTROL_S / PHYSICS_S)
FRAMES_PER_PICTURE = 6  # the renderer blends frames, so the first ones still show the past
TOUCH_N = 0.02
AT_FIRST = np.array([0.0, 0.0, 0.0, 0.0, *READY, 0.04, 0.04])


# How pictures are made: light is followed from surface to surface, as it is thrown, and nothing is lit that
# no light reaches. A picture takes less than a tenth of a second. The film in the camera is always the same.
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


class Lens(NamedTuple):
    path: str  # of the camera on the stage
    width: int
    height: int
    depth: bool = False


def new_simulation() -> sim_utils.SimulationContext:
    if sim_utils.SimulationContext.instance() is not None:
        raise RuntimeError("there is a house in this process already; start another process")
    simulation = sim_utils.SimulationContext(
        sim_utils.SimulationCfg(
            device="cpu",
            dt=PHYSICS_S,
            render_interval=STEPS,
            physx=sim_utils.PhysxCfg(
                enable_enhanced_determinism=True,
                enable_external_forces_every_iteration=True,
                friction_correlation_distance=0.00625,
                bounce_threshold_velocity=0.2,
            ),
        )
    )
    settings = carb.settings.get_settings()
    settings.set_bool("/physics/disableContactProcessing", False)  # else all contacts read zero
    for name, value in LOOK.items():
        settings.set(name, value)
    return simulation


class Sim:
    """`things` are the prim paths of the valuables, `others` those of all the other bodies that can
    be moved. Rows count through both."""

    def __init__(
        self,
        simulation: sim_utils.SimulationContext,
        things: Sequence[str],
        others: Sequence[str] = (),
        lenses: Mapping[str, Lens] = {},
    ):
        self._sim = simulation
        self._count = len(things)
        for path in things:
            activate_contact_sensors(path)
        loose = [*things, *others]
        self._loose = RigidObjectCollection(
            RigidObjectCollectionCfg(
                rigid_objects={
                    path.rsplit("/", 1)[1]: RigidObjectCfg(prim_path=path, spawn=None)
                    for path in loose
                }
            )
        )
        self.robot = Robot()
        self._cameras = {
            name: Camera(
                CameraCfg(
                    prim_path=lens.path,
                    spawn=None,
                    width=lens.width,
                    height=lens.height,
                    data_types=["rgb"] + (["distance_to_image_plane"] if lens.depth else []),
                )
            )
            for name, lens in lenses.items()
        }
        self._sim.reset()
        self.robot.begin()
        self.robot.put(AT_FIRST)
        self._touches = self._sim.physics_sim_view.create_rigid_contact_view(
            list(things), filter_patterns=[list(FINGER_PATHS)] * self._count
        )
        self.jolts = Jolts(self._count, PHYSICS_S)
        self._squeeze = np.zeros((self._count, 2))
        self._pushes: dict[int, tuple] = {}
        self._update()

    # --- time

    def step(self) -> None:
        """Advance by one control step."""
        moving = self._loose.root_physx_view
        pushes, self._pushes = self._pushes, {}
        for _ in range(STEPS):
            if pushes:
                self._push(moving, pushes)
            self.robot.pushed(PHYSICS_S)
            self._sim.step(render=False)
            total = self._touches.get_net_contact_forces(PHYSICS_S).numpy()
            fingers = self._touches.get_contact_force_matrix(PHYSICS_S).numpy()
            fingers = fingers.reshape(self._count, 2, 3)
            # What the fingers pass on counts too: a hand that crashes shakes what it holds.
            touched = np.linalg.norm(total.reshape(-1, 3), axis=1) + np.linalg.norm(fingers, axis=2).sum(axis=1)
            speeds = moving.get_velocities().numpy()[: self._count, :3]
            self.jolts.feel(speeds, touched > TOUCH_N)
        self._squeeze = np.linalg.norm(fingers, axis=2)
        self._update()

    def _update(self) -> None:
        self._loose.update(CONTROL_S)
        self.robot.update()

    # --- forces

    def push(self, row: int, force, turning=(0.0, 0.0, 0.0)) -> None:
        """Newtons and newton metres, along the axes of the house, that act on the middle of a body
        during the next control step. What is given for the same body before that adds up."""
        before = self._pushes.get(row, (np.zeros(3), np.zeros(3)))
        self._pushes[row] = before[0] + np.asarray(force, dtype=float), before[1] + np.asarray(turning, dtype=float)

    def push_robot(self, force, seconds: float) -> None:
        """The same for the base of the robot, for longer."""
        self.robot.push(force, seconds)

    def knock(self, row: int, change, spin=(0.0, 0.0, 0.0)) -> None:
        """Change how fast a body moves, in m/s, and turns, in rad/s, all at once, as a blast does."""
        moving = self._loose.root_physx_view
        speeds = moving.get_velocities().clone()
        speeds[row] += torch.as_tensor([*change, *spin], dtype=torch.float32)
        moving.set_velocities(speeds, torch.tensor([row], dtype=torch.int32))

    def _push(self, moving, pushes) -> None:
        forces, turnings = torch.zeros(moving.count, 3), torch.zeros(moving.count, 3)
        for row, (force, turning) in pushes.items():
            forces[row], turnings[row] = torch.as_tensor(force), torch.as_tensor(turning)
        rows = torch.tensor(sorted(pushes), dtype=torch.int32)
        moving.apply_forces_and_torques_at_position(forces, turnings, None, rows, True)

    # --- everything that can be moved

    def poses(self) -> np.ndarray:
        """Position and wxyz orientation, one row for everything that can be moved."""
        return self._loose.data.object_link_pose_w[0].numpy().astype(float)

    def speeds(self) -> np.ndarray:
        return self._loose.data.object_link_vel_w[0].numpy().astype(float)

    def squeezed(self) -> np.ndarray:
        """Newtons between each valuable (rows) and the two fingers (columns)."""
        return self._squeeze

    def put(self, rows, poses) -> None:
        """Take things somewhere else at once, and let them stand still there."""
        ids = torch.as_tensor(np.atleast_1d(rows), dtype=torch.long)
        poses = torch.as_tensor(np.atleast_2d(poses), dtype=torch.float32)
        self._loose.write_object_link_pose_to_sim(poses[None], object_ids=ids)
        self._loose.write_object_link_velocity_to_sim(torch.zeros(1, len(ids), 6), object_ids=ids)
        self.jolts.forget([row for row in ids.tolist() if row < self._count])

    # --- pictures

    def render(self, frames: int = FRAMES_PER_PICTURE) -> None:
        self._sim.forward()
        for _ in range(frames):
            self._sim.render()

    def picture(self, camera: str) -> np.ndarray:
        seen = self._cameras[camera]
        seen.update(0.0, force_recompute=True)
        return seen.data.output["rgb"][0].cpu().numpy()[..., :3].astype(np.uint8)

    def depth(self, camera: str) -> np.ndarray:
        """Metres along the viewing direction, of the picture taken last."""
        return self._cameras[camera].data.output["distance_to_image_plane"][0].cpu().numpy()[..., 0]
