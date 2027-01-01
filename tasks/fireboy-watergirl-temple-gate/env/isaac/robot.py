"""Two independent force-limited articulations. Adapted from Game2Sim Arctic Station (Apache-2.0).

Only the base guide is anchored to the world. The Panda's original pedestal
joint mounts it to the moving column. Neither is connected to an object.
"""

import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from isaaclab.utils.assets import ISAACLAB_NUCLEUS_DIR
from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics

from env.cameras import EYE, HEAD_TURN, WRIST_EYE, WRIST_MOUNT
from env.get_assets import panda_path
from env.housing import (
    ARM_PAINTS,
    BASE_SOLIDS,
    LIFT_SOLIDS,
    head_model,
    lens_model,
    lift_model,
    neck_model,
    robot_model,
    wrist_adapter,
)
from env.robot import (
    ARM_MOUNT,
    CONTROL_S,
    HAND_TO_GRIP,
    JOINTS,
    LIFT,
    MAX_FORCE,
    MAX_SPEED,
    drive_limits,
    initial,
    root,
)
from env.rules import ROBOTS
from env.turns import Pose, matrix_of, quat_of, turn_z

FINGERS = ("panda_leftfinger", "panda_rightfinger")
FINGER_PATHS = [f"{root(robot)}/arm/{finger}" for robot in ROBOTS for finger in FINGERS]


def _join(joint, first, second):
    if first:
        joint.CreateBody0Rel().SetTargets([first])
    joint.CreateBody1Rel().SetTargets([second])
    for i in (0, 1):
        getattr(joint, f"CreateLocalPos{i}Attr")(Gf.Vec3f(0, 0, 0))
        getattr(joint, f"CreateLocalRot{i}Attr")(Gf.Quatf(1, 0, 0, 0))


def draw_robot(draw, index, pictures=False):
    path = root(ROBOTS[index])
    draw.frame(path)
    UsdPhysics.ArticulationRootAPI.Apply(draw.prim(path))
    whole = PhysxSchema.PhysxArticulationAPI.Apply(draw.prim(path))
    whole.CreateEnabledSelfCollisionsAttr(True)
    whole.CreateSolverPositionIterationCountAttr(24)
    whole.CreateSolverVelocityIterationCountAttr(4)
    whole.CreateSleepThresholdAttr(0.0)
    bodies = {
        "anchor": (10.0, ()),
        "slide_x": (1.0, ()),
        "slide_y": (1.0, ()),
        "base": (50.0, BASE_SOLIDS),
        "column": (10.0, LIFT_SOLIDS),
    }
    for name, (mass, solids) in bodies.items():
        link = f"{path}/{name}"
        draw.body(link, mass, solids, gravity=False)
        if name == "base":
            PhysxSchema.PhysxRigidBodyAPI(draw.prim(link)).CreateMaxLinearVelocityAttr(
                MAX_SPEED
            )
            # The planar drive supports the chassis. Tyre contacts, not an
            # overlap query, compress the traversable spring ramps.
            for i, (x, y) in enumerate(
                ((0.175, 0), (-0.175, 0), (0, 0.198), (0, -0.198))
            ):
                draw.ball(f"{link}/tyre_{i}", 0.030, (x, y, 0.03035), "roller")
        UsdPhysics.MassAPI(draw.prim(link)).CreateDiagonalInertiaAttr(
            Gf.Vec3f(2.0, 2.0, 2.0)
        )
    _join(
        UsdPhysics.FixedJoint.Define(draw.stage, f"{path}/guide"),
        None,
        f"{path}/anchor",
    )
    chain = list(bodies)
    for joint, axis, first, second in zip(JOINTS, "XYZZ", chain, chain[1:]):
        turns = joint == "base_yaw"
        kind = UsdPhysics.RevoluteJoint if turns else UsdPhysics.PrismaticJoint
        made = kind.Define(draw.stage, f"{path}/{joint}")
        made.CreateAxisAttr(axis)
        _join(made, f"{path}/{first}", f"{path}/{second}")
        low, high = (
            LIFT
            if joint == "lift"
            else (-36000.0, 36000.0)
            if turns
            else (-100.0, 100.0)
        )
        made.CreateLowerLimitAttr(low)
        made.CreateUpperLimitAttr(high)
        UsdPhysics.DriveAPI.Apply(made.GetPrim(), "angular" if turns else "linear")

    arm = path + "/arm"
    prim = UsdGeom.Xform.Define(draw.stage, arm).GetPrim()
    prim.GetReferences().AddReference(
        panda_path()
        or f"{ISAACLAB_NUCLEUS_DIR}/Robots/FrankaEmika/panda_instanceable.usd"
    )
    draw.place(arm, (0, 0, ARM_MOUNT))
    prim.RemoveAPI(UsdPhysics.ArticulationRootAPI)
    mount = UsdPhysics.FixedJoint(draw.prim(arm + "/rootJoint"))
    if not mount:
        raise RuntimeError(
            "Cannot load the official Panda. Check connectivity or set FW_PANDA_USD."
        )
    mount.GetBody0Rel().SetTargets([path + "/column"])
    mount.GetLocalPos0Attr().Set(Gf.Vec3f(0, 0, ARM_MOUNT))
    mount.GetLocalRot0Attr().Set(Gf.Quatf(1, 0, 0, 0))
    for link in [f"panda_link{i}" for i in range(8)] + ["panda_hand", *FINGERS]:
        p = f"{arm}/{link}"
        more = PhysxSchema.PhysxRigidBodyAPI.Apply(draw.prim(p))
        more.CreateDisableGravityAttr(True)  # gravity compensation
        more.CreateMaxDepenetrationVelocityAttr(1.0)
        if pictures:
            draw.repaint(p + "/visuals", ARM_PAINTS[index])
    for finger in FINGERS:
        draw.surface(f"{arm}/{finger}", "rubber")
    if pictures:
        draw.model(path + "/base/looks", robot_model(index))
        draw.model(path + "/column/looks", lift_model())
        aim = HEAD_TURN
        draw.model(
            path + "/base/neck",
            neck_model(),
            EYE,
            quat_of(turn_z(np.arctan2(-aim[1, 2], -aim[0, 2]))),
        )
        draw.model(path + "/base/head", head_model(), EYE, quat_of(aim))
        draw.model(arm + "/panda_hand/bracket", wrist_adapter())
        draw.model(
            arm + "/panda_hand/lens",
            lens_model(),
            WRIST_EYE + 0.014 * WRIST_MOUNT[:, 2],
            quat_of(WRIST_MOUNT),
        )


