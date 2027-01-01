"""The powered door, pan motor and patrol on independent branches of a fixed frame."""

from math import cos, pi, remainder, sin, tau

import numpy as np
import torch
from isaaclab.assets import Articulation, ArticulationCfg
from isaaclab.sim import activate_contact_sensors
from pxr import Gf, PhysxSchema, UsdPhysics

from env.isaac.robot import drive
from env.layout import POCKET, door_box
from env.robot import CONTROL_S
from env.rules import NUMBERS
from env.security import pan, patrol
from env.shapes import Box, cylinder, moved

ROOT = "/World/security"
GUARD = ROOT + "/guard"
DOOR = ROOT + "/vault_door"
CCTV = ROOT + "/cctv"
LIMBS = [f"{name}_{side}" for side in ("l", "r") for name in ("hip", "knee", "ankle", "shoulder")]
JOINTS = ("walk_x", "walk_y", "heading", "shutter", "sweep", *LIMBS, "rise")
CONTACTS = [GUARD, *(ROOT + "/" + name for name in LIMBS)]
DOOR_TRAVEL = 1.88
HIP_Z, KNEE_Z, SHOULDER_Z = 0.935, 0.515, 1.445


def mount(draw, layout):
    draw.frame(ROOT)
    prim = draw.prim(ROOT)
    UsdPhysics.ArticulationRootAPI.Apply(prim)
    art = PhysxSchema.PhysxArticulationAPI.Apply(prim)
    art.CreateEnabledSelfCollisionsAttr(False)
    art.CreateSolverPositionIterationCountAttr(16)
    art.CreateSolverVelocityIterationCountAttr(4)
    art.CreateSleepThresholdAttr(0.0)
    draw.body(ROOT + "/frame", 1.0, (), gravity=False)
    fixed = UsdPhysics.FixedJoint.Define(draw.stage, ROOT + "/support")
    fixed.CreateBody1Rel().SetTargets([ROOT + "/frame"])

    def joint(name, link, parent, mass, solids, axis, pivot=(0, 0, 0), rotation=True, limits=None):
        path = ROOT + "/" + link
        draw.body(path, mass, solids, gravity=False, drag=0.04)
        if not solids:
            UsdPhysics.MassAPI(draw.prim(path)).CreateDiagonalInertiaAttr(Gf.Vec3f(0.02))
        kind = UsdPhysics.RevoluteJoint if rotation else UsdPhysics.PrismaticJoint
        j = kind.Define(draw.stage, ROOT + "/motor_" + name)
        j.CreateAxisAttr(axis)
        j.CreateBody0Rel().SetTargets([ROOT + "/" + parent])
        j.CreateBody1Rel().SetTargets([path])
        for k, at in enumerate((pivot, (0, 0, 0))):
            getattr(j, f"CreateLocalPos{k}Attr")(Gf.Vec3f(*at))
            getattr(j, f"CreateLocalRot{k}Attr")(Gf.Quatf(1, 0, 0, 0))
        low, high = limits or ((-36000, 36000) if rotation else (-30, 30))
        j.CreateLowerLimitAttr(float(low))
        j.CreateUpperLimitAttr(float(high))
        UsdPhysics.DriveAPI.Apply(j.GetPrim(), "angular" if rotation else "linear")

    # The carriage masses are included in the 80 kg moving body.
    joint("walk_x", "ax", "frame", 1, [], "X", rotation=False)
    joint("walk_y", "ay", "ax", 1, [], "Y", rotation=False)
    joint("rise", "pelvis", "ay", 1, [], "Z", rotation=False, limits=(-0.035, 0.035))
    joint(
        "heading",
        "guard",
        "pelvis",
        NUMBERS["guard_mass_kg"][1] - 28,
        [
            cylinder(0.202, 0.34, (0, 0, 1.185)),
            cylinder(0.112, 0.135, (0, 0, 1.632)),
        ],
        "Z",
    )
    for side, s in (("l", 1), ("r", -1)):
        hip, knee, ankle, arm = (f"{name}_{side}" for name in ("hip", "knee", "ankle", "shoulder"))
        joint(hip, hip, "guard", 7, [cylinder(0.082, 0.207, (0, 0, -0.205))], "Y", (0, s * 0.103, HIP_Z))
        joint(knee, knee, hip, 3, [cylinder(0.071, 0.21, (0, 0, -0.215))], "Y", (0, 0, KNEE_Z - HIP_Z))
        joint(ankle, ankle, knee, 1, [Box((0.13, 0.058, 0.043), (0.045, 0, -0.0415))], "Y", (0, 0, 0.089 - KNEE_Z))
        joint(
            arm,
            arm,
            "guard",
            1.5,
            [cylinder(0.069, 0.16, (0, 0, -0.136)), Box((0.169, 0.052, 0.057), (0.12, 0, -0.265))],
            "Y",
            (0, s * 0.223, SHOULDER_Z),
        )
    for path in CONTACTS:
        activate_contact_sensors(path)
    x0, y0, z0, x1, y1, z1 = door_box(layout)
    joint(
        "shutter",
        "vault_door",
        "frame",
        460,
        [
            Box(((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), (0, layout["mirror"] * POCKET / 2, (z1 - z0) / 2)),
            moved(cylinder(0.644, 0.049, sides=48), (-0.149, 0, 1.24), lean=pi / 2),
            moved(cylinder(0.34, 0.07, sides=32), (-0.25, 0, 1.24), lean=pi / 2),
        ],
        "Y",
        ((x0 + x1) / 2, layout["door_y"], 0.008),
        False,
        tuple(sorted((0, layout["mirror"] * DOOR_TRAVEL))),
    )
    joint("sweep", "cctv", "frame", 1.8, [cylinder(0.117, 0.099)], "Z", layout["camera"])


class Security:
    def __init__(self, layout):
        self.layout = layout
        self.heading = patrol(layout, 0)[2]
        self.phase = 0.0
        self.start = self.targets(0, False)
        self.rig = Articulation(
            ArticulationCfg(
                prim_path=ROOT,
                spawn=None,
                init_state=ArticulationCfg.InitialStateCfg(
                    joint_pos=dict(zip(("motor_" + j for j in JOINTS), self.start.tolist()))
                ),
                actuators={
                    "walk": drive("motor_walk_.*", 20500.0, 2650.0, 285.0, 0.62),
                    "pelvis": drive("motor_rise", 82000.0, 4400.0, 720.0, 0.40),
                    "turn": drive("motor_heading", 740.0, 82.0, 65.0, 1.55),
                    "door": drive("motor_shutter", 33000.0, 6400.0, 850.0, 0.87),
                    "pan": drive("motor_sweep", 60.0, 1.9, 3.0, 1.5),
                    "hips": drive("motor_hip_.*", 8500.0, 220.0, 108.0, 4.7),
                    "knees": drive("motor_knee_.*", 4500.0, 130.0, 72.0, 4.7),
                    "ankles": drive("motor_ankle_.*", 3100.0, 64.0, 45.0, 4.7),
                    "arms": drive("motor_shoulder_.*", 460.0, 27.0, 25.0, 3.0),
                },
            )
        )

    def targets(self, t, opened):
        x, y, angle, speed = patrol(self.layout, t)
        self.heading += remainder(angle - self.heading, tau)
        self.phase += tau * speed / 0.94 * CONTROL_S
        q = [x, y, self.heading, self.layout["mirror"] * DOOR_TRAVEL if opened else 0.0, pan(self.layout, t)]
        # The supporting leg is straight. Lower the pelvis to keep its sole
        # level with the marble, then flex the opposite knee on the return arc.
        scale = speed / NUMBERS["guard_speed_m_s"][1]
        scale = scale * scale * (3 - 2 * scale)
        stride = 0.207 * sin(self.phase) * scale
        for sign in (1, -1):
            swing = sign * stride
            knee = 0.57 * max(0, -sign * cos(self.phase)) ** 2 * scale
            hip = swing - 0.504 * knee
            q.extend((hip, knee, -hip - knee, -0.752 * swing if sign > 0 else -0.34 - 0.036 * swing))
        q.append((HIP_Z - 0.089) * (cos(stride) - 1))
        return np.array(q)

    def begin(self, sim):
        self.order = [self.rig.joint_names.index("motor_" + n) for n in JOINTS]
        self.q = torch.zeros(1, len(JOINTS))
        self.dq = torch.zeros_like(self.q)
        self.reset_pose(self.start)
        robot = [
            "/World/ridgeback/" + b
            for b in (
                "base_link",
                "panda_link0",
                "panda_link1",
                "panda_link2",
                "panda_link3",
                "panda_link4",
                "panda_link5",
                "panda_link6",
                "panda_link7",
                "panda_hand",
                "panda_leftfinger",
                "panda_rightfinger",
            )
        ]
        self.contacts = sim.physics_sim_view.create_rigid_contact_view(
            CONTACTS, filter_patterns=[robot] * len(CONTACTS)
        )

    def reset_pose(self, q):
        self.last = q
        self.q.numpy()[0, self.order] = q
        self.rig.write_joint_state_to_sim(self.q, torch.zeros_like(self.q))
        self.send(q, np.zeros_like(q))

    def send(self, q, dq):
        self.q.numpy()[0, self.order] = q
        self.dq.numpy()[0, self.order] = dq
        self.rig.set_joint_position_target(self.q)
        self.rig.set_joint_velocity_target(self.dq)
        self.rig.write_data_to_sim()

    def drive(self, t, opened):
        q = self.targets(t, opened)
        dq = (q - self.last) / CONTROL_S
        dq[3] = 0.0
        self.send(q, dq)
        self.last = q

    def state(self):
        return self.rig.root_physx_view.get_dof_positions().numpy()[0, self.order].astype(float)

    def contact(self, dt):
        return np.linalg.norm(self.contacts.get_contact_force_matrix(dt).numpy(), axis=-1).sum()
