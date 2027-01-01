"""Drive NVIDIA's RidgebackFranka USD via the native Isaac Lab articulation."""

import os
from pathlib import Path

import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from isaaclab.utils.assets import ISAAC_NUCLEUS_DIR
from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics

from env.robot import (
    CONTROL_S,
    FINGER_SPEED,
    HAND_TO_GRIP,
    JOINTS,
    MAX_SPEED,
    ROOT,
    posture,
)
from env.shapes import Box
from env.turns import Pose, matrix_of

FINGER_PATHS = [f"{ROOT}/panda_{side}finger" for side in ("left", "right")]
USD = "Robots/Clearpath/RidgebackFranka/ridgeback_franka.usd"


def draw_robot(draw):
    local = Path(__file__).resolve().parents[2] / "downloads" / "ridgeback" / "ridgeback_franka.usd"
    robot = UsdGeom.Xform.Define(draw.stage, ROOT).GetPrim()
    robot.GetReferences().AddReference(
        os.environ.get("PD2_ROBOT_USD") or (str(local) if local.exists() else f"{ISAAC_NUCLEUS_DIR}/{USD}")
    )
    if not draw.prim(ROOT + "/world"):
        raise RuntimeError("Cannot open the official RidgebackFranka asset. See ASSETS.md.")
    # The USD includes x, y and yaw drives but its massless 'world' link is free.
    anchor = UsdPhysics.FixedJoint.Define(draw.stage, ROOT + "/ground")
    anchor.CreateBody1Rel().SetTargets([ROOT + "/world"])
    anchor.CreateLocalPos0Attr(Gf.Vec3f(0, 0, 0))
    anchor.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    anchor.CreateLocalPos1Attr(Gf.Vec3f(0))
    anchor.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    whole = PhysxSchema.PhysxArticulationAPI.Apply(robot)
    whole.CreateEnabledSelfCollisionsAttr(True)
    whole.CreateSolverPositionIterationCountAttr(32)
    whole.CreateSolverVelocityIterationCountAttr(8)
    whole.CreateSleepThresholdAttr(0.0)
    for p in robot.GetChildren():
        if p.HasAPI(UsdPhysics.RigidBodyAPI):
            body = PhysxSchema.PhysxRigidBodyAPI.Apply(p)
            body.CreateDisableGravityAttr(True)  # arm gravity compensation
            body.CreateMaxDepenetrationVelocityAttr(1.0)
    # The mast, head and wrist unit have the same footprints in blind trials.
    from env.cameras import EYE

    x, y, z = EYE
    draw.solid(ROOT + "/base_link/mast", Box((0.026, 0.026, (z - 0.28) / 2), (x, y, (z + 0.28) / 2)))
    draw.solid(ROOT + "/base_link/stereo", Box((0.046, 0.084, 0.042), (x, y, z)))
    draw.solid(ROOT + "/panda_hand/camera", Box((0.018, 0.042, 0.018), (-0.076, 0, 0.032)))
    for path, sign in zip(FINGER_PATHS, (-1, 1)):
        draw.surface(path, "rubber")
        # A flat rubber facing provides a contact patch for the load instead of two mesh tips.
        draw.solid(path + "/pad", Box((0.014, 0.0015, 0.014), (0, sign * 0.0015, 0.042)), "rubber")


def drive(group, k, b, cap, speed):
    return ImplicitActuatorCfg(
        joint_names_expr=[group], stiffness=k, damping=b, effort_limit_sim=cap, velocity_limit_sim=speed
    )


class Robot:
    def __init__(self, spawn):
        self.start = np.array(posture(*spawn))
        self.arm = Articulation(
            ArticulationCfg(
                prim_path=ROOT,
                spawn=None,
                init_state=ArticulationCfg.InitialStateCfg(joint_pos=dict(zip(JOINTS, self.start.tolist()))),
                actuators={
                    "base": drive("dummy_base_prismatic_.*", 42000.0, 5800.0, 420.0, MAX_SPEED),
                    "turn": drive("dummy_base_revolute_z_joint", 6000.0, 750.0, 150.0, 1.2),
                    "arm": drive(
                        "panda_joint[1-7]",
                        3500.0,
                        160.0,
                        {"panda_joint[1-4]": 87.0, "panda_joint[5-7]": 12.0},
                        {"panda_joint[1-4]": 2.175, "panda_joint[5-7]": 2.61},
                    ),
                    "fingers": drive("panda_finger_joint.*", 9000.0, 135.0, 40.0, FINGER_SPEED * 0.96),
                },
            )
        )

    def begin(self):
        self.order = [self.arm.joint_names.index(j) for j in JOINTS]
        self.hand = self.arm.body_names.index("panda_hand")
        self.q = torch.zeros(1, len(JOINTS))
        self.dq = torch.zeros_like(self.q)
        self.q_numpy, self.dq_numpy = self.q.numpy()[0], self.dq.numpy()[0]
        self.reset_pose(self.start)

    def reset_pose(self, q):
        """Used only when starting a trial or displaying a recorded state."""
        self.q_numpy[self.order] = q
        self.arm.write_joint_state_to_sim(self.q, torch.zeros_like(self.q))
        self.drive(q, np.zeros(len(q)))

    def drive(self, q, dq):
        self.q_numpy[self.order] = q
        self.dq_numpy[self.order] = dq
        self.arm.set_joint_position_target(self.q)
        self.arm.set_joint_velocity_target(self.dq)
        self.arm.write_data_to_sim()

    def update(self):
        self.arm.update(CONTROL_S)

    def state(self):
        return self.arm.data.joint_pos[0].numpy()[self.order].astype(float)

    def speeds(self):
        return self.arm.data.joint_vel[0].numpy()[self.order].astype(float)

    def grip(self):
        row = self.arm.data.body_link_pose_w[0, self.hand].numpy().astype(float)
        rot = matrix_of(row[3:])
        return Pose(row[:3] + rot[:, 2] * HAND_TO_GRIP, rot)
