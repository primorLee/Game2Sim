"""MuJoCo scene and reset for the surgical organ-swap task.

The robot is the real Franka Emika Panda kinematics. Organs are rigid
anthropomorphic phantoms; this is a benchmark of dexterous handling, not a
soft-tissue medical simulator.
"""
from pathlib import Path
import math
import random

import mujoco

from env.rules import DONORS, FAILED, HZ, SOCKETS, TRAY, WASTE

ENV = Path(__file__).resolve().parent
SCENE = ENV / "scene.xml"
ROBOT_XML = ENV / "assets" / "panda.xml"
SUBSTEPS = 5
DT = 1.0 / HZ / SUBSTEPS
ARM_HOME = (0.0, 0.0, 0.0, -1.57079, 0.0, 1.57079, -0.7853)
GRIP_OPEN = 0.040
GRIP_CLOSED = 0.023
# Rest heights measured in this model after settling (metres).
REST = {"failed_liver": 0.6989, "failed_kidney": 0.6979,
        "donor_liver": 0.6949, "donor_kidney": 0.6939}
ORGAN_NAMES = ("failed_liver", "failed_kidney", "donor_liver", "donor_kidney")


def layout(seed):
    """The seeded draw of organ positions. Same seed gives the same workspace."""
    rng = random.Random(20270101 + int(seed))
    out = {}

    def draw(x, y, reach):
        # rejection keeps every reserved organ footprint inside its cradle
        while True:
            dx, dy = rng.uniform(-reach, reach), rng.uniform(-reach, reach)
            if dx * dx + dy * dy <= reach * reach:
                return x + dx, y + dy

    for name in FAILED:
        bx, by = SOCKETS["liver" if name.endswith("liver") else "kidney"]
        x, y = draw(bx, by, 0.0040)
        out[name] = (round(x, 5), round(y, 5), REST[name])
    for name in DONORS:
        bx, by = TRAY[name]
        x, y = draw(bx, by, 0.0110)
        out[name] = (round(x, 5), round(y, 5), REST[name])
    return out