class Robot:
    def __init__(self, robot, spawn):
        def drive(group, k, b, cap, speed):
            return ImplicitActuatorCfg(
                joint_names_expr=[group],
                stiffness=k,
                damping=b,
                effort_limit_sim=cap,
                velocity_limit_sim=speed,
            )

        self.start = np.array(initial(spawn))
        self.arm = Articulation(
            ArticulationCfg(
                prim_path=root(robot),
                spawn=None,
                init_state=ArticulationCfg.InitialStateCfg(
                    joint_pos=dict(zip(JOINTS, self.start.tolist()))
                ),
                actuators={
                    "base": drive("base_[xy]", 13500.0, 2050.0, MAX_FORCE, MAX_SPEED),
                    "turn": drive("base_yaw", 3000.0, 330.0, 120.0, 1.6),
                    "lift": drive("lift", 40000.0, 3000.0, 900.0, 0.30),
                    "arm": drive(
                        "panda_joint[1-7]",
                        2800.0,
                        145.0,
                        {"panda_joint[1-4]": 87.0, "panda_joint[5-7]": 12.0},
                        {"panda_joint[1-4]": 2.175, "panda_joint[5-7]": 2.61},
                    ),
                    "fingers": drive("panda_finger_joint.*", 2000.0, 100.0, 40.0, 0.20),
                },
            )
        )

    def begin(self):
        self.order = [self.arm.joint_names.index(j) for j in JOINTS]
        self.hand = self.arm.body_names.index("panda_hand")
        self.q = torch.zeros(1, len(JOINTS))
        self.dq = torch.zeros_like(self.q)
        self.q_numpy, self.dq_numpy = self.q.numpy()[0], self.dq.numpy()[0]
        self.limits = None
        self.reset_pose(self.start)

    def reset_pose(self, q):
        """Used only when starting a trial or displaying a recorded state."""
        self.q_numpy[self.order] = q
        self.arm.write_joint_state_to_sim(self.q, torch.zeros_like(self.q))
        self.drive(q, np.zeros(len(q)))

    def drive(self, q, dq):
        self.q_numpy[self.order] = q
        self.dq_numpy[self.order] = dq
        limits = drive_limits(*dq[:2])
        if limits != self.limits:
            axes = self.order[:2]
            self.arm.write_joint_velocity_limit_to_sim(
                torch.tensor(limits[0]), joint_ids=axes
            )
            self.arm.write_joint_effort_limit_to_sim(
                torch.tensor(limits[1]), joint_ids=axes
            )
            self.limits = limits
        self.arm.set_joint_position_target(self.q)
        self.arm.set_joint_velocity_target(self.dq)
        self.arm.write_data_to_sim()

    def update(self):
        self.arm.update(CONTROL_S)

    def base_xy(self):
        positions = self.arm.root_physx_view.get_dof_positions().numpy()[0]
        return float(positions[self.order[0]]), float(positions[self.order[1]])

    def state(self):
        return self.arm.data.joint_pos[0].numpy()[self.order].astype(float)

    def speeds(self):
        return self.arm.data.joint_vel[0].numpy()[self.order].astype(float)

    def grip(self):
        row = self.arm.data.body_link_pose_w[0, self.hand].numpy().astype(float)
        rot = matrix_of(row[3:])
        return Pose(row[:3] + rot[:, 2] * HAND_TO_GRIP, rot)
