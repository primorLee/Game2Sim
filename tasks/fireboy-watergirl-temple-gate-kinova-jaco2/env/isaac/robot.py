"""Two independent force-limited articulations. Adapted from Game2Sim Arctic Station (Apache-2.0).

Only the base guide is anchored to the world. The Jaco2's original pedestal
joint mounts it to the moving column. Neither is connected to an object.
"""

import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics

from env.cameras import EYE, HEAD_TURN, WRIST_EYE, WRIST_MOUNT
from env.get_assets import jaco_path
from env.housing import (
    BASE_SOLIDS,
    LIFT_SOLIDS,
    RUBBER,
    arm_paints,
    head_model,
    lens_model,
    lift_model,
    neck_model,
    robot_model,
    wrist_adapter,
)
from env.robot import (
    ARM_MOUNT,
    ARM_TORQUE,
    CONTROL_S,
    DRIVE_SPEED,
    FINGER_SPEED,
    FINGER_TORQUE,
    HAND,
    HAND_TO_GRIP,
    JOINTS,
    LIFT,
    MAX_FORCE,
    MAX_SPEED,
    TIPS,
    drive_limits,
    initial,
    root,
)
from env.rules import ROBOTS
from env.shapes import Box, Part, rounded_block
from env.turns import Pose, matrix_of, quat_of, turn_z

FINGER_PATHS = [f"{root(robot)}/arm/{finger}" for robot in ROBOTS for finger in TIPS]

# Thin rubber shoes on the *moving* distal links. Their local poses are
# the inverse USD fingertip transforms at 0.85/0.26 rad applied to three
# parallel contact patches in link 7. Relative to the grip centre their
# X,Y offsets are (+5,+30), (+17.5,-30), (-17.5,-30) mm. The paired
# treads reach across the flat faces of the visible octagonal waist.
# The original finger hulls stay active.
SHOES = (
    (
        (0.022120981, 0.001019498, 0.004574872),
        (0.12448173, -0.74381648, 0.00283933, 0.65668372),
    ),
    (
        (0.022360473, 0.002442348, -0.004758031),
        (0.69483691, -0.00134755, -0.70710542, -0.13115452),
    ),
    (
        (0.022360473, 0.002442348, 0.004758031),
        (0.70710542, -0.13115452, -0.69483691, -0.00134755),
    ),
)
PAD_HALF = (0.012, 0.005, 0.0115)
PAD_BEVEL = 0.0012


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
    prim.GetReferences().AddReference(jaco_path())
    draw.place(arm, (0, 0, ARM_MOUNT))
    prim.RemoveAPI(UsdPhysics.ArticulationRootAPI)
    prim.RemoveAPI(PhysxSchema.PhysxArticulationAPI)
    mount = UsdPhysics.FixedJoint(draw.prim(arm + "/root_joint"))
    if not mount:
        raise RuntimeError("Cannot compose Kinova Jaco2 J2N7S300. Check FW_JACO_USD.")
    mount.GetBody0Rel().SetTargets([path + "/column"])
    mount.CreateLocalPos0Attr(Gf.Vec3f(0, 0, ARM_MOUNT))
    mount.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    for body in prim.GetChildren():
        if not body.HasAPI(UsdPhysics.RigidBodyAPI):
            continue
        more = PhysxSchema.PhysxRigidBodyAPI.Apply(body)
        more.CreateDisableGravityAttr(True)  # ideal gravity compensation
        more.CreateMaxDepenetrationVelocityAttr(1.0)
        if pictures and body.GetChild("visuals"):
            draw.repaint(
                str(body.GetPath()) + "/visuals", arm_paints(body.GetName(), index)
            )
    for tip, (pos, quat) in zip(TIPS, SHOES):
        link = f"{arm}/{tip}"
        draw.surface(link, "rubber")
        draw.solid(link + "/pad", Box(PAD_HALF, (0, 0, 0)), "rubber")
        draw.place(link + "/pad", pos, quat, PAD_HALF)
        if pictures:
            draw.model(
                link + "/tread",
                [Part(rounded_block(PAD_HALF, PAD_BEVEL), RUBBER)],
                pos,
                quat,
            )
    camera = WRIST_EYE + 0.014 * WRIST_MOUNT[:, 2]
    case = f"{arm}/{HAND}/stereo_case"
    half = (0.034, 0.014, 0.012)
    draw.solid(case, Box(half, (0, 0, 0)))
    draw.place(case, camera, quat_of(WRIST_MOUNT), half)
    draw.solid(
        f"{arm}/{HAND}/saddle", Box((0.020, 0.014, 0.013), (-0.058, 0.003, -0.068))
    )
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
        draw.model(arm + "/" + HAND + "/bracket", wrist_adapter())
        draw.model(
            arm + "/" + HAND + "/lens",
            lens_model(),
            camera,
            quat_of(WRIST_MOUNT),
        )


class Robot:
    def __init__(self, robot, spawn):
        def drive(group, k, b, cap, speed):
            return ImplicitActuatorCfg(
                joint_names_expr=[group],
                stiffness=k,
                damping=b,
                # Reflected motor inertia on the 10 g finger links. Without
                # it the velocity clamp starves the contact solve of impulse.
                armature=0.001 if "finger" in group else None,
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
                        "j2n7s300_joint_[1-7]",
                        2800.0,
                        145.0,
                        dict(zip(JOINTS[4:11], ARM_TORQUE)),
                        dict(zip(JOINTS[4:11], DRIVE_SPEED)),
                    ),
                    "thumb": drive(
                        "j2n7s300_joint_finger_1",
                        50.0,
                        1.8,
                        FINGER_TORQUE[0],
                        FINGER_SPEED,
                    ),
                    "pair": drive(
                        "j2n7s300_joint_finger_[23]",
                        25.0,
                        0.9,
                        FINGER_TORQUE[1],
                        FINGER_SPEED,
                    ),
                    "distal": drive(
                        "j2n7s300_joint_finger_tip_[1-3]",
                        40.0,
                        0.8,
                        FINGER_TORQUE[3],
                        FINGER_SPEED,
                    ),
                },
            )
        )

    def begin(self):
        self.order = [self.arm.joint_names.index(j) for j in JOINTS]
        self.hand = self.arm.body_names.index(HAND)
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

    def opening(self):
        """Inner clearances of all moving pad corners in the measured grip frame."""
        from itertools import product

        tool = self.grip()
        corners = np.array(list(product(*[(-v, v) for v in PAD_HALF])))
        gaps = []
        for i, (link, (pos, quat)) in enumerate(zip(TIPS, SHOES)):
            body = self.arm.body_names.index(link)
            frame = Pose.of(self.arm.data.body_link_pose_w[0, body].numpy())
            pad = tool.into(frame.out(Pose(np.array(pos), matrix_of(quat))))
            y = pad.points_out(corners)[:, 1]
            gaps.append(float(y.min() if not i else -y.max()))
        return gaps

    def grip(self):
        row = self.arm.data.body_link_pose_w[0, self.hand].numpy().astype(float)
        rot = matrix_of(row[3:])
        return Pose(row[:3] + rot @ HAND_TO_GRIP, rot)
