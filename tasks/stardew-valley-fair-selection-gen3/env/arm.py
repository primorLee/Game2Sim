"""The Kinova Gen3 with the Allegro Hand: load it, find where its hand can go, and move it there.

Both models are those of MuJoCo Menagerie: the Kinova Gen3 with 7 joints (BSD-3-Clause) and the Allegro Hand V3
of Wonik Robotics, right hand (BSD-2-Clause), see ASSETS.md. Our changes, all in `load()`:
  - an adapter plate of 12 mm on the tool flange, on which the back of the palm sits. The palm faces along the
    flange, so the fingers curl down when the arm points the hand down, as the Franka Hand does in the
    first folder. Its size is our own choice
  - a site `tcp` at the point where thumb and fingers pinch, on the axis of the flange
  - the camera `wrist`, fixed to the palm behind the fingers and looking at the point of the pinch. The camera
    of the Gen3's bracelet looks along the flange, into the back of the palm, so it is renamed `bracelet` and
    not used
  - finger tips with stiffer contacts, as the finger pads of the Franka Hand have, see
    references/physics.md of the Skill
  - the controllers carry the weight of arm and hand, as the controller of the Gen3 does

The hand pinches: the thumb on one side, the index and middle fingers on the other, the ring finger curled
away. One number sets the pinch, as one number sets the Franka Hand: the opening between the finger tips.
`Arm.command(q, grip)` takes it as the Franka Hand does, 0 (closed) to 255 (8 cm open), so the plans and the
skills stay those of the Panda with the Franka Hand. A policy of your own may set all 16 joints of the hand.
"""

import functools
import os
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parents[1]
GEN3 = Path(os.environ.get("GEN3_XML") or HERE / "downloads" / "kinova_gen3" / "gen3.xml")
ALLEGRO = Path(os.environ.get("ALLEGRO_XML") or HERE / "downloads" / "wonik_allegro" / "right_hand.xml")
# own choice: the base stands 7 cm further forward than the Panda's. From the same place the Gen3 cannot reach
# 10 cm above the ticket tab of the printer, 70 cm away, with the hand pointing down. At 4 cm further forward it
# misses that point by 7 mm, at 6 and 8 cm it reaches every station, at 10 cm no longer the dial (RULES.md)
BASE = np.array([0.07, 0.0, 0.0])
READY = np.array([-0.104, 0.186, 0.052, 1.351, -0.01, 1.605, -0.053])  # own choice: tcp at (0.46, 0, 0.40), fingers down
OPEN, CLOSED = 255.0, 0.0  # as the Franka Hand: 0 closed, 255 open 8 cm between the finger tips
MAX_OPENING = 0.08
CONTROL_HZ = 50

PINCH = np.array([0.10, 0.02, 0.0])  # own choice: where the tips meet, in the frame of the palm, 10 cm in front of it
TIP_RADIUS = 0.012                   # the round end of each finger tip in the model
TIP_REACH = {"ff": 0.029, "mf": 0.029, "th": 0.043}  # from the tip body to the centre of its round end
ADAPTER = 0.012                      # own choice: the plate between the flange and the back of the palm
PALM_BACK = -0.0297                  # the back of the palm in its own frame, from its collision box
# columns: the palm's x (out of the palm), y, and z (from the wrist to the fingers) in the frame of the flange.
# At READY the hand then pinches along -y, as the Franka Hand closes there, so the yaws of the plans stay the same
MOUNT = np.array([[0.0, -1.0, 0.0], [0.0, 0.0, -1.0], [1.0, 0.0, 0.0]])
# columns: the tcp's x, y (the pinch, from thumb to fingers), and z (out of the palm) in the frame of the palm
TCP_IN_PALM = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
JOINT_NM = 0.7   # source: the largest torque of a joint of the Allegro Hand V4, https://www.knoxlabs.com/products/wonik-robotics-allegro-hand-v4
HAND_KP = 5.0    # own choice: N m per rad. The model has 1, too soft to turn the dial or to hold a pinch
RING_AWAY = [0.0, 1.55, 1.65, 1.55]  # own choice: the ring finger curled into the palm, out of the way
FINGERS = [f"allegro/{f}j{k}" for f in ("ff", "mf", "rf", "th") for k in range(4)]
HAND_BODIES = ("allegro/palm",) + tuple(f"allegro/{f}_{part}" for f in ("ff", "mf", "rf", "th")
                                        for part in ("base", "proximal", "medial", "distal", "tip"))


