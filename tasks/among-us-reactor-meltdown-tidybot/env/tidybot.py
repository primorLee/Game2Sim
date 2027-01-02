"""The robot: Stanford TidyBot, a Kinova Gen3 arm with a Robotiq 2F-85 gripper on a base that drives in every direction.

The model comes from MuJoCo Menagerie. There, the base jumps to any place with the force of a train. Here it gets
speeds, and its force has a limit, so that it stops when it meets another robot.
"""

from pathlib import Path

MODEL = Path(__file__).parent.parent / "downloads/mujoco_menagerie/stanford_tidybot/tidybot.xml"
ARM = tuple(f"joint_{n}" for n in range(1, 8))
GRIPPER = "fingers_actuator"  # from 0, open, to 255, closed
DRIVE = {"joint_x": (3000, 250), "joint_y": (3000, 250), "joint_th": (300, 80)}  # force for each m/s or rad/s that is missing, and the limit, in N or Nm


def robot(number, colour=(0.3, 0.3, 0.3, 1)):
    """One TidyBot with a colored top plate. Its base stands at the origin until somebody moves it, and every robot can touch every other one."""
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
    # x points out of the gripper, y from the right finger to the left one, and z to the side of the camera
    hand = spec.body("base")
    hand.add_site(name="tip", pos=[0, 0, 0.148], quat=[0, 0.7071068, 0, 0.7071068], size=[0.004] * 3, group=4)
    mine, others = 1 << number, sum(1 << n for n in range(1, 5) if n != number)
    for geom in spec.geoms:
        if geom.contype:
            geom.contype, geom.conaffinity = mine | (geom.parent.name != "base_link"), 1 | others
    return spec
