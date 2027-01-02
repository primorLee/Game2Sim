"""The robot: a PAL Robotics TIAGo with the five fingers of its Hey5 hand, put together from two published models.

TIAGo comes from MuJoCo Menagerie, where it has a gripper. PAL sells the same arm with the Hey5 hand, and its
description is a file for ROS. MuJoCo cannot read that file, so the hand is built here with the numbers in it.

Two joints roll on each other at every knuckle of the real hand. Here each knuckle is one joint between them, so the
hand has 19 joints. Three motors move them: one the thumb, one the index finger, and one the three others. A motor
first swings its fingers together and then bends them.
"""

import math
from pathlib import Path

DOWNLOADS = Path(__file__).parent.parent / "downloads"
ARM = ("torso", *(f"arm {n}" for n in range(1, 8)))  # the joints that bring the hand to a place
# the finger, the place of its root in the palm, how it is turned there, and how far the motor swings it before it bends
FINGERS = {"index": ((0.1265, 0.0042, 0.0265), -30, 30), "middle": ((0.1335, 0.0042, 0.007), 0, 0),
           "ring": ((0.1265, 0.0042, -0.0125), 15, -15), "little": ((0.1165, 0.0042, -0.032), 30, -30)}
ROLL, BONE = 0.013, 0.009  # m, between the two joints of a knuckle, and from there to the next knuckle
MOTORS = {"thumb": ("thumb",), "index": ("index",), "rest": ("middle", "ring", "little")}
SWING = 0.3  # the share of a motor's way that swings the fingers, before they bend
FINGER_NM = 0.25  # the torque at a knuckle
DARK = [0.13, 0.13, 0.14, 1]


def _turn(axis, degrees):
    half = math.radians(degrees) / 2
    return [math.cos(half), *(math.sin(half) * a for a in axis)]


def _times(p, q):
    a, b, c, d = p
    e, f, g, h = q
    return [a * e - b * f - c * g - d * h, a * f + b * e + c * h - d * g, a * g - b * h + c * e + d * f, a * h + b * g - c * f + d * e]


def _hand(spec, wrist):
    """Builds the hand on the flange of the arm. In the palm, x points along the fingers, y out of the palm, and z to the thumb."""
    import mujoco

    mesh, box = mujoco.mjtGeom.mjGEOM_MESH, mujoco.mjtGeom.mjGEOM_BOX
    for name in ("palm", "palm_collision", "finger_abd_collision", "finger_flex_collision", "finger_flex_tip_collision", "thumb_abd_collision"):
        spec.add_mesh(name=f"hey5 {name}", file=str((DOWNLOADS / f"hey5_description/meshes/{name}.stl").resolve()), inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_CONVEX)
    spec.add_material(name="hey5", rgba=DARK, roughness=0.55, metallic=0)
    palm = wrist.add_body(name="palm", pos=[0, 0, 0.0766], quat=_times(_turn((0, 1, 0), -90), _turn((1, 0, 0), -90)))
    palm.add_geom(type=mesh, meshname="hey5 palm", material="hey5", mass=0, contype=0, conaffinity=0, group=1)
    palm.add_geom(name="palm", type=mesh, meshname="hey5 palm_collision", mass=0.4, group=3)

    def part(parent, name, pos, quat, limits, shape, mass):
        body = parent.add_body(name=name, pos=pos, quat=quat)
        body.add_joint(name=name, axis=[0, 0, 1], range=[math.radians(a) for a in limits], limited=True, damping=0.02, armature=0.0003, frictionloss=0.002)
        body.add_geom(name=name, type=mesh, meshname=f"hey5 {shape}_collision", material="hey5", mass=mass, group=1)
        spec.add_actuator(name=name, trntype=mujoco.mjtTrn.mjTRN_JOINT, target=name, ctrllimited=True, ctrlrange=[math.radians(a) for a in limits],
                          forcelimited=True, forcerange=[-FINGER_NM, FINGER_NM]).set_to_position(kp=2.0, kv=0.06)
        return body

    def bend(parent, name, start, turn, tip, count):
        for knuckle in range(1, count + 1):
            last = knuckle == count
            # the knuckle turns half way between its two rolling joints, and the bone begins behind it
            body = part(parent, f"{name} {knuckle}", [start + ROLL / 2, *tip], turn, (0, 90), "finger_flex_tip" if last else "finger_flex", 0.025 if last else 0.019)
            body.first_geom().pos = [ROLL / 2, 0, 0]
            parent, start, turn, tip = body, ROLL / 2 + BONE, [1, 0, 0, 0], (0, 0)
        return parent, ROLL / 2

    for name, (root, turned, swing) in FINGERS.items():
        quat = _times(_turn((0, 1, 0), turned), _turn((1, 0, 0), -90)) if turned else _turn((1, 0, 0), -90)
        swings = part(palm, name, root, quat, sorted((0, swing)) if swing else (-1, 1), "finger_abd", 0.018)
        last, bone = bend(swings, name, BONE, _turn((1, 0, 0), 90), (0, 0), 3)
        last.add_site(name=f"{name} tip", pos=[bone + 0.026, 0.004, 0], size=[0.004] * 3, group=4)
    swings = part(palm, "thumb", (0.0901, 0.0134, 0.038), _turn((0, 1, 0), -65), (0, 90), "thumb_abd", 0.014)
    last, bone = bend(swings, "thumb", 0.0355 - ROLL, _turn((1, 0, 0), -65.56), (0.003, 0), 2)
    last.add_site(name="thumb tip", pos=[bone + 0.026, 0.004, 0], size=[0.004] * 3, group=4)
    palm.add_site(name="palm", pos=[0.085, 0.022, 0], size=[0.004] * 3, group=4)
    palm.add_site(name="pads", pos=[0.19, 0.016, 0], size=[0.004] * 3, group=4)  # the inner side of the straight fingers


