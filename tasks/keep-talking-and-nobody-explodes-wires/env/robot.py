"""The robot of this task folder: a Franka Emika Panda with the Franka Hand, on a Clearpath Ridgeback.

Everything that belongs to one robot model stands here and only here: which files of MuJoCo Menagerie it needs,
where it sits on the base, its joints and actuators, the carrying pose, the point between the finger pads, how
far the hand opens, and how stiff the grip is. The task folders of the other robots differ from this one only
in this file, in env/assets.json, in task.json, and in the pages that name the robot (see RULES.md).
"""

import numpy as np

NAME = "Franka Emika Panda with the Franka Hand"
SHORT = "Panda"
FOLDERS = ["franka_emika_panda"]          # the folders of MuJoCo Menagerie that env/fetch_assets.py downloads
ARM_FILE = ("franka_emika_panda", "panda.xml")
ARM_ROOT = "link0"                         # the body of the arm file that is fixed to the base
MOUNT_QUAT = "1 0 0 0"                     # how the root sits on the column of the base
MOUNT_X = 0.15                             # m: how far ahead of the middle of the base the column carries the arm (own choice)
COLUMN = 0.30                              # m: how high the column on the base is, which carries the arm (own choice)

ARM_JOINTS = [f"arm/joint{i}" for i in range(1, 8)]
ARM_ACTUATORS = [f"arm/actuator{i}" for i in range(1, 8)]
GRIP_ACTUATOR = "arm/actuator8"
FINGER_JOINTS = ["arm/finger_joint1", "arm/finger_joint2"]
FINGER_START = [0.04, 0.04]                # open, at the start of a trial
HAND = "arm/hand"                          # the body whose frame points along the fingers (z) and their opening (y)
LEFT, RIGHT = "arm/left_finger", "arm/right_finger"
PAD_BODIES = [LEFT, RIGHT]                 # the bodies whose contact geoms get stiff, rough pads
TCP = np.array([0.0, 0.0, 0.1034])         # the point between the finger pads, in the frame of HAND
HOME = np.array([0.0, -0.6, 0.0, -2.3, 0.0, 1.75, 0.785])   # the carrying pose of the arm (own choice)
WRIST_FROM = -2.2                          # rad: the last joint can turn the hand from this far off straight, up to 2 pi more

GRIP_OPEN, GRIP_CLOSED = 255.0, 0.0        # commands of the gripper actuator
GRIP_WIDE = GRIP_OPEN                      # how far the hand opens above a peg before it goes down: 80 mm
GRIP_LOOSE = 255.0 * 0.016 / 0.04          # each finger 9 mm off the peg: enough to let go, and clear of the pegs beside it
GRIP_FORCE_N = 70.0                        # what the hand squeezes with (Franka data sheet, continuous force)


def attach(spec):
    """Adds what the arm file does not hold. The Franka Hand is part of panda.xml, so nothing."""


def tune(model, grip_u, finger_bodies):
    """Pads and grip, changed at load time, as references/physics.md of the Skill says."""
    for g in range(model.ngeom):
        if model.geom_bodyid[g] in finger_bodies and model.geom_contype[g]:
            model.geom_friction[g] = (2.0, 0.02, 0.001)
            model.geom_solref[g] = (0.004, 1.0)
            model.geom_priority[g] = 2
            model.geom_condim[g] = 4
    # The gripper of Menagerie is a soft position servo, which squeezes with about 3 N. The real
    # hand holds with 70 N (Franka data sheet, continuous force), so the servo gets a stiffer gain and that limit.
    kp = 2200.0
    model.actuator_gainprm[grip_u, 0] = kp * 0.04 / 255
    model.actuator_biasprm[grip_u, 1] = -kp
    model.actuator_biasprm[grip_u, 2] = -40.0
    model.actuator_forcerange[grip_u] = (-GRIP_FORCE_N, GRIP_FORCE_N)


def gap(sim):
    """How far the finger pads stand apart, in m: 0 when closed, 0.08 when open."""
    return float(sum(sim.data.qpos[a] for a in sim.finger_q))
GRIP_NARROW = 255.0 * 0.016 / 0.04         # the fingers open to 32 mm only, so that they pass between the neighbouring tabs
