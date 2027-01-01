"""RE1V0 visual meshes in the link frames of the running Bullet robot."""

from xml.etree import ElementTree

import numpy as np

from env.stretch import description

from .geometry import DARK, X, body_pose, unit

WRIST_EYE = np.array([0.123, 0.068, -0.026])
WRIST_FOCUS = np.array([0.0, 0.203, 0.137])
PALETTE = {
    "base_link": "dce3e5",
    "link_mast": "373f43",
    "link_lift": "4a5357",
    "link_right_wheel": "23292c",
    "link_left_wheel": "23292c",
    "caster_link": "353e45",
    "link_gripper_fingertip_left": "323b3e",
    "link_gripper_fingertip_right": "323b3e",
    "link_gripper": "303f48",
    "link_gripper_finger_left": "586d73",
    "link_gripper_finger_right": "586d73",
    "link_head_tilt": "263238",
    "link_head_pan": "56656a",
    "laser": "172225",
    "link_head": "7d969a",
    "link_wrist_yaw": "96a3a6",
    "base_imu": "334657",
    "respeaker_base": "333840",
    "link_puller": "1c2427",
}


def triangles(file, scale):
    """Binary STL corners. Weld sub-millimetre details once for software rendering."""
    dt = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attr", "<u2")])
    data = np.fromfile(file, dtype=dt, offset=84)
    points = data["vertices"].astype(np.float64).reshape(-1, 3) * scale
    if len(points) > 6000:
        # Mean of points sharing a small voxel. Collision meshes remain untouched.
        cell = 0.00095 if len(points) > 90000 else 0.00058
        xyz = np.rint(points / cell).astype(np.int64)
        key = xyz @ np.array([1, 65536, 65536**2], dtype=np.int64)
        _, inverse, count = np.unique(key, return_inverse=True, return_counts=True)
        centers = np.stack([np.bincount(inverse, weights=z) / count for z in points.T], axis=1)
        points = centers[inverse]
    tri = points.reshape(-1, 3, 3)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    keep = np.linalg.norm(normal, axis=1) > 1.0e-10
    return tri[keep].reshape(-1, 3), unit(normal[keep]).repeat(3, axis=0)


def build(s, w):
    path = description()
    for link in ElementTree.parse(path).findall("link"):
        name = link.get("name")
        visual = link.find("visual/geometry/mesh")
        if visual is None or name == "camera_link":
            continue
        scale = [float(v) for v in visual.get("scale", "1 1 1").split()]
        xyz, normals = triangles(path.parent / visual.get("filename"), scale)
        s.group(w.arm.link[name])
        color = PALETTE.get(name, "7c9297" if name.startswith("link_arm") else "d2dce0")
        s.emit(xyz, normals, color, rough=0.38, metal=0.25)
    # The color camera is rendered as a housing around its actual optical frame.
    s.group(w.arm.link["camera_link"])
    s.box((0.006, 0, 0), (0.026, 0.092, 0.027), "b7c4c6", 0.003, metal=0.35)
    s.box((0.019, 0, 0), (0.002, 0.087, 0.022), "20262c", 0.0008)
    for y in (-0.033, -0.014, 0.009, 0.032):
        s.cyl((0.021, y, 0), 0.006, 0.002, "425664", X, 16, rough=0.1)
        s.cyl((0.022, y, 0), 0.004, 0.002, "1b252e", X, 16, rough=0.08)
    # Supplementary virtual camera rigidly mounted on the real yaw joint.
    s.group(w.arm.link["link_wrist_yaw"])
    s.pipe([(0.01, 0, 0), (0.082, 0.005, -0.025), WRIST_EYE], 0.006, "75848b", metal=0.63)
    s.box(WRIST_EYE, (0.034, 0.026, 0.029), DARK, 0.003)
    axis = unit(WRIST_FOCUS - WRIST_EYE)
    s.cyl(WRIST_EYE + 0.019 * axis, 0.011, 0.012, "263c46", axis, 20, rough=0.11)


def update(w, view, width, height, views):
    f = w.camera.scene.frame
    for link in w.arm.link.values():
        if link in f:
            f[link] = body_pose(w.b, w.robot, link)
    for name, body in w.parts.items():
        f[name] = body_pose(w.b, body)
    if view == "wrist":
        m = f[w.arm.link["link_wrist_yaw"]]
        point = WRIST_EYE + 0.028 * unit(WRIST_FOCUS - WRIST_EYE)
        eye = m[:3, :3] @ point + m[:3, 3]
        focus = m[:3, :3] @ WRIST_FOCUS + m[:3, 3]
        return w.camera.render(eye, focus, 69, width, height, up=-m[:3, 2])
    if view == "head":
        m = body_pose(w.b, w.robot, w.arm.link["camera_color_optical_frame"])
        eye = m[:3, 3] + 0.025 * m[:3, 2]
        return w.camera.render(eye, eye + m[:3, 2], 66, width, height, up=-m[:3, 1])
    return w.camera.render(*views[view], width, height)