def robot(number):
    """One TIAGo. It collides with the room and with the robots of every other number, and not with its own body, apart from the arm."""
    import mujoco

    spec = mujoco.MjSpec.from_file(str(DOWNLOADS / "mujoco_menagerie/pal_tiago/tiago_position.xml"))
    spec.compiler.fusestatic = False  # the palm stays a body of its own
    for key in list(spec.keys):
        spec.delete(key)
    for side in ("left", "right"):  # the hand takes the place of the gripper
        spec.delete(spec.actuator(f"gripper_{side}_finger_position"))
    for pair in list(spec.excludes):
        if "gripper" in pair.bodyname1 + pair.bodyname2:
            spec.delete(pair)
    for side in ("left", "right"):
        spec.delete(spec.body(f"gripper_{side}_finger_link"))
    wrist = spec.body("arm_7_link")
    for geom in list(wrist.geoms):
        if geom.meshname == "gripper_link":
            spec.delete(geom)
    wrist.mass = 0.3  # Menagerie counts the gripper as a part of the wrist
    wrist.ipos = [0, 0, 0.045]
    wrist.inertia = [0.0003, 0.0003, 0.0001]
    for actuator in spec.actuators:
        new = {"torso_lift_joint_position": "torso", "head_1_joint_position": "head pan", "head_2_joint_position": "head tilt",
               "wheel_left_joint_vel": "left wheel", "wheel_right_joint_vel": "right wheel"}.get(actuator.name)
        actuator.name = new or f"arm {actuator.name.split('_')[2]}"
    _hand(spec, wrist)
    spec.add_exclude(bodyname1="arm_5_link", bodyname2="arm_7_link")  # the wrist turns inside a fork, and the contact shape of the fork is filled
    mine, others = 1 << number, sum(1 << n for n in range(1, 5) if n != number)
    for geom in spec.geoms:
        if geom.contype == 0 and geom.conaffinity == 0:
            continue
        arm = geom.parent.name.startswith("arm")
        geom.contype, geom.conaffinity = mine | arm, 1 | others
    return spec


def fingers(**motors):
    """Where the knuckles go when the motors are at these shares of their way, from 0, open, to 1, closed."""
    out = {}
    for motor, share in motors.items():
        swing, bend = min(1.0, share / SWING), max(0.0, (share - SWING) / (1 - SWING))
        for name in MOTORS[motor]:
            out[name] = math.radians(75 * swing if name == "thumb" else FINGERS[name][2] * swing)
            for knuckle in range(1, 3 if name == "thumb" else 4):
                out[f"{name} {knuckle}"] = math.radians(80 if name == "thumb" else 72) * bend
    return out
