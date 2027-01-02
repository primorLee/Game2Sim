"""The arm: a Franka Panda from MuJoCo Menagerie on a fixed column, and where its joints go for a place of the hand.

The arm turns to the work about its first joint and stays in one upright plane. So the joints follow from two triangles,
and no search is needed. The same place always gives the same joints.
"""

import math
import re
from pathlib import Path

FILES = Path(__file__).resolve().parent / "panda"
MOUNT = (0.20, 0.70)  # m, forward of the middle of the base, and height, as in the PandaOmron of robosuite with its column drawn in
TIP = 0.107 + 0.0584 + 0.0445  # m from the flange axis to the middle of the finger pads
LIMITS = ((-2.8973, 2.8973), (-1.7628, 1.7628), (-2.8973, 2.8973), (-3.0718, -0.0698), (-2.8973, 2.8973), (-0.0175, 3.7525), (-2.8973, 2.8973))
JOINTS = tuple(f"joint{k}" for k in range(1, 8))
GAINS = ((4500, 450, 87), (4500, 450, 87), (3500, 350, 87), (3500, 350, 87), (2000, 200, 12), (2000, 200, 12), (2000, 200, 12))  # as in Menagerie


def joints(far, high, turn, swing=0.0, tilt=0.0):
    """Joint angles for finger pads `far` m in front of the middle of the base and `high` m above the ground.

    `turn` rotates the gripper about the vertical. At 0 the fingers close from the left and the right.
    `swing` turns the whole arm about its column, to the left with a positive angle, and leaves the gripper's heading alone.
    `tilt` leans the gripper, so that what it holds tips forward, away from the column.
    """
    upper, fore = math.hypot(.316, .0825), math.hypot(.384, .0825)
    x = far - MOUNT[0] - .088 * math.cos(tilt) + TIP * math.sin(tilt)
    z = high + .088 * math.sin(tilt) + TIP * math.cos(tilt) - MOUNT[1] - .333  # the wrist, seen from the shoulder
    d = math.hypot(x, z)
    if not abs(upper - fore) < d < upper + fore:
        raise ValueError(f"the arm cannot reach {far:.2f} m out at a height of {high:.2f} m")
    inside = math.acos((upper**2 + fore**2 - d**2) / (2 * upper * fore))
    q4 = -(2 * math.pi - math.atan2(.316, .0825) - math.atan2(.384, .0825) - inside)
    wx = .0825 - .0825 * math.cos(q4) - .384 * math.sin(q4)  # the wrist for an upright upper arm
    wz = .316 + .384 * math.cos(q4) - .0825 * math.sin(q4)
    q2 = math.atan2(x, z) - math.atan2(wx, wz)
    q = (swing, q2, 0.0, q4, 0.0, q2 - q4 - tilt, math.pi / 4 - turn + swing)
    for name, angle, (low, high_) in zip(JOINTS, q, LIMITS):
        if not low <= angle <= high_:
            raise ValueError(f"{name} would have to turn to {angle:.2f} rad")
    return q


def parts(look, camera, pad):
    """The pieces of the model file that belong into the scene: defaults, meshes, bodies. Without the look, only what can be touched."""
    text = (FILES / "panda.xml").read_text(encoding="utf-8")
    between = lambda start, end: text[text.index(start) + len(start):text.index(end)]
    defaults, assets, body = between("<default>\n", "  </default>\n\n  <asset>"), between("<asset>", "</asset>"), between("<worldbody>", "</worldbody>")
    if not look:
        body = re.sub(r'\s*<geom [^>]*class="visual"/>', "", body)
        used = set(re.findall(r'mesh="(\w+)"', body))
        assets = "".join(line + "\n" for line in assets.splitlines() if "<mesh" in line and
                         (re.search(r'name="(\w+)"', line) or re.search(r'file="(\w+)\.', line)).group(1) in used)
    body = body.replace('<body name="link0" childclass="panda">', f'<body name="link0" childclass="panda" pos="{MOUNT[0]} 0 {MOUNT[1]}">')
    body = re.sub(r'<body name="(\w+)"', r'<body name="\1" gravcomp="1"', body)  # the real arm carries its own weight
    body = re.sub(r'\s*<geom class="fingertip_pad_collision_\d"/>', "", body)
    for side in ("left", "right"):  # wider flat tips in place of the small ones, 24 mm by 40 mm
        start = body.index(f'<body name="{side}_finger"')
        at = body.index("</body>", start)
        body = body[:at] + f'<geom name="{side}" type="box" size=".012 .004 .02" pos="0 .001 .0445" {pad}/>' + body[at:]
    body = body.replace('<body name="left_finger"', camera + '<body name="left_finger"')
    return defaults, assets, body


def meshes(xml):
    """The mesh files named in a scene, as bytes, so that a path with any letters works."""
    return {name: (folder / name).read_bytes() for name in set(re.findall(r'file="([\w.]+)"', xml)) for folder in (FILES, FILES.parent / "omron") if (folder / name).exists()}


def actuators():
    return "".join(f'<position name="{name}" joint="{name}" kp="{kp}" kv="{kv}" forcerange="-{most} {most}"/>' for name, (kp, kv, most) in zip(JOINTS, GAINS))
