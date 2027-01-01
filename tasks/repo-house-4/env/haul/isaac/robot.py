"""The robot: a Franka arm on a lifting column, on a base that physics drives through the house.

The base slides on two joints and turns on a third. It cannot tip over or slip, but it weighs
something, its motors are limited, walls, furniture and the cart stop it, and whatever the hand
holds feels every jolt.
"""

from __future__ import annotations

import os

import numpy as np
import torch
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import Articulation, ArticulationCfg
from isaaclab.utils.assets import ISAACLAB_NUCLEUS_DIR
from pxr import Gf, PhysxSchema, UsdGeom, UsdPhysics

from haul.arm import ARM_MOUNT, CONTROL_S, HAND_TO_GRIP, LIFT, READY
from haul.head import WRIST_EYE, WRIST_TURN
from haul.isaac.stage import Stage
from haul.robot import ARM_PAINTS, BASE_SOLIDS, LIFT_SOLIDS, head_model, lens_model, lift_model, neck_model, robot_model
from haul.scene import ARM, BASE, COLUMN, HAND, HEAD, NECK, ROBOT
from haul.turns import Pose, matrix_of, quat_of

FINGERS = "panda_leftfinger", "panda_rightfinger"
FINGER_PATHS = [f"{ARM}/{finger}" for finger in FINGERS]

# The order in which all numbers about the robot's joints are given.
JOINTS = [
    *("base_x", "base_y", "base_yaw", "lift"),
    *(f"panda_joint{i}" for i in range(1, 8)),
    *("panda_finger_joint1", "panda_finger_joint2"),
]


def draw_robot(draw: Stage) -> None:
    stage = draw.stage
    draw.frame(ROBOT)
    UsdPhysics.ArticulationRootAPI.Apply(draw.prim(ROBOT))
    whole = PhysxSchema.PhysxArticulationAPI.Apply(draw.prim(ROBOT))
    whole.CreateEnabledSelfCollisionsAttr(False)
    whole.CreateSolverPositionIterationCountAttr(16)
    whole.CreateSolverVelocityIterationCountAttr(1)
    whole.CreateSleepThresholdAttr(0.0)

    bodies = {
        "anchor": (10.0, ()),
        "slide_x": (10.0, ()),
        "slide_y": (10.0, ()),
        "base": (50.0, BASE_SOLIDS),
        "column": (10.0, LIFT_SOLIDS),
    }
    for name, (mass, solids) in bodies.items():
        path = f"{ROBOT}/{name}"
        draw.body(path, mass, solids, gravity=False)
        UsdPhysics.MassAPI(draw.prim(path)).CreateDiagonalInertiaAttr(Gf.Vec3f(2.0, 2.0, 2.0))
    _join(UsdPhysics.FixedJoint.Define(stage, f"{ROBOT}/anchor_joint"), None, f"{ROBOT}/anchor")
    chain = list(bodies)
    for joint, axis, first, second in zip(JOINTS, "XYZZ", chain, chain[1:]):
        turns = joint == "base_yaw"
        kind = UsdPhysics.RevoluteJoint if turns else UsdPhysics.PrismaticJoint
        made = kind.Define(stage, f"{ROBOT}/{joint}")
        made.CreateAxisAttr(axis)
        _join(made, f"{ROBOT}/{first}", f"{ROBOT}/{second}")
        # Without limits far apart PhysX would start again at zero after a full turn.
        low, high = LIFT if joint == "lift" else (-36000.0, 36000.0) if turns else (-100.0, 100.0)
        made.CreateLowerLimitAttr(low)
        made.CreateUpperLimitAttr(high)
        UsdPhysics.DriveAPI.Apply(made.GetPrim(), "angular" if turns else "linear")

    arm = UsdGeom.Xform.Define(stage, ARM).GetPrim()
    arm.GetReferences().AddReference(os.environ.get("HAUL_PANDA_USD") or f"{ISAACLAB_NUCLEUS_DIR}/Robots/FrankaEmika/panda_instanceable.usd")
    draw.place(ARM, (0, 0, ARM_MOUNT))
    arm.RemoveAPI(UsdPhysics.ArticulationRootAPI)
    mount = UsdPhysics.FixedJoint(draw.prim(f"{ARM}/rootJoint"))
    mount.GetBody0Rel().SetTargets([COLUMN])
    mount.GetLocalPos0Attr().Set(Gf.Vec3f(0, 0, ARM_MOUNT))
    mount.GetLocalRot0Attr().Set(Gf.Quatf(1, 0, 0, 0))
    for link in [f"panda_link{i}" for i in range(8)] + ["panda_hand", *FINGERS]:
        more = PhysxSchema.PhysxRigidBodyAPI.Apply(draw.prim(f"{ARM}/{link}"))
        more.CreateDisableGravityAttr(True)  # as the real arm carries its own weight
        more.CreateMaxDepenetrationVelocityAttr(1.0)
    for link in [f"panda_link{i}" for i in range(8)] + ["panda_hand", *FINGERS]:
        draw.repaint(f"{ARM}/{link}/visuals", ARM_PAINTS)
    for finger in FINGER_PATHS:
        draw.surface(finger, "rubber")
    draw.model(f"{BASE}/looks", robot_model())
    draw.model(f"{COLUMN}/looks", lift_model())
    draw.model(HEAD, head_model())
    draw.model(NECK, neck_model())
    lens_down = quat_of(WRIST_TURN)
    draw.model(f"{HAND}/lens_box", lens_model(), WRIST_EYE + 0.014 * WRIST_TURN[:, 2], lens_down)