class World:
    def __init__(self, seed=0):
        self.seed = int(seed)
        self.model = mujoco.MjModel.from_xml_path(str(SCENE))
        self.data = mujoco.MjData(self.model)
        # timestep fixed in the XML; put it here too so a solo XML copy behaves the same
        self.model.opt.timestep = DT
        self._ids()
        self.reset(self.seed)

    def _ids(self):
        m = self.model
        obj = lambda kind, name: mujoco.mj_name2id(m, kind, name)
        self.site_pinch = obj(mujoco.mjtObj.mjOBJ_SITE, "pinch")
        self.cam_wrist = obj(mujoco.mjtObj.mjOBJ_CAMERA, "wrist")
        self.bodies = {n: obj(mujoco.mjtObj.mjOBJ_BODY, n) for n in ORGAN_NAMES}
        self.geom_col = {n: obj(mujoco.mjtObj.mjOBJ_GEOM, n + "_col") for n in ORGAN_NAMES}
        self.jnt_free = {n: obj(mujoco.mjtObj.mjOBJ_JOINT, n + "_free") for n in ORGAN_NAMES}
        self.qadr = {n: int(m.jnt_qposadr[self.jnt_free[n]]) for n in ORGAN_NAMES}
        self.dadr = {n: int(m.jnt_dofadr[self.jnt_free[n]]) for n in ORGAN_NAMES}
        self.retractor_jnt = obj(mujoco.mjtObj.mjOBJ_JOINT, "retractor_extension")
        self.retractor_qadr = int(m.jnt_qposadr[self.retractor_jnt])
        self.retractor_body = obj(mujoco.mjtObj.mjOBJ_BODY, "retractor_slide")
        self.retractor_dof = int(m.jnt_dofadr[self.retractor_jnt])
        self.arm_joints = [obj(mujoco.mjtObj.mjOBJ_JOINT, "joint%d" % i) for i in range(1, 8)]
        self.finger_joints = [obj(mujoco.mjtObj.mjOBJ_JOINT, n) for n in ("finger_joint1", "finger_joint2")]
        self.arm_qadr = [int(m.jnt_qposadr[j]) for j in self.arm_joints]
        self.finger_qadr = [int(m.jnt_qposadr[j]) for j in self.finger_joints]
        self.arm_dadr = [int(m.jnt_dofadr[j]) for j in self.arm_joints]
        self.finger_dadr = [int(m.jnt_dofadr[j]) for j in self.finger_joints]
        self.finger_geoms = set()
        for bn in ("hand", "left_finger", "right_finger"):
            b = obj(mujoco.mjtObj.mjOBJ_BODY, bn)
            self.finger_geoms.update(i for i in range(m.ngeom) if m.geom_bodyid[i] == b)

    def reset(self, seed=None):
        self.seed = self.seed if seed is None else int(seed)
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)
        self.layout = layout(self.seed)
        for name in ORGAN_NAMES:
            a = self.qadr[name]
            d.qpos[a:a + 3] = self.layout[name]
            d.qpos[a + 3:a + 7] = (1, 0, 0, 0)
        for a, value in zip(self.arm_qadr, ARM_HOME):
            d.qpos[a] = value
        for a in self.finger_qadr:
            d.qpos[a] = GRIP_OPEN
        d.qpos[self.retractor_qadr] = 0.0
        d.ctrl[:7] = ARM_HOME
        d.ctrl[7] = GRIP_OPEN
        mujoco.mj_forward(m, d)
        # Let the phantom organs settle onto their cradles. The robot remains at home.
        for _ in range(160):
            mujoco.mj_step(m, d)
        # The public start is rounded to 1 mm, as physics repeats only to that precision.
        self.start = {name: [round(float(v), 3) for v in d.qpos[self.qadr[name]:self.qadr[name] + 3]]
                      for name in ORGAN_NAMES}
        self.start["retractor_m"] = round(float(d.qpos[self.retractor_qadr]), 3)
        pass

    def engage_ratchet(self):
        """The rack pawl catches at full extension (mechanical latch, not a force on the tool)."""
        self.model.dof_frictionloss[self.retractor_dof] = 5000.0

    def arm_qpos(self):
        d = self.data
        return [float(d.qpos[a]) for a in self.arm_qadr] + [float(d.qpos[a]) for a in self.finger_qadr]

    def pinch(self):
        return self.data.site_xpos[self.site_pinch].copy()

    def organ_pos(self, name):
        return self.data.xpos[self.bodies[name]].copy()

    def organ_speed(self):
        out = {}
        d = self.data
        for name in ORGAN_NAMES:
            a = self.dadr[name]
            lin = d.qvel[a:a + 3]
            ang = d.qvel[a + 3:a + 6]
            out[name] = (float(math.hypot(*lin)), float(math.hypot(*ang)))
        return out

    def retractor_extension(self):
        return float(self.data.qpos[self.retractor_qadr])

    def robot_contacts(self, name):
        """Geom-contact count between the robot's hand/fingers and this organ."""
        g = self.geom_col[name]
        return sum(1 for c in self.data.contact if (c.geom1 == g and c.geom2 in self.finger_geoms) or (c.geom2 == g and c.geom1 in self.finger_geoms))

    def robot_touches(self, name):
        return self.robot_contacts(name) > 0

    def support_speed(self, name):
        """Magnitude of the contact-relative velocity for this organ (body speed suffices when held)."""
        a = self.dadr[name]
        return float(math.hypot(*self.data.qvel[a:a + 3]))

    def zone(self):
        return {"retractor_m": float(self.data.qpos[self.retractor_qadr]),
                "organs": {n: self.data.xpos[self.bodies[n]].tolist() for n in ORGAN_NAMES}}

    def frame_state(self):
        return {"robot_qpos": self.arm_qpos(), "organs": {n: self.data.qpos[self.qadr[n]:self.qadr[n] + 7].round(6).tolist() for n in ORGAN_NAMES},
                "retractor_m": round(self.retractor_extension(), 5)}
