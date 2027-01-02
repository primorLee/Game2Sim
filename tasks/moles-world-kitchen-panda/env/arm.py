"""The robot: a Franka Emika Panda arm with its own hand on the base of the Stanford TidyBot, all from MuJoCo Menagerie.

The base drives in all directions. The arm has seven joints, and the hand two fingers that slide.
Where the joints go for a place of the hand is found by a search that starts at the last place.
"""

import math
import re
from pathlib import Path

import mujoco
import numpy as np

FILES = Path(__file__).resolve().parent / "tidybot"  # only the base is used
FOOT = .335  # m, height of the plate on which the arm stands
HOME = np.array([0, -1.0, 0, -2.7, 0, 3.2, .785])  # the search starts here, and the free joint stays near it
PADS = r"arm/(left|right)_finger\d"  # the shapes that may touch what the hand takes
FORCE = 120.0  # N, the most that the motor gives to both fingers together. The real hand holds with up to 70 N


def fingers(close):
    """What the motor of the hand is told. 0 is closed, and 255 is open."""
    return 0 if close else 255


def _model(folder, name):
    """A published model with its files as bytes, so that a path with any letters works."""
    here = Path(__file__).resolve().parent / folder
    text = re.sub(r"<keyframe>.*?</keyframe>", "", (here / name).read_text(encoding="utf-8"), flags=re.S).replace('meshdir="assets"', "")
    return mujoco.MjSpec.from_string(text, assets={p.name: p.read_bytes() for p in here.iterdir() if p.suffix in (".obj", ".stl", ".msh")})


def _spec():
    """The published arm, with two changes: the motor of the hand is stronger, and the finger pads are like the rubber pads of the Robotiq gripper."""
    s = _model("panda", "panda.xml")
    hand = s.body("hand")
    hand.add_site(name="tip", pos=[0, 0, .1034])
    hand.add_camera(name="wrist", pos=[.07, 0, .02], quat=[0.1349, 0.6941, 0.6941, 0.1349], fovy=55)
    for side in ("left", "right"):
        for k, shape in enumerate(s.body(f"{side}_finger").geoms):
            if shape.contype:
                shape.name, shape.priority, shape.friction[0] = f"{side}_finger{k}", 1, .7
                shape.solref, shape.solimp[:3] = [.004, 1], [.95, .99, .001]
    motor = s.actuator("actuator8")
    motor.name, motor.gainprm[0], motor.biasprm[1], motor.biasprm[2], motor.forcerange = "fingers", 12000 * .04 / 255, -12000, -120, [-FORCE, FORCE]
    for body in s.bodies[1:]:
        body.gravcomp = 1  # the real arm carries its own weight
    return s


_m = _spec().compile()  # the arm alone, to find where its joints go
_d = mujoco.MjData(_m)
_motors = [k for k in range(_m.nu) if _m.actuator(k).name != "fingers"]
_j = [int(_m.actuator_trnid[k, 0]) for k in _motors]
_q, _v = _m.jnt_qposadr[_j], _m.jnt_dofadr[_j]
MOTORS = tuple("arm/" + _m.actuator(k).name for k in _motors)
JOINTS = tuple("arm/" + _m.joint(k).name for k in _j)
FINGERS = "arm/fingers"
_low, _high = _m.jnt_range[_j, 0] + .02, _m.jnt_range[_j, 1] - .02
_tip = _m.site("tip").id


def _search(q, far, high, pitch, steps):
    """Newton steps from the joints q. Returns the joints, and how much is missing in m or rad."""
    place, ahead = np.array([far, 0, high - FOOT]), np.array([math.sin(pitch), 0, math.cos(pitch)])
    for _ in range(steps):
        _d.qpos[_q] = q
        mujoco.mj_kinematics(_m, _d)
        mujoco.mj_comPos(_m, _d)
        turn = _d.site_xmat[_tip].reshape(3, 3)
        side = turn[:, 1] * (1 if turn[1, 1] >= 0 else -1)  # the fingers close from the left and the right
        miss = np.r_[place - _d.site_xpos[_tip], np.cross(turn[:, 2], ahead) + .5 * np.cross(side, (0, 1, 0))]
        if np.abs(miss).max() < 1e-5:
            break
        jac = np.zeros((6, _m.nv))
        mujoco.mj_jacSite(_m, _d, jac[:3], jac[3:], _tip)
        jac = jac[:, _v]
        back = jac.T @ np.linalg.inv(jac @ jac.T + 1e-5 * np.eye(6))
        move = back @ miss + .1 * (np.eye(len(q)) - back @ jac) @ (HOME - q)
        q = np.clip(q + np.clip(move, -.2, .2), _low, _high)
    return q, float(np.abs(miss).max())


class Follow:
    """Remembers the last place, so that the arm moves without a jump."""

    def __init__(self):
        self.place, self.q = None, None

    def __call__(self, far, high, pitch):
        """Joint angles for finger pads `far` m in front of the middle of the base and `high` m above the ground.

        `pitch` is the angle between the gripper and straight up: at a right angle it points forward, at pi it points down.
        """
        if self.place != (far, high, pitch):
            q, miss = _search(HOME if self.q is None else self.q, far, high, pitch, 400 if self.q is None else 40)
            if miss > 1e-3:
                raise ValueError(f"the arm cannot reach {far:.2f} m out at a height of {high:.2f} m")
            self.place, self.q = (far, high, pitch), q
        return self.q


def parts():
    """The pieces of the base that belong into the scene. The arm is added to them in build()."""
    text = (FILES / "tidybot.xml").read_text(encoding="utf-8")
    for a, b in (('body name="base_link"', 'body name="base"'), ("joint_x", "x"), ("joint_y", "y"), ("joint_th", "yaw")):
        text = text.replace(a, b)
    text = re.sub(r'material="(\w+)"', r'material="bot_\1"', text)
    cut = lambda tag: text[text.index(f"<{tag}>") + len(tag) + 2:text.rindex(f"</{tag}>")]
    body, start = cut("worldbody"), text.index("<default>") + 9
    return {"defaults": text[start:text.index("  </default>\n\n  <asset>")], "meshes": "".join(line for line in cut("asset").splitlines(True) if re.search(r'file="base_', line)),
            "body": body[:body.index('<body name="gen3/base_link"')] + f'<site name="foot" pos="0 0 {FOOT}"/></body>', "contact": "", "tendon": "", "equality": "", "actuators": ""}


MATERIALS = {"bot_black": ".11 .11 .10 1", "bot_gray": ".63 .65 .65 1", "bot_dark_gray": ".35 .38 .37 1"}


def materials():
    """The colors of the base, for a scene without the real look."""
    return "".join(f'<material name="{name}" rgba="{rgba}"/>' for name, rgba in MATERIALS.items())


def meshes(xml):
    """The mesh files of the base that a scene names, as bytes, so that a path with any letters works."""
    return {name: (FILES / name).read_bytes() for name in set(re.findall(r'file="([\w.]+)"', xml)) if (FILES / name).exists()}


def build(scene, files):
    """The simulator model: the scene with the base, and the arm on top of it."""
    whole = mujoco.MjSpec.from_string(scene, assets=files)
    whole.attach(_spec(), site=whole.site("foot"), prefix="arm/")
    whole.camera("arm/wrist").name = "wrist"
    return whole.compile()