def quat(rot):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, np.asarray(rot, float).flatten())
    return q


def load():
    """The Gen3 with the hand as a spec. The scene adds itself to this spec."""
    spec = mujoco.MjSpec.from_file(str(GEN3))
    # contacts that hold, see references/physics.md of the Skill: an elliptic cone. Set before the hand is
    # attached, which brings the same values: otherwise MuJoCo warns of a conflict
    spec.option.timestep = 0.002
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.camera("wrist").name = "bracelet"
    spec.body("base_link").pos = BASE.tolist()
    hand = mujoco.MjSpec.from_file(str(ALLEGRO))
    palm = hand.body("palm")
    along = ADAPTER - PALM_BACK + PINCH[0]  # the pinch point is this far along the axis of the flange
    palm.quat = quat(MOUNT).tolist()
    palm.pos = (np.array([0.0, 0.0, along]) - MOUNT @ PINCH).tolist()
    palm.add_site(name="tcp", pos=PINCH.tolist(), quat=quat(TCP_IN_PALM).tolist(), size=[0.004] * 3, rgba=[1, 0, 0, 0.5], group=3)
    palm.add_geom(name="adapter", type=mujoco.mjtGeom.mjGEOM_BOX, size=[ADAPTER / 2, 0.035, 0.035], pos=[PALM_BACK - ADAPTER / 2, 0, -0.035],
                  rgba=[0.25, 0.25, 0.27, 1], contype=0, conaffinity=0, group=2)
    # beside the palm, 8.5 cm off the axis of the flange and 4.5 cm in front of it, looking at the pinch point.
    # Given in the frame of the flange, and turned into the frame of the palm, which carries it
    eye = MOUNT.T @ (np.array([-0.085, 0.0, 0.045]) - np.array(palm.pos))
    forward = (PINCH - eye) / np.linalg.norm(PINCH - eye)
    right = np.cross(forward, MOUNT.T @ np.array([0.0, 1.0, 0.0]))
    right /= np.linalg.norm(right)
    palm.add_camera(name="wrist", pos=eye.tolist(), xyaxes=[*right, *np.cross(right, forward)], fovy=70)
    spec.site("pinch_site").attach_body(palm, "allegro/", "")
    spec.camera("allegro/wrist").name = "wrist"  # the prefix of the hand would rename it
    # the joints of the hand push with at most JOINT_NM, and their servo is stiffer than the one of the model
    for actuator in spec.actuators:
        if actuator.name.startswith("allegro/"):
            actuator.gainprm[0] = HAND_KP
            actuator.biasprm[1] = -HAND_KP
            actuator.forcerange = [-JOINT_NM, JOINT_NM]
            actuator.forcelimited = True
    # the controllers of both compensate the weight of arm and hand, so the joints hold where they are sent
    for body in spec.bodies:
        if body.name and body.name != "world":
            body.gravcomp = 1.0
    # stiffer tip contacts, see references/physics.md of the Skill
    for f in ("ff", "mf", "rf", "th"):
        for part in ("base", "proximal", "medial", "distal"):
            for geom in spec.body(f"allegro/{f}_{part}").geoms:
                geom.contype = 0
                geom.conaffinity = 0
        for geom in spec.body(f"allegro/{f}_tip").geoms:
            if geom.type == mujoco.mjtGeom.mjGEOM_CAPSULE:
                geom.solref = [0.004, 1]
                geom.priority = 1
                geom.condim = 4
    return spec


