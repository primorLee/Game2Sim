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
MOUNT_X = 0.22                             # m: how far ahead of the middle of the base the column carries the arm (own choice)
MOUNT_Y = -0.15                            # m: how far to the left of the middle line of the base (own choice). To the right, so that the arm leaves the view of the head camera free
COLUMN = 0.30                              # m: how high the column on the base is, which carries the arm (own choice)

ARM_JOINTS = [f"arm/{n}_joint" for n in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")]
ARM_ACTUATORS = [f"arm/{n}" for n in ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")]
GRIP_ACTUATOR = "arm/grip/fingers_actuator"
FINGER_JOINTS = ["arm/grip/right_driver_joint", "arm/grip/left_driver_joint"]
FINGER_START = [0.0, 0.0]                  # open, at the start of a trial
HAND = "arm/grip/base"                     # the body whose frame points along the fingers (z) and their opening (y)
LEFT, RIGHT = "arm/grip/left_pad", "arm/grip/right_pad"
PAD_BODIES = ["arm/grip/left_pad", "arm/grip/right_pad", "arm/grip/left_silicone_pad", "arm/grip/right_silicone_pad"]
TCP = (0.0, 0.0, 0.1400)         # a point on the pads, 9 mm from their tips, as for the Panda
HOME = (0.054, -1.912, 1.5066, -1.1654, -1.571, 0.0541)   # the carrying pose (own choice): the same point as the Panda, 0.53 m ahead and 1.07 m up
WRIST_FROM = -3.0                          # rad: the last joint turns by a full turn either way, so any start is fine

GRIP_OPEN, GRIP_CLOSED = 0.0, 255.0        # commands of the gripper actuator: 0 is open, 85 mm
GRIP_WIDE = 24.0                           # 78 mm: how far the hand opens, about as far as the Franka Hand (80 mm), and clear of the parts beside it in a well
GRIP_LOOSE = 165.0                         # 32 mm: each finger 9 mm off the peg, to let go and stay clear of the pegs beside it


def attach(spec):
    """Mounts the 2F-85 on the flange of the UR5e, at the site that Menagerie puts there for it."""
    from env import world as W

    W.attach(spec, spec.site("arm/attachment_site"), W.MENAGERIE / GRIPPER_FILE[0] / GRIPPER_FILE[1], "base_mount", "arm/grip/")
    # The contact capsules of Menagerie lie up to 26 mm under the skin of the larger links. So the visible shells of
    # these links touch too, each as its convex hull.
    for body in ("base", "shoulder_link", "upper_arm_link", "forearm_link"):
        for geom in spec.body("arm/" + body).geoms:
            if geom.contype == 0 and geom.conaffinity == 0:
                geom.contype = geom.conaffinity = 1
                geom.mass = 0          # the links keep the weight of the file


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
    import numpy as np

    d = sim.data
    y = d.xmat[sim.hand].reshape(3, 3)[:, 1]
    return float(abs(np.dot(d.xpos[sim.left] - d.xpos[sim.right], y))) - PAD_OFFSET


PAD_OFFSET = 0.0133                        # m: how far the frames of the two pads stand apart when the pads touch (measured)
