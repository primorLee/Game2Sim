"""The robot: a Universal Robots UR5e with an Allegro hand, on the wheeled base of Stanford TidyBot.

All three models come from MuJoCo Menagerie. The hand has four fingers with four motors each. A bracket holds it on the
flange, turned by 45 degrees, so that the arm comes from behind and above to a bar that lies, and to one that stands.
Everything that only this robot has is in this file and in env/arm.py.
"""

import math
from pathlib import Path

MODELS = Path(__file__).parent.parent / "downloads/mujoco_menagerie"
ARM = ("pan", "lift", "elbow", "wrist 1", "wrist 2", "wrist 3")
FASTEST = (3.0,) * 6  # rad/s. The limit of the UR5e is 3.14, and the joints go a little over their goal
LAG = (0.2,) * 6  # s, how far the motors of the model stay behind a moving goal: their damping divided by their stiffness
FINGERS = tuple(f"{finger}{n}" for finger in ("ff", "mf", "rf", "th") for n in range(4))  # index, middle, and ring finger, and the thumb. 0 swings to the side, and 1 to 3 bend
SQUEEZE, GEAR = 0.35, 0.001  # Nm at each joint of a finger, which is half of the most that the real hand can do, and kg m^2, what its gear adds to the weight of the finger
DRIVE = {"joint_x": (3000, 250), "joint_y": (3000, 250), "joint_th": (300, 80)}  # force for each m/s or rad/s that is missing, and the limit, in N or Nm
BRACKET, AWAY = math.radians(45), 0.125  # between the flange and a bar in the hand, and how far the middle of the grasp is in front of the flange, in m
GRASP = (0.025, 0.0, -0.014)  # the middle of a bar in the hand, as the palm sees it: x points out of the palm, y to the index finger, and z along the fingers


def posture(finger, thumb):
    """One angle for each motor of the hand, in rad: three fingers that do the same, and the thumb."""
    return dict(zip(FINGERS, (*finger, *finger, *finger, *thumb)))


# Each grasp is an open hand, a closed hand, and the part of the way between them in which each motor moves. No finger gets to
# the closed one when it holds something, so that each motor pushes as hard as it can.
AROUND = (posture((0, 1.1, 0.05, 0.05), (1.396, 0.05, -0.18, 0.3)), posture((0, 1.61, 1.70, 1.61), (1.396, 1.16, 1.6, 1.7)),
          posture(((0, 0.3), (0, 0.3), (0.25, 1), (0.25, 1)), ((0, 0.5), (0.3, 1), (0.3, 1), (0.3, 1))))  # the fingers go beside a bar first and then around it, and the thumb comes from the other side
ALONG = ({**AROUND[0], "th0": 0.263, "th1": 0.3, "th2": -0.18, "th3": 0.3}, {**AROUND[1], "th0": 0.263, "th1": 0.3, "th2": 0.0, "th3": 1.3}, AROUND[2])  # the same with the thumb along the handle of the hammer, where it does not hit the deck
BESIDE = (posture((0, 0.4, 1.2, 1.6), (0.6, 1.16, 1.5, 1.45)), posture((0, 1.61, 1.3, 1.7), (0.6, -0.1, 1.64, 1.72)),
          posture(((0, 0.8), (0, 0.8), (0.6, 1), (0, 1)), ((0, 0.5), (0, 0.6), (0, 0.6), (0, 0.6))))  # the bent thumb lies against one side of a flat handle, two bent fingers press on the other, and then pull it to the palm
SIDES = (("palm", *(f"{finger}_{part}" for finger in ("ff", "mf", "rf") for part in ("base", "proximal")), *(f"th_{part}" for part in ("base", "proximal", "medial", "distal", "tip"))),
         tuple(f"{finger}_{part}" for finger in ("ff", "mf", "rf") for part in ("medial", "distal", "tip")))  # the palm with the roots of the fingers and the thumb, and the ends of the fingers
PADS = tuple(tuple(f"{part} pad" for part in side) for side in SIDES)  # the two sides that hold a thing


