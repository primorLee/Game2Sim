"""The robot of this task folder: a Universal Robots UR5e with a Robotiq 2F-85 gripper, on a Clearpath Ridgeback.

Everything that belongs to one robot model stands here and only here: which files of MuJoCo Menagerie it needs,
where it sits on the base, its joints and actuators, the carrying pose, the point between the finger pads, how
far the hand opens, and how stiff the grip is. The task folders of the other robots differ from this one only
in this file, in env/assets.json, in task.json, and in the pages that name the robot (see RULES.md).
"""

NAME = "Universal Robots UR5e with a Robotiq 2F-85 gripper"
SHORT = "UR5e"
FOLDERS = ["universal_robots_ur5e", "robotiq_2f85"]   # the folders of MuJoCo Menagerie that env/fetch_assets.py downloads
ARM_FILE = ("universal_robots_ur5e", "ur5e.xml")
GRIPPER_FILE = ("robotiq_2f85", "2f85.xml")
ARM_ROOT = "base"                          # the body of the arm file that is fixed to the base
MOUNT_QUAT = "0 0 0 1"                     # turned by half a turn against Menagerie, so that the arm works forward
MOUNT_X = 0.30                             # m: how far ahead of the middle of the base the column carries the arm (own choice), so that every point of the work is in reach
COLUMN = 0.45                              # m: how high the column on the base is (own choice). 15 cm more than for the Panda, so that the UR5e reaches the carrying point 1.36 m up

ARM_JOINTS = [f"arm/{n}_joint" for n in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")]
ARM_ACTUATORS = [f"arm/{n}" for n in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")]
GRIP_ACTUATOR = "arm/grip/fingers_actuator"
FINGER_JOINTS = ["arm/grip/right_driver_joint", "arm/grip/left_driver_joint"]
FINGER_START = [0.0, 0.0]                  # open, at the start of a trial
HAND = "arm/grip/base"                     # the body whose frame points along the fingers (z) and their opening (y)
LEFT, RIGHT = "arm/grip/left_pad", "arm/grip/right_pad"
PAD_BODIES = ["arm/grip/left_pad", "arm/grip/right_pad", "arm/grip/left_silicone_pad", "arm/grip/right_silicone_pad"]
TCP = (0.0, 0.0, 0.1414)         # 8 mm above the finger tips, as the point of the Panda is, in the frame of HAND
HOME = (-0.6211, -2.3297, 2.0772, -1.3183, -1.5708, -0.621)   # the carrying pose (own choice): the same point as the Panda, 0.53 m ahead and 1.07 m up
WRIST_FROM = -3.0                          # rad: the last joint turns by a full turn either way, so any start is fine

GRIP_OPEN, GRIP_CLOSED = 0.0, 255.0        # commands of the gripper actuator: 0 is open, 85 mm
GRIP_WIDE = 0.0                            # how far the hand opens above a bar before it goes down: fully, 85 mm
GRIP_LOOSE = 0.0                           # this task lets go by opening fully
# The grip is the position servo of Menagerie, unchanged. Only the pads are made rough and stiff, see tune()


def attach(spec):
    """Mounts the 2F-85 on the flange of the UR5e, at the site that Menagerie puts there for it."""
    from env import world as W

    W.attach(spec, spec.site("arm/attachment_site"), W.MENAGERIE / GRIPPER_FILE[0] / GRIPPER_FILE[1], "base_mount", "arm/grip/")


def tune(model, grip_u, finger_bodies):
    """Pads and grip, changed at load time, as references/physics.md of the Skill says."""
    for g in range(model.ngeom):
        if model.geom_bodyid[g] in finger_bodies and model.geom_contype[g]:
            model.geom_friction[g] = (2.0, 0.02, 0.001)
            model.geom_solref[g] = (0.004, 1.0)
            model.geom_priority[g] = 2
            model.geom_condim[g] = 4


def gap(sim):
    """How far the finger pads stand apart, in m, along the direction in which they open."""
    import numpy as np  # here, so that the checks can read this file without numpy

    d = sim.data
    y = d.xmat[sim.hand].reshape(3, 3)[:, 1]
    return float(abs(np.dot(d.xpos[sim.left] - d.xpos[sim.right], y))) - PAD_OFFSET


PAD_OFFSET = 0.0133                        # m: how far the frames of the two pads stand apart when the pads touch (measured)
