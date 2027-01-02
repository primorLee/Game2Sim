"""The robot of this task folder: a Kinova Gen3 (7 joints) with a Robotiq 2F-85 gripper, on a Clearpath Ridgeback.

Everything that belongs to one robot model stands here and only here: which files of MuJoCo Menagerie it needs,
where it sits on the base, its joints and actuators, the carrying pose, the point between the finger pads, how
far the hand opens, and how stiff the grip is. The task folders of the other robots differ from this one only
in this file, in env/assets.json, in task.json, and in the pages that name the robot (see RULES.md).
"""

import numpy as np

NAME = "Kinova Gen3 (7 joints) with a Robotiq 2F-85 gripper"
SHORT = "Gen3"
FOLDERS = ["kinova_gen3", "robotiq_2f85"]   # the folders of MuJoCo Menagerie that env/fetch_assets.py downloads
ARM_FILE = ("kinova_gen3", "gen3.xml")
GRIPPER_FILE = ("robotiq_2f85", "2f85.xml")
ARM_ROOT = "base_link"                        # the body of the arm file that is fixed to the base
MOUNT_QUAT = "1 0 0 0"                     # as Menagerie has it
MOUNT_X = 0.37                             # m: how far ahead of the middle of the base the column carries the arm (own choice). 15 cm more than for the Panda, because the links of the Gen3 are shorter
COLUMN = 0.50                              # m: how high the column on the base is, which carries the arm (own choice). 20 cm more than for the Panda, so that the wrist keeps away from its limits over the far rows

ARM_JOINTS = [f"arm/joint_{i}" for i in range(1, 8)]
ARM_ACTUATORS = [f"arm/joint_{i}" for i in range(1, 8)]
GRIP_ACTUATOR = "arm/grip/fingers_actuator"
FINGER_JOINTS = ["arm/grip/right_driver_joint", "arm/grip/left_driver_joint"]
FINGER_START = [0.0, 0.0]                  # open, at the start of a trial
HAND = "arm/grip/base"                     # the body whose frame points along the fingers (z) and their opening (y)
LEFT, RIGHT = "arm/grip/left_pad", "arm/grip/right_pad"
PAD_BODIES = ["arm/grip/left_pad", "arm/grip/right_pad", "arm/grip/left_silicone_pad", "arm/grip/right_silicone_pad"]
TCP = np.array([0.0, 0.0, 0.1245])         # a point on the pads, 13 mm above their lower edge, so that the pads stay above the models of the pieces
HOME = np.array([0.028, -0.1309, 3.1224, -2.1358, -0.0028, -1.1367, -1.5607])                         # the carrying pose (own choice): the same point as the Panda, 0.6 m ahead and 1.07 m up
WRIST_FROM = -3.0                          # rad: the last joint turns by a full turn either way, so any start is fine

GRIP_OPEN, GRIP_CLOSED = 0.0, 255.0        # commands of the gripper actuator: 0 is open, 85 mm
GRIP_WIDE = 82.0                           # 60 mm: how far the hand opens above a peg before it goes down, clear of the pegs beside it
GRIP_LOOSE = 165.0                         # 32 mm: each finger 9 mm off the peg, to let go and stay clear of the pegs beside it
GRIP_FORCE_N = 20.0                        # the gripping force of the real 2F-85 ranges from 20 to 235 N (Robotiq data sheet). Own choice: the smallest


def attach(spec):
    """Mounts the 2F-85 on the bracelet of the Gen3, at the site that Menagerie puts there for a tool."""
    from env import world as W

    W.attach(spec, spec.site("arm/pinch_site"), W.MENAGERIE / GRIPPER_FILE[0] / GRIPPER_FILE[1], "base_mount", "arm/grip/")


ARM_KV = (20.0, 10.0)                      # N m s/rad: damping of the large and the small joint servos, see tune()


def tune(model, grip_u, finger_bodies):
    """Pads, grip, and joint servos, changed at load time, as references/physics.md of the Skill says.

    The position servos of the Gen3 in Menagerie have kp 2000 and kv 100 (large joints), kp 500 and kv 50 (small
    joints). With that much damping the joints trail their targets by 50 to 100 ms, and the fingers drag a peg
    sideways while the hand lifts. The real arm runs its own joint controllers at 1 kHz and follows closely. So the
    damping is lowered to ARM_KV, with the same stiffness and the same torque limits.
    """
    import mujoco

    for u in range(model.nu):
        if model.actuator_trntype[u] == mujoco.mjtTrn.mjTRN_JOINT and model.actuator(u).name.startswith("arm/joint_"):
            kp = model.actuator_gainprm[u, 0]
            model.actuator_biasprm[u, 2] = -(ARM_KV[0] if kp > 1000 else ARM_KV[1])
    for g in range(model.ngeom):
        if model.geom_bodyid[g] in finger_bodies and model.geom_contype[g]:
            model.geom_friction[g] = (2.0, 0.02, 0.001)
            model.geom_solref[g] = (0.004, 1.0)
            model.geom_priority[g] = 2
            model.geom_condim[g] = 4


def gap(sim):
    """How far the finger pads stand apart, in m, along the direction in which they open."""
    d = sim.data
    y = d.xmat[sim.hand].reshape(3, 3)[:, 1]
    return float(abs(np.dot(d.xpos[sim.left] - d.xpos[sim.right], y))) - PAD_OFFSET


PAD_OFFSET = 0.0133                        # m: how far the frames of the two pads stand apart when the pads touch (measured)