def robot(colour=(0.3, 0.3, 0.3, 1)):
    """One robot with a colored top plate. Its base stands at the origin until somebody moves it."""
    import mujoco
    import numpy as np

    def quat(*axes):
        out = np.zeros(4)
        mujoco.mju_mat2Quat(out, np.column_stack(axes).astype(float).ravel())
        return out

    spec, arm, hand = (mujoco.MjSpec.from_file(str(MODELS / name)) for name in ("stanford_tidybot/base.xml", "universal_robots_ur5e/ur5e.xml", "wonik_allegro/right_hand.xml"))
    for key in list(arm.keys):
        arm.delete(key)
    spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
    for name, (push, limit) in DRIVE.items():
        actuator = spec.actuator(name)
        actuator.set_to_velocity(kv=push)
        actuator.forcelimited, actuator.forcerange = True, [-limit, limit]
    platform = spec.body("base_link")
    for geom in platform.geoms:
        if geom.meshname == "top_plate" and not geom.contype:
            geom.material, geom.rgba = "", colour
    platform.add_camera(name="base", pos=[0.2525, 0, 0.335], quat=[0.5, 0.5, -0.5, -0.5], fovy=52)  # it looks ahead, and not at the floor

    def rename(joint, actuator, name):
        joint.name = actuator.name = actuator.target = name
        return joint, actuator

    # the arm stands on the plate for it, and looks ahead when its first joint is at 0
    spec.attach(arm, prefix="arm ", frame=platform.add_frame(pos=[0, 0, 0.335], quat=[0, 0, 0, 1]))
    for name, old in zip(ARM, ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")):
        joint, _ = rename(spec.joint(f"arm {old}_joint"), spec.actuator(f"arm {old}"), name)
        joint.actgravcomp = True

    # the hand on its bracket
    flange, mount = spec.body("arm wrist_3_link"), spec.site("arm attachment_site")
    s, c = math.sin(BRACKET), math.cos(BRACKET)
    turn = np.array([[0, 0, 1], [c, -s, 0], [s, c, 0]])  # the axes of the flange, as the palm sees them: x along the fingers, and z out of the flange
    spec.attach(hand, prefix="hand ", frame=flange.add_frame(pos=mount.pos, quat=mount.quat))
    palm = spec.body("hand palm")
    palm.quat, palm.pos = quat(*turn.T), turn @ (AWAY * turn[2] - GRASP)
    for name in FINGERS:
        joint, actuator = rename(spec.joint(f"hand {name[:2]}j{name[2]}"), spec.actuator(f"hand {name[:2]}a{name[2]}"), name)
        joint.armature = GEAR
        actuator.set_to_position(kp=6, kv=0.2)
        actuator.forcelimited, actuator.forcerange = True, [-SQUEEZE, SQUEEZE]
    for name, rgba in (("black", [0.07, 0.07, 0.075, 1]), ("white", [0.75, 0.75, 0.73, 1])):
        material = spec.material(f"hand {name}")
        material.rgba, material.roughness, material.metallic = rgba, 0.6, 0
    for part in sum(SIDES, ()):  # rubber on the palm and on every link
        geom = next(geom for geom in spec.body(f"hand {part}").geoms if geom.contype)
        geom.name, geom.condim, geom.friction = f"{part} pad", 4, [1.0, 0.02, 0.0001]
        geom.priority, geom.solref, geom.solimp[:3] = 1, [0.004, 1], [0.95, 0.99, 0.001]  # like the pads of the 2F-85 in Menagerie. With softer ones, everything creeps out of the hand while the arm moves
    middle = np.array(GRASP) - AWAY * turn[2]
    rim = [middle + side * 0.034 * turn[1] for side in (1, -1)]
    outline = [*(p[:2] for p in rim), (-0.029, -0.005), (0.004, -0.056)]
    spec.add_mesh(name="bracket", uservert=[float(v) for x, y in outline for z in (-0.060, -0.004) for v in (x, y, z)])
    palm.add_geom(name="bracket", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="bracket", mass=0.25, rgba=[0.16, 0.16, 0.17, 1], group=2)
    for body in (spec.body("arm base"), *spec.body("arm base").find_all("body")):  # the real arm carries its own weight, and its motors pay for that here too
        body.gravcomp = 1

    # the middle of the grasp. x is the way that a gripper would point, which is along the bar, y goes from the fingers to the heel of the hand, and z into the palm
    palm.add_site(name="tip", pos=GRASP, quat=quat([0, 1, 0], [0, 0, -1], [-1, 0, 0]), size=[0.004] * 3, group=4)
    eye = np.array([-0.060, -0.090, 0.095])  # beside the flange, so that it looks over the back of the fingers at what the hand holds
    look = np.array([0.050, 0.080, -0.014]) - eye
    look /= np.linalg.norm(look)
    right = np.cross(look, [-1, -1, 0])
    right /= np.linalg.norm(right)
    palm.add_camera(name="wrist", pos=eye, quat=quat(right, np.cross(right, look), -look), fovy=60)
    return spec
