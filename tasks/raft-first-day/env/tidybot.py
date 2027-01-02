"""The robot: Stanford TidyBot, a Kinova Gen3 arm with a Robotiq 2F-85 gripper on a base that drives in every direction.

The model comes from MuJoCo Menagerie. There, the base jumps to any place with the force of a train. Here it gets
speeds, and its force has a limit, so that it stops when it meets something. Everything that only this robot has is in this
file and in env/arm.py.
"""

from pathlib import Path

MODEL = Path(__file__).parent.parent / "downloads/mujoco_menagerie/stanford_tidybot/tidybot.xml"
ARM = tuple(f"joint_{n}" for n in range(1, 8))
FASTEST = (*[1.39] * 4, *[1.22] * 3)  # rad/s, the limits of the Kinova Gen3
LAG = (*[0.035] * 4, *[0.08] * 3)  # s, how far the motors of the model stay behind a moving goal, measured
GEAR = (*[0.1] * 4, *[0.03] * 3)  # kg m^2, what the gears add to the weight of each joint. The model has none, and its light wrist spins out of control without it
GRIPPER, OPEN, CLOSED = "fingers_actuator", 0, 255
SQUEEZE = 11  # Nm in its drive, which is about 100 N at each finger. The real one can do up to 235 N, and the model is set to 45 N
PADS = (("left_pad1", "left_pad2"), ("right_pad1", "right_pad2"))  # the two sides that hold a thing
DRIVE = {"joint_x": (3000, 250), "joint_y": (3000, 250), "joint_th": (300, 80)}  # force for each m/s or rad/s that is missing, and the limit, in N or Nm


def robot(colour=(0.3, 0.3, 0.3, 1)):
    """One TidyBot with a colored top plate. Its base stands at the origin until somebody moves it."""
    import mujoco

    spec = mujoco.MjSpec.from_file(str(MODEL))
    for key in list(spec.keys):
        spec.delete(key)
    for name, (push, limit) in DRIVE.items():
        actuator = spec.actuator(name)
        actuator.set_to_velocity(kv=push)
        actuator.forcelimited, actuator.forcerange = True, [-limit, limit]
    camera = spec.camera("base")  # it looks ahead, and not at the floor
    camera.alt.type, camera.quat = mujoco.mjtOrientation.mjORIENTATION_QUAT, [0.5, 0.5, -0.5, -0.5]
    for geom in spec.body("base_link").geoms:
        if geom.meshname == "top_plate" and not geom.contype:
            geom.material, geom.rgba = "", colour
    for body in spec.body("gen3/base_link").find_all("body"):  # the real arm carries its own weight, and its motors pay for that here too
        body.gravcomp = 1
    for name, gear in zip(ARM, GEAR):
        joint = spec.joint(name)
        joint.actgravcomp, joint.armature = True, gear
    spec.actuator(GRIPPER).forcerange = [-SQUEEZE, SQUEEZE]
    for side in PADS:  # rubber
        for name in side:
            geom = spec.geom(name)
            geom.condim, geom.friction = 4, [1.0, 0.02, 0.0001]
    # the middle of the pads when they hold a handle. x points out of the gripper, y from the right finger to the left one, and z to the side of the camera
    spec.body("base").add_site(name="tip", pos=[0, 0, 0.143], quat=[0, 0.7071068, 0, 0.7071068], size=[0.004] * 3, group=4)
    return spec