def down(yaw):
    """Rotation of a hand whose fingers point down. The pinch closes along (sin yaw, -cos yaw, 0)."""
    c, s = np.cos(yaw), np.sin(yaw)
    x, z = np.array([c, s, 0.0]), np.array([0.0, 0.0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


@functools.lru_cache(maxsize=1)
def _pinches():
    """Joint angles of the hand for openings from 0 to 10.4 cm between the centres of the tips, from the hand
    alone: index and middle tips on one side of the pinch point, the thumb tip on the other."""
    spec = mujoco.MjSpec.from_file(str(ALLEGRO))
    spec.body("palm").quat = [1, 0, 0, 0]
    m = spec.compile()
    d = mujoco.MjData(m)

    def solve(finger, goal, q0):
        joints = [m.joint(f"{finger}j{k}").id for k in range(4)]
        adr = [m.jnt_qposadr[j] for j in joints]
        dof = [m.jnt_dofadr[j] for j in joints]
        lo, hi = m.jnt_range[joints].T
        body = m.body(f"{finger}_tip").id
        q = np.array(q0, float)
        jp = np.zeros((3, m.nv))
        for _ in range(300):
            d.qpos[adr] = q
            mujoco.mj_kinematics(m, d)
            mujoco.mj_comPos(m, d)
            p = d.xpos[body] + d.xmat[body].reshape(3, 3) @ [0, 0, TIP_REACH[finger]]
            e = goal - p
            if np.linalg.norm(e) < 1e-5:
                break
            mujoco.mj_jac(m, d, jp, None, p, body)
            j = jp[:, dof]
            q = np.clip(q + j.T @ np.linalg.solve(j @ j.T + 1e-4 * np.eye(3), e), lo, hi)
        return q

    openings = np.round(np.arange(0.0, 0.1041, 0.004), 3)
    rows = []
    for a in openings:
        a = max(a, 0.001)
        index = solve("ff", PINCH + [0.0, 0.015, a / 2], [0, 1.0, 0.6, 0.4])
        middle = solve("mf", PINCH + [0.0, -0.015, a / 2], [0, 1.0, 0.6, 0.4])
        thumb = solve("th", PINCH + [0.0, 0.0, -a / 2], [1.2, 0.6, 0.4, 0.4])
        rows.append(np.concatenate([index, middle, RING_AWAY, thumb]))
    return openings, np.array(rows)


def hand_pose(grip):
    """The 16 joint targets of the hand for a grip command from 0 (closed) to 255 (open 8 cm between the tips).
    Closed asks for tips that meet, so the fingers press on whatever lies between them."""
    openings, rows = _pinches()
    gap = MAX_OPENING * float(np.clip(grip, 0.0, 255.0)) / 255.0
    centres = gap + 2 * TIP_RADIUS if grip > 0 else 0.0
    return np.array([np.interp(centres, openings, rows[:, k]) for k in range(rows.shape[1])])


GRIP_Z = 0.040
GRASP_WIDTH = 0.040
WRIST_BODY = 'allegro/palm'


class Arm:
    GRASP_WIDTH = GRASP_WIDTH

    def __init__(self, model, data):
        self.m, self.d = model, data
        self.joints = [model.joint(f"joint_{i}").id for i in range(1, 8)]
        self.qadr = np.array([model.jnt_qposadr[j] for j in self.joints])
        self.dadr = np.array([model.jnt_dofadr[j] for j in self.joints])
        self.act = [model.actuator(f"joint_{i}").id for i in range(1, 8)]
        self.hand_act = [model.actuator(f"allegro/{f}a{k}").id for f in ("ff", "mf", "rf", "th") for k in range(4)]
        self.hand_qadr = np.array([model.jnt_qposadr[model.joint(n).id] for n in FINGERS])
        self.tcp = model.site("allegro/tcp").id
        self.tips = {f: model.body(f"allegro/{f}_tip").id for f in ("ff", "mf", "th")}
        # joints 1, 3, 5, and 7 of the Gen3 turn without end
        limited = model.jnt_limited[self.joints].astype(bool)
        self.lo = np.where(limited, model.jnt_range[self.joints, 0], -np.inf)
        self.hi = np.where(limited, model.jnt_range[self.joints, 1], np.inf)
        self.scratch = mujoco.MjData(model)
        self.grip = OPEN
        self.requested_opening = MAX_OPENING
        self.target = READY.copy()  # the last joint targets sent, where the next straight move starts

    # where the hand is and where it can go

    def q(self):
        return self.d.qpos[self.qadr].copy()

    def pose(self, q=None):
        d = self.d if q is None else self.scratch
        if q is not None:
            d.qpos[self.qadr] = q
            mujoco.mj_kinematics(self.m, d)
            mujoco.mj_comPos(self.m, d)  # mj_jacSite needs it
        return d.site_xpos[self.tcp].copy(), d.site_xmat[self.tcp].reshape(3, 3).copy()

    def solve(self, pos, rot, q0=None, iters=200, tol=1e-4):
        """Joint angles that put the tcp at pos with rotation rot, by damped least squares from q0.
        Returns (q, error in m, error in rad). The caller decides whether the error is small enough."""
        q = (self.q() if q0 is None else np.array(q0, float)).copy()
        jp, jr = np.zeros((3, self.m.nv)), np.zeros((3, self.m.nv))
        target = np.zeros(4)
        mujoco.mju_mat2Quat(target, rot.flatten())
        for _ in range(iters):
            p, r = self.pose(q)
            ep = pos - p
            now, inv, diff, er = np.zeros(4), np.zeros(4), np.zeros(4), np.zeros(3)
            mujoco.mju_mat2Quat(now, r.flatten())
            mujoco.mju_negQuat(inv, now)
            mujoco.mju_mulQuat(diff, target, inv)
            mujoco.mju_quat2Vel(er, diff, 1.0)
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 10 * tol:
                break
            mujoco.mj_jacSite(self.m, self.scratch, jp, jr, self.tcp)
            j = np.vstack([jp[:, self.dadr], jr[:, self.dadr]])
            e = np.concatenate([ep, er])
            lam = 0.02
            dq = j.T @ np.linalg.solve(j @ j.T + lam**2 * np.eye(6), e)
            # a weak pull toward the ready pose in the null space keeps the elbow up. Not on the last joint:
            # the hand works half turned around for the drawer, and the pull would fight that
            null = np.eye(7) - np.linalg.pinv(j) @ j
            pull = READY - q
            pull[6] = 0.0
            dq += null @ (0.1 * pull)
            step = np.linalg.norm(dq)
            q = np.clip(q + dq * min(1.0, 0.2 / max(step, 1e-9)), self.lo, self.hi)
        p, r = self.pose(q)
        now = np.zeros(4)
        mujoco.mju_mat2Quat(now, r.flatten())
        angle = 2 * np.arccos(min(1.0, abs(float(np.dot(now, target)))))
        return q, float(np.linalg.norm(pos - p)), float(angle)

    # moving

    def line(self, pos, yaw, speed=0.25, q0=None):
        """Joint targets, one per control tick, that move the tcp on a straight line to pos, fingers down.
        Raises ValueError if the hand cannot get there."""
        q0 = self.q() if q0 is None else q0
        start, rot0 = self.pose(q0)
        yaw0 = np.arctan2(rot0[1, 0], rot0[0, 0])
        turn = (yaw - yaw0 + np.pi) % (2 * np.pi) - np.pi
        length = max(np.linalg.norm(np.asarray(pos) - start) / speed, abs(turn) / 1.5, 0.1)
        ticks = max(1, int(np.ceil(length * CONTROL_HZ)))
        out, q = [], q0
        for k in range(1, ticks + 1):
            a = 0.5 - 0.5 * np.cos(np.pi * k / ticks)  # smooth start and stop
            q, ep, er = self.solve(start + a * (np.asarray(pos) - start), down(yaw0 + a * turn), q)
            if ep > 2e-3 or er > 0.02:
                raise ValueError(f"cannot reach {np.round(pos, 3).tolist()} with yaw {yaw:.2f}: off by {ep * 1000:.1f} mm, {np.degrees(er):.1f} deg")
            out.append(q)
        return out

    def command(self, q, grip=None):
        self.d.ctrl[self.act] = q
        if grip is not None:
            self.grip = grip
            self.requested_opening = min(float(grip), MAX_OPENING) if float(grip) <= MAX_OPENING else MAX_OPENING
        # Station skills use metres for aperture, while hand_pose uses 0..255.
        command = self.grip * OPEN / MAX_OPENING if self.grip <= MAX_OPENING else self.grip
        self.d.ctrl[self.hand_act] = hand_pose(command)

    def drive(self, q, width):
        self.command(q, width)

    @property
    def opening(self):
        return self.requested_opening

    def segment(self, dst, width, duration):
        # The published-arm controller returns one joint target per control tick.
        import numpy as _np
        targets = self.line(_np.asarray(dst, float), 0.0, q0=self.target)
        substeps = max(1, round(0.03 / self.m.opt.timestep))
        for q in targets:
            self.command(q, width)
            self.target = q
            for _ in range(substeps):
                yield

    def finger_gap(self):
        """The opening between the thumb tip and the index and middle tips, along the pinch, in m."""
        centre = {}
        for f, body in self.tips.items():
            centre[f] = self.d.xpos[body] + self.d.xmat[body].reshape(3, 3) @ [0, 0, TIP_REACH[f]]
        pinch = self.d.site_xmat[self.tcp].reshape(3, 3)[:, 1]
        apart = float(np.dot((centre["ff"] + centre["mf"]) / 2 - centre["th"], pinch))
        return apart - 2 * TIP_RADIUS
