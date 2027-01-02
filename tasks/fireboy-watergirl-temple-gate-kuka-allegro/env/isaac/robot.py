"""Two independent force-limited articulations. Adapted from Game2Sim Arctic Station (Apache-2.0).

Only the base guide is anchored to the world. The iiwa's original pedestal
joint mounts it to the moving column. Neither is connected to an object.
"""

import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from pxr import Gf, PhysxSchema, Usd, UsdGeom, UsdPhysics

from env.allegro import (
    DAMPING,
    LINK_MASS,
    PAD_BEVEL,
    PAD_HALF,
    PADS,
    SLEEVES,
    STIFFNESS,
)
from env.cameras import EYE, HEAD_TURN, LENS_CENTRE, WRIST_MOUNT
from env.get_assets import kuka_path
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
from env.paint import paint
from env.robot import (
    ARM,
    ARM_MOUNT,
    ARM_SPEED,
    ARM_TORQUE,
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
from env.shapes import Box, Part, rounded_block
from env.turns import Pose, matrix_of, quat_of, turn_z

FINGER_PATHS = [
    f"{root(robot)}/arm/ee_link/{finger}" for robot in ROBOTS for finger in PADS
]
PAD_PAINT = paint("28282a", rough=0.78)


def _sleeve(draw, link, at, rotation, half, pictures):
    # Rigid geometry on the actual moving phalanx. Keep the two upstream
    # primitive colliders and add a small tactile face around the rounded end.
    draw.frame(link + "/rubber", at, rotation)
    draw.solid(link + "/rubber/face", Box(half, (0, 0, 0)), "rubber")
    if pictures:
        draw.model(
            link + "/rubber/looks", [Part(rounded_block(half, PAD_BEVEL), PAD_PAINT)]
        )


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
    prim.GetReferences().AddReference(kuka_path())
    draw.place(arm, (0, 0, ARM_MOUNT))
    pedestal = draw.prim(arm + "/root_joint")
    if not pedestal or not pedestal.IsA(UsdPhysics.FixedJoint):
        raise RuntimeError("Cannot load KukaAllegro. Run python -m env.get_assets.")
    # Move the articulation root from the pedestal joint to the complete rig.
    pedestal.RemoveAPI(UsdPhysics.ArticulationRootAPI)
    pedestal.RemoveAPI(PhysxSchema.PhysxArticulationAPI)
    mount = UsdPhysics.FixedJoint(pedestal)
    mount.GetBody0Rel().SetTargets([path + "/column"])
    mount.CreateLocalPos0Attr(Gf.Vec3f(0, 0, ARM_MOUNT))
    mount.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    for body in list(Usd.PrimRange(prim)):
        if not body.HasAPI(UsdPhysics.RigidBodyAPI):
            continue
        if body.GetName() in LINK_MASS:
            grams, size_mm, com_mm = LINK_MASS[body.GetName()]
            mass = grams / 1000
            size = np.asarray(size_mm) / 1000
            moments = mass * (size @ size - size**2) / 12
            inertia = UsdPhysics.MassAPI(body)
            inertia.CreateMassAttr(mass)
            inertia.CreateCenterOfMassAttr(Gf.Vec3f(*(v / 1000 for v in com_mm)))
            inertia.CreateDiagonalInertiaAttr(Gf.Vec3f(*moments.tolist()))
        more = PhysxSchema.PhysxRigidBodyAPI.Apply(body)
        more.CreateDisableGravityAttr(True)  # gravity compensation
        more.CreateMaxDepenetrationVelocityAttr(1.0)
        if pictures and body.GetChild("visuals"):
            draw.repaint(str(body.GetPath()) + "/visuals", ARM_PAINTS[index])
    for finger, (at, rotation), half in zip(PADS, SLEEVES, PAD_HALF):
        link = f"{arm}/ee_link/{finger}"
        draw.surface(link, "rubber")
        _sleeve(draw, link, at, rotation, half, pictures)
    camera = arm + "/ee_link/palm_link/camera_shell"
    draw.frame(camera, LENS_CENTRE, quat_of(WRIST_MOUNT))
    draw.solid(camera + "/case", Box((0.034, 0.0125, 0.011), (0, 0, 0.002)))
    draw.solid(camera + "/lamp", Box((0.0165, 0.0075, 0.0085), (0, 0.0215, 0.0045)))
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
        draw.model(arm + "/ee_link/palm_link/bracket", wrist_adapter())
        draw.model(
            arm + "/ee_link/palm_link/lens",
            lens_model(),
            LENS_CENTRE,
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
                        "iiwa7_joint_[1-7]",
                        4400.0,
                        180.0,
                        dict(zip(ARM, ARM_TORQUE)),
                        dict(zip(ARM, ARM_SPEED)),
                    ),
                    "fingers": drive(
                        "(index|middle|ring|thumb)_joint_[0-3]",
                        STIFFNESS,
                        DAMPING,
                        0.70,
                        6.28,
                    ),
                },
            )
        )

    def begin(self):
        self.order = [self.arm.joint_names.index(j) for j in JOINTS]
        self.hand = self.arm.body_names.index("palm_link")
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
        # Bound the clear aperture by projecting each actual sleeve onto
        # the pinch axis in the forward starting pose. Use the innermost corner, not the link origins.
        edges = []
        for j, (name, (at, q)) in enumerate(zip(PADS, SLEEVES)):
            index = self.arm.body_names.index(name)
            pose = self.arm.data.body_link_pose_w[0, index].numpy()
            r = matrix_of(pose[3:])
            centre = pose[:3] + r @ at
            half = np.abs((r @ matrix_of(q))[0]) @ PAD_HALF[j]
            edges.append(centre[0] + (half if j == 3 else -half))
        return float(min(edges[:3]) - edges[3])

    def grip(self):
        row = self.arm.data.body_link_pose_w[0, self.hand].numpy().astype(float)
        rot = matrix_of(row[3:])
        return Pose(row[:3] + rot @ HAND_TO_GRIP, rot)