def _join(joint, first: str | None, second: str) -> None:
    if first:
        joint.CreateBody0Rel().SetTargets([first])
    joint.CreateBody1Rel().SetTargets([second])
    for number in (0, 1):
        getattr(joint, f"CreateLocalPos{number}Attr")(Gf.Vec3f(0, 0, 0))
        getattr(joint, f"CreateLocalRot{number}Attr")(Gf.Quatf(1, 0, 0, 0))


class Robot:
    def __init__(self):
        def drive(names, stiffness, damping, most, **more):
            return ImplicitActuatorCfg(
                joint_names_expr=names,
                stiffness=stiffness,
                damping=damping,
                effort_limit_sim=most,
                **more,
            )

        arm = {f"panda_joint{i + 1}": float(q) for i, q in enumerate(READY)}
        self._robot = Articulation(
            ArticulationCfg(
                prim_path=ROBOT,
                spawn=None,
                init_state=ArticulationCfg.InitialStateCfg(
                    joint_pos={"base_.*": 0.0, "lift": 0.0, **arm, "panda_finger_joint.*": 0.04}
                ),
                actuators={
                    "base": drive(["base_[xy]"], 9000.0, 1900.0, 150.0, velocity_limit_sim=2.0),
                    "turn": drive(["base_yaw"], 2500.0, 300.0, 120.0, velocity_limit_sim=3.0),
                    "lift": drive(["lift"], 40000.0, 3000.0, 900.0, velocity_limit_sim=0.5),
                    # What the joints of the real arm can do.
                    "arm": drive(
                        ["panda_joint[1-7]"],
                        2000.0,
                        130.0,
                        {"panda_joint[1-4]": 87.0, "panda_joint[5-7]": 12.0},
                    ),
                    "fingers": drive(["panda_finger_joint.*"], 2000.0, 100.0, 70.0),
                },
            )
        )

    def begin(self) -> None:
        self._order = torch.tensor([self._robot.joint_names.index(name) for name in JOINTS])
        self._hand = self._robot.body_names.index("panda_hand")
        self._goal = torch.zeros(1, len(JOINTS))
        self._goal_speed = torch.zeros(1, len(JOINTS))
        self._base = self._robot.body_names.index("base")
        self._push, self._push_s = (0.0, 0.0, 0.0), 0.0

    def push(self, force, seconds: float) -> None:
        """Newtons on the base from outside, along the axes of the house, for so long."""
        self._push, self._push_s = tuple(map(float, force)), seconds

    def pushed(self, seconds: float) -> None:
        """Call before every step of physics."""
        if self._push_s <= 0:
            return
        self._push_s -= seconds
        view = self._robot.root_physx_view
        forces = torch.zeros(1, view.max_links, 3)
        forces[0, self._base] = torch.tensor(self._push)
        view.apply_forces_and_torques_at_position(forces, torch.zeros_like(forces), None, torch.tensor([0], dtype=torch.int32), True)

    def drive(self, goal: np.ndarray, speeds: np.ndarray) -> None:
        """Where all joints should be after the next control step, and how fast they should go."""
        self._goal[0, self._order] = torch.as_tensor(goal, dtype=torch.float32)
        self._goal_speed[0, self._order] = torch.as_tensor(speeds, dtype=torch.float32)
        self._robot.set_joint_position_target(self._goal)
        self._robot.set_joint_velocity_target(self._goal_speed)
        self._robot.write_data_to_sim()

    def put(self, state: np.ndarray) -> None:
        """Be somewhere else at once, without moving, and stay there."""
        joints = torch.zeros(1, len(JOINTS))
        joints[0, self._order] = torch.as_tensor(state, dtype=torch.float32)
        self._robot.write_joint_state_to_sim(joints, torch.zeros_like(joints))
        self.drive(state, np.zeros(len(JOINTS)))

    def update(self) -> None:
        self._robot.update(CONTROL_S)

    # --- measurements

    def state(self) -> np.ndarray:
        return self._robot.data.joint_pos[0, self._order].numpy().astype(float)

    def speeds(self) -> np.ndarray:
        return self._robot.data.joint_vel[0, self._order].numpy().astype(float)

    def grip(self) -> Pose:
        """The point between the fingertips, with the orientation of the hand, in the house."""
        pose = self._robot.data.body_link_pose_w[0, self._hand].numpy().astype(float)
        turn = matrix_of(pose[3:])
        return Pose(pose[:3] + turn[:, 2] * HAND_TO_GRIP, turn)
