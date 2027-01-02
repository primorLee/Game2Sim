"""The robot: a Franka Emika Panda with its own hand of two fingers, on a base that drives in every direction.

The arm and the base come from MuJoCo Menagerie. The base is the one of Stanford TidyBot. There, it jumps to any place with
the force of a train. Here it gets speeds, and its force has a limit, so that it stops when it meets something. The arm stands
on a wedge on its top plate and leans forward. Upright, it does not reach the sea over the edge of the raft,
because its second joint stops 11 degrees below the horizon. Everything that only this robot has is in this file and in
env/arm.py.
"""

import math
from pathlib import Path

MODELS = Path(__file__).parent.parent / "downloads/mujoco_menagerie"
ARM = tuple(f"arm joint{n}" for n in range(1, 8))
FASTEST = (*[2.175] * 4, *[2.61] * 3)  # rad/s, the limits of the Panda
STIFF, DAMP = (*[2000] * 4, *[500] * 3), (*[100] * 4, *[25] * 3)  # Nm/rad and Nm s/rad. The model has 4500 and 450, and things creep out of a hand that is held so stiffly
LAG = tuple(damp / stiff for damp, stiff in zip(DAMP, STIFF))  # s, how far the motors stay behind a moving goal
LEAN, STANDS = math.radians(45), (-0.085, 0, 0.379)  # how far the arm leans forward, and where the middle of its foot is on the base
GRIPPER, OPEN, CLOSED, CLENCHED = "arm fingers", 0, 255, 382.5  # the last one doubles the grip, for blows with the hammer
SQUEEZE, MOST, CLOSING = 70, 140, 0.05  # N at each finger for as long as it likes, N for a moment, and m/s, from the data sheet of the hand. The model has about 1 N on a handle
GEAR = 3  # kg, what its gear adds to the weight of each finger. With the 0.1 kg of the model, the grip trembles under this force, and things creep out of it
PADS = tuple(tuple(f"arm {side} pad {n}" for n in range(1, 6)) for side in ("left", "right"))  # the two sides that hold a thing
DRIVE = {"joint_x": (3000, 250), "joint_y": (3000, 250), "joint_th": (300, 80)}  # force for each m/s or rad/s that is missing, and the limit, in N or Nm


def robot(colour=(0.3, 0.3, 0.3, 1)):
    """One Panda on wheels with a colored top plate. Its base stands at the origin until somebody moves it."""
    import mujoco

    spec = mujoco.MjSpec.from_file(str(MODELS / "stanford_tidybot/base.xml"))
    for name, (push, limit) in DRIVE.items():
        actuator = spec.actuator(name)
        actuator.set_to_velocity(kv=push)
        actuator.forcelimited, actuator.forcerange = True, [-limit, limit]
    base = spec.body("base_link")
    for geom in base.geoms:
        if geom.meshname == "top_plate" and not geom.contype:
            geom.material, geom.rgba = "", colour
        if geom.meshname == "arm_plate":  # the plate of the other arm
            spec.delete(geom)
    base.add_camera(name="base", pos=[0.2525, 0, 0.335], quat=[0.5, 0.5, -0.5, -0.5], fovy=52.2)  # the camera of TidyBot. It looks ahead

    arm = mujoco.MjSpec.from_file(str(MODELS / "franka_emika_panda/panda.xml"))
    for key in list(arm.keys):
        arm.delete(key)
    for number, stiff, damp in zip(range(1, 8), STIFF, DAMP):
        motor = arm.actuator(f"actuator{number}")
        motor.name, motor.gainprm[0], motor.biasprm[1:3] = f"joint{number}", stiff, [-stiff, -damp]
        arm.joint(f"joint{number}").actgravcomp = True
    for body in arm.worldbody.find_all("body"):  # the real arm carries its own weight, and its motors pay for that here too
        body.gravcomp = 1
    fingers, push = arm.actuator("actuator8"), 2 * SQUEEZE / CLOSING  # it opens or closes at its speed, until it meets something. Both fingers share its force
    fingers.name, fingers.ctrlrange, fingers.forcerange = "fingers", [OPEN, CLENCHED], [-2 * MOST, 2 * MOST]
    fingers.gainprm[0], fingers.biasprm[:3] = -2 * push * CLOSING / CLOSED, [push * CLOSING, 0, -push]
    for number, side in enumerate(("left", "right"), 1):
        finger = arm.joint(f"finger_joint{number}")
        finger.armature, finger.solref_limit = GEAR, [0.004, 1]
        pads = [geom for geom in arm.body(f"{side}_finger").geoms if geom.type == mujoco.mjtGeom.mjGEOM_BOX]
        for n, geom in enumerate(pads, 1):  # rubber
            geom.name, geom.condim, geom.friction = f"{side} pad {n}", 4, [1.0, 0.02, 0.0001]
            geom.solref, geom.solimp[:3], geom.priority = [0.004, 1], [0.95, 0.99, 0.001], 1
    c, s = math.cos(LEAN), math.sin(LEAN)
    low, high = ([STANDS[0] + x * c, STANDS[2] - x * s] for x in (0.072, -0.154))  # the two ends of the foot
    corners = [(x, y, z) for y in (-0.095, 0.095) for x, z in ((low[0], 0.325), (high[0], 0.325), low, high)]
    spec.add_mesh(name="wedge", uservert=[v for corner in corners for v in corner])
    base.add_geom(name="wedge", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="wedge", rgba=[0.35, 0.37, 0.37, 1], mass=2, group=2)
    spec.attach(arm, prefix="arm ", frame=base.add_frame(pos=STANDS, quat=[math.cos(LEAN / 2), 0, math.sin(LEAN / 2), 0]))
    hand = spec.body("arm hand")
    for name, pos, size in (("camera", (0.066, 0, -0.035), (0.0125, 0.045, 0.0125)), ("bracket", (0.042, 0, -0.022), (0.0125, 0.012, 0.003))):  # of the size of a depth camera
        hand.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_BOX, pos=pos, size=size, rgba=[0.1, 0.1, 0.1, 1], mass=0.035, group=2)
    hand.add_camera(name="wrist", pos=[0.066, 0, -0.022], quat=[0, 0.7071068, 0.7071068, 0], fovy=58)
    # the middle of the pads when they hold a handle. x points out of the hand, y from the right finger to the left one as the robot sees them, and z to the side of the camera
    hand.add_site(name="tip", pos=[0, 0, 0.1029], quat=[0, 0.7071068, 0, 0.7071068], size=[0.004] * 3, group=4)
    return spec
