"""The three robots, and everything that depends on which of them stands at the table.

Nothing else in env/ names a joint, a motor, a link, or a limit of a robot. The skills say where the fingertips should be, how the hand is turned, and how far
the fingers stand apart, in meters. `Drive` turns that into targets for the motors, and never asks for more speed than the maker allows.

    kind = KINDS["ur5e"]
    spec.attach(robot_spec(kind, seen=False), prefix="robot/", frame=world.add_frame())
    drive = Drive(kind, model)            # after compiling
    drive.reset(data, place, turn, half)  # once, at the start
    drive.step(data, place, turn, half)   # once in every control step

The frame of the hand is the same for all three: z points out of the hand, the fingers open along y, and the camera at the wrist sits on the x side.
The place of the fingertips is a point between the pads, TIP above the lower ends of the fingers, for every hand and at every opening.
"""

import math
from dataclasses import dataclass, field
from pathlib import Path

import mujoco
import numpy as np

DOWNLOADS = Path(__file__).resolve().parent.parent / "downloads"
CONTROL_S = 0.02
TIP = 0.0095  # m from the place of the fingertips down to the ends of the fingers. In the model of the Panda, this is the middle of its pads
FINGERS_FAST = 0.05  # m/s, each finger. The data sheet of the Panda allows 50 mm/s. The 2F-85 closes its gap with up to 150 mm/s, so 75 mm/s for each
CLOSED = -0.02  # m. Asks each finger for a place beyond the middle, so the hand presses with the whole force that it is allowed
WHEELED = 0.335  # m, from the floor to the foot of the arm of the TidyBot
BOX, MESH = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_MESH


@dataclass(frozen=True)
class Kind:
    """One robot. The numbers and where they come from are in NOTES.md."""
    name: str
    title: str
    file: str  # the model of the arm, in downloads/
    joints: tuple
    motors: tuple
    ready: tuple  # a bent arm over the table, from which every pose is found, in rad
    fast: tuple  # rad/s, the limits of the joints
    strong: tuple  # Nm, the limits of the joints
    payload: float  # kg, at full reach. The weight of a hand that is not the maker's own has to be taken off
    reach: float  # m
    hand: str  # "panda" or "2f85"
    low: float  # the headings that the last joint reaches, as (direction of the place, seen from the robot) minus (heading of the hand), in rad
    high: float
    pace: float = 1.0  # every time in the skills is multiplied by this. RULES.md names it
    gains: tuple = ()  # (stiffness, damping) of each motor. See NOTES.md for why they differ from the model
    folders: tuple = field(default=())
    wheels: tuple = ()  # the joints of a base that drives: forward, sideways, and turning. Empty for an arm that is bolted down
    wheels_fast: tuple = ()  # m/s, and rad/s
    wheels_strong: tuple = ()  # N, and Nm


PANDA_JOINTS = tuple(f"joint{i}" for i in range(1, 8))
UR_JOINTS = ("shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3")
GEN3_JOINTS = tuple(f"joint_{i}" for i in range(1, 8))
KINDS = {
    "panda": Kind(
        "panda", "Franka Panda with its own hand", "franka_emika_panda/panda.xml", PANDA_JOINTS, tuple(f"actuator{i}" for i in range(1, 8)),
        ready=(0.0, -0.35, 0.0, -2.35, 0.0, 2.0, 0.785), fast=(2.17,) * 4 + (2.61,) * 3, strong=(87.0,) * 4 + (12.0,) * 3, payload=3.0, reach=0.855,
        hand="panda", low=-3.385, high=1.615, gains=((4500, 450),) * 2 + ((3500, 350),) * 2 + ((500, 50),) * 3, folders=("franka_emika_panda",)),
    "ur5e": Kind(
        "ur5e", "Universal Robots UR5e with a Robotiq 2F-85", "universal_robots_ur5e/ur5e.xml", tuple(f"{n}_joint" for n in UR_JOINTS), UR_JOINTS,
        ready=(2.839, -1.671, 1.992, -1.892, -1.571, -0.302), fast=(3.14,) * 6, strong=(150.0,) * 3 + (28.0,) * 3, payload=5.0, reach=0.850,
        hand="2f85", low=-5.5, high=5.5, gains=((2000, 200),) * 3 + ((500, 50),) * 3, folders=("universal_robots_ur5e", "robotiq_2f85")),
    "gen3": Kind(
        "gen3", "Kinova Gen3 with a Robotiq 2F-85", "kinova_gen3/gen3.xml", GEN3_JOINTS, GEN3_JOINTS,
        ready=(0.0, 0.424, 3.1416, -1.643, 0.0, -1.076, 1.5708), fast=(1.39,) * 4 + (1.22,) * 3, strong=(39.0,) * 4 + (9.0,) * 3, payload=2.0, reach=0.902,
        hand="2f85", low=-6.0, high=6.0, pace=1.3, gains=((2000, 200),) * 4 + ((250, 25),) * 3, folders=("kinova_gen3", "robotiq_2f85")),
    "tidybot": Kind(
        "tidybot", "Stanford TidyBot: a base on wheels with a Kinova Gen3 and a Robotiq 2F-85", "stanford_tidybot/tidybot.xml", GEN3_JOINTS, GEN3_JOINTS,
        ready=(0.0, 0.424, 3.1416, -1.643, 0.0, -1.076, 1.5708), fast=(1.39,) * 4 + (1.22,) * 3, strong=(39.0,) * 4 + (9.0,) * 3, payload=2.0, reach=0.902,
        hand="2f85", low=-6.0, high=6.0, pace=1.3, gains=((2000, 200),) * 4 + ((250, 25),) * 3, folders=("stanford_tidybot",),
        wheels=("joint_x", "joint_y", "joint_th"), wheels_fast=(0.5, 1.0), wheels_strong=(400.0, 150.0)),
}

# The fingers of the 2F-85 swing on a linkage, so their ends move away from the hand while they close. Measured in the model with the hand in the air:
# the angle of the driver joints in rad, how far each pad is from the middle, and how far the ends of the fingers are from the body "base", both in mm.
LINKAGE = np.array([
    (0.0000, 42.70, 149.42), (0.0641, 39.72, 151.69), (0.1256, 36.74, 153.68), (0.1870, 33.63, 155.49), (0.2485, 30.42, 157.12), (0.3100, 27.12, 158.55), (0.3715, 23.73, 159.78),
    (0.4330, 20.26, 160.81), (0.4944, 16.74, 161.63), (0.5559, 13.17, 162.23), (0.6174, 9.56, 162.62), (0.6789, 5.93, 162.79), (0.7404, 2.29, 162.74), (0.7790, 0.00, 162.60)])
DRIVER, HALF, ENDS = LINKAGE[:, 0], LINKAGE[:, 1] / 1000, LINKAGE[:, 2] / 1000
LINKS = {"driver": 1.0, "coupler": 0.0, "spring_link": 1.0, "follower": -0.96}  # the other joints of the linkage, as shares of the angle of the driver
PRESS = 1.0  # rad, the angle that CLOSED asks for. The pads meet at 0.78, so the motor pushes with all that it is allowed
STIFF_85, DAMP_85 = 100.0, 10.0  # Nm/rad and Nm s/rad, as in the model
ARM_85 = 0.056  # Nm of the motor for each N of both fingers together. Measured on blocks 4 to 40 mm wide, where it is right within 4%. At 76 mm the fingers press 20% harder
DAMPING = 1e-5  # for the solver, near poses in which two joints turn about one line
EDGE, STIFFER = 0.03, 0.05  # where the smallest singular value is below EDGE, as with a straight elbow, the solver gets up to STIFFER more damping. The hand then comes late, and the joints do not race
CLOSE = 2e-4  # m and rad together. So near to its goal, the solver takes every step
CALM = 0.003  # the share of the way back to its bent pose that an arm with seven joints goes in each round of the solver, where the hand does not notice it
SMOOTH = 0.03  # s. Between two control steps, a target does not jump but runs to its new value, as in the controller of a real arm. With jumps, a light arm shakes things loose
LAG = 0.1 + SMOOTH  # s. All motors of the arms here follow a moving target this much later. The first part is damping over stiffness


class Hand:
    """What the skills need to know about a hand: its widest opening, its command, its ends, and how to read its opening."""

    def __init__(self, kind):
        self.own, grip = kind.hand == "panda", "" if kind.wheels else "grip/"  # the model of the TidyBot comes with its hand
        self.prefix = grip
        self.widest = 0.04 if self.own else 0.0425  # m, each finger from the middle
        self.body = "hand" if self.own else grip + "base"
        self.motor = "actuator8" if self.own else grip + "fingers_actuator"
        self.joints = ("finger_joint1", "finger_joint2") if self.own else (grip + "right_driver_joint", grip + "left_driver_joint")
        self.fingers = ("left_finger", "right_finger") if self.own else tuple(f"{grip}{side}_{part}" for side in ("left", "right") for part in ("follower", "pad", "silicone_pad"))

    def command(self, half):
        """The value for the motor that puts each finger `half` meters from the middle."""
        half = min(half, self.widest)
        if self.own:
            return max(0.0, 255.0 * half / 0.04)
        angle = float(np.interp(half, HALF[::-1], DRIVER[::-1])) if half > 0 else DRIVER[-1] + (PRESS - DRIVER[-1]) * min(1.0, half / CLOSED)
        return 255.0 * angle / 0.8

    def half(self, angles):
        """How far each finger is from the middle, from the two joints of the hand. Both real hands tell this too."""
        middle = float(np.mean(angles))
        return middle if self.own else float(np.interp(middle, DRIVER, HALF))

    def long(self, half):
        """From the origin of the hand to the place of the fingertips, in m."""
        return 0.1034 if self.own else float(np.interp(half, HALF[::-1], ENDS[::-1])) - TIP


def _clean(spec, seen):
    for geom in list(spec.geoms):
        if not seen and geom.classname.name.endswith("visual") and geom.meshname != "body":  # the cover of the base on wheels holds its 60 kg
            spec.delete(geom)
    if not seen:
        used = {geom.meshname for geom in spec.geoms if geom.meshname}
        for mesh in list(spec.meshes):
            if mesh.name not in used:
                spec.delete(mesh)
    for thing in [*spec.lights, *spec.keys, *spec.cameras]:
        spec.delete(thing)


def _press_85(motor, grip):
    motor.ctrlrange = [0, 255.0 * PRESS / 0.8]
    motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = STIFF_85 * 0.8 / 255, -STIFF_85, -DAMP_85
    motor.forcerange = [-grip * ARM_85, grip * ARM_85]


def _smooth(motor):
    motor.dyntype, motor.dynprm[0] = mujoco.mjtDyn.mjDYN_FILTEREXACT, SMOOTH


def robot_spec(kind, seen=False, grip=40.0, contact=(1, 1), camera=None, stand=(0.0, 0.0, 0.0), floor=0.0, downloads=DOWNLOADS):
    """The arm with its hand, without a prefix, standing at the origin and looking along x.

    `seen` keeps the meshes that are only looked at. `grip` is the force of both fingers together in N, so each pad presses with half of it.
    `contact` is (contype, conaffinity) of every shape that can touch. `camera` holds other settings for the camera at the wrist, such as pos and xyaxes,
    with pos measured from the place of the fingertips of closed fingers. `stand` is where the foot of the arm is, and a pillar of steel reaches from `floor` up to it. For a robot on wheels, it is where the robot parks, and only x and y count:
    its wheels are on `floor`, and the foot of its arm is WHEELED above that.
    """
    hand = Hand(kind)
    robot = mujoco.MjSpec.from_file(str(downloads / kind.file))
    _clean(robot, seen)
    if kind.wheels:  # only the TidyBot: its model leaves out the turning mass of the motors. 0.1 kg m2 is what MuJoCo Menagerie gives the Panda and the UR5e. NOTES.md says what goes wrong without it
        for name in kind.joints:
            robot.joint(name).armature = 0.1
    for i, name in enumerate(kind.motors):
        motor = robot.actuator(name)
        motor.forcerange = [-kind.strong[i], kind.strong[i]]
        _smooth(motor)
        if kind.gains:
            stiff, damp = kind.gains[i]
            motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = stiff, -stiff, -damp
    if hand.own:
        motor = robot.actuator(hand.motor)  # the model closes the hand with about 1 N on a thin thing
        motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = 6000.0 * 0.04 / 255, -6000.0, -60.0
        motor.forcerange = [-grip, grip]
    elif kind.wheels:
        _press_85(robot.actuator(hand.motor), grip)
        robot.add_exclude(bodyname1="gen3/base_link", bodyname2="shoulder_link")  # their shapes overlap in the model
        for k, (name, stiff, damp) in enumerate(zip(kind.wheels, (1e5, 1e5, 2e4), (1e4, 1e4, 2e3))):  # the model lets the base push without a limit
            motor, most = robot.actuator(name), kind.wheels_strong[k // 2]
            motor.gainprm[0], motor.biasprm[1], motor.biasprm[2] = stiff, -stiff, -damp
            motor.forcelimited, motor.forcerange = True, [-most, most]
            _smooth(motor)
    else:
        other = mujoco.MjSpec.from_file(str(downloads / "robotiq_2f85" / "2f85.xml"))
        other.option.cone, other.option.impratio = robot.option.cone, robot.option.impratio  # the scene sets these
        _clean(other, seen)
        mount = other.body("base_mount")
        _press_85(other.actuator("fingers_actuator"), grip)
        if kind.name == "ur5e":
            for geom in mount.geoms:
                geom.mass = 0.0225 if geom.classname.name != "visual" else 0.0  # the manual gives 925 g for the whole hand
            robot.attach(other, prefix="grip/", site=robot.site("attachment_site"))
        else:  # the readme of the arm says to leave out the mount, and where the body "base" goes
            for geom in list(mount.geoms):
                other.delete(geom)
            mount.pos, mount.quat = [0, 0, 0], [1, 0, 0, 0]
            base = other.body("base")
            base.pos, base.quat = [0, 0, 0], [1, 0, 0, 0]
            robot.add_exclude(bodyname1="base_link", bodyname2="shoulder_link")  # their shapes overlap in the model
            robot.attach(other, prefix="grip/", frame=robot.body("bracelet_link").add_frame(pos=[0, 0, -0.06149039], quat=[0, -1, 1, 0]))
    for geom in robot.geoms:
        if geom.classname.name.endswith("visual"):
            continue
        geom.contype, geom.conaffinity = contact
        if hand.own and geom.type == BOX:  # the pads of the fingers
            geom.friction, geom.solref, geom.priority = [1.2, 0.01, 0.0005], [0.004, 1], 1
    for body in robot.bodies:  # the controller of a real arm holds up its weight too
        if body.name != "world" and not (kind.wheels and body.name == "base_link"):
            body.gravcomp = 1.0
    first = robot.worldbody.first_body()
    first.pos = np.add(first.pos, (0.0, 0.0, floor) if kind.wheels else stand)  # the joints of the wheels hold x and y
    if stand[2] > floor and not kind.wheels:
        half = (stand[2] - floor) / 2
        robot.worldbody.add_geom(name="stand", type=BOX, pos=[stand[0], stand[1], floor + half], size=[0.10, 0.10, half], rgba=[0.45, 0.46, 0.48, 1], contype=contact[0], conaffinity=contact[1])
    place = hand.long(0.0)
    look = {"pos": [0.058, 0, -0.0594], "xyaxes": [0, -1, 0, -1, 0, 0], "fovy": 58, **(camera or {})}
    x, y, z = look.pop("pos")
    wrist = robot.body(hand.body)
    wrist.add_geom(name="wrist camera", type=BOX, pos=[0.058, 0, place - 0.0734], size=[0.012, 0.045, 0.012], mass=0.07, rgba=[0.2, 0.2, 0.22, 1], contype=contact[0], conaffinity=contact[1])
    wrist.add_camera(name="wrist", pos=[x, y, place + z], **look)
    return robot


class Drive:
    """Moves one robot in a compiled scene. All of it sits behind the same five calls, whichever robot it is."""

    def __init__(self, kind, model, prefix="robot/", stand=(0.0, 0.0, 0.0), floor=0.0, downloads=DOWNLOADS, ready=None):
        self.kind, self.hand, self.model, n = kind, Hand(kind), model, len(kind.joints)
        joint = lambda name: model.joint(prefix + name)
        self.q = [int(joint(name).qposadr[0]) for name in kind.joints]
        self.v = [int(joint(name).dofadr[0]) for name in kind.joints]
        self.motors = [model.actuator(prefix + name).id for name in kind.motors]
        self.hand_motor = model.actuator(prefix + self.hand.motor).id
        self.hand_q = [int(joint(name).qposadr[0]) for name in self.hand.joints]
        self.hand_v = [int(joint(name).dofadr[0]) for name in self.hand.joints]
        self.links = {int(joint(f"{self.hand.prefix}{side}_{part}_joint").qposadr[0]): share for side in ("left", "right") for part, share in LINKS.items()} if not self.hand.own else {}
        self.wrist = model.body(prefix + self.hand.body).id
        self.bodies = [b for b in range(model.nbody) if model.body(b).name.startswith(prefix)]
        self.fingers = {model.body(prefix + name).id for name in self.hand.fingers}
        # a second copy of the robot alone, for the solver
        self.alone = robot_spec(kind, stand=stand, floor=floor, downloads=downloads).compile()
        self.stand = stand
        self.wheel_q = [int(joint(name).qposadr[0]) for name in kind.wheels]
        self.wheel_motors = [model.actuator(prefix + name).id for name in kind.wheels]
        self.own_wheels = [int(self.alone.joint(name).qposadr[0]) for name in kind.wheels]
        self.base = np.array([stand[0], stand[1], 0.0])  # where a base on wheels should be: x, y, and its heading
        self.pushed = np.zeros(3)  # the largest force of the wheels so far, as a share of their limits
        self.pose = mujoco.MjData(self.alone)
        self.own_q = [int(self.alone.joint(name).qposadr[0]) for name in kind.joints]
        self.own_v = [int(self.alone.joint(name).dofadr[0]) for name in kind.joints]
        self.own_hand = self.alone.body(self.hand.body).id
        ranges = [self.alone.joint(name) for name in kind.joints]
        free = [not self.alone.jnt_limited[j.id] for j in ranges]
        self.low = np.array([-np.inf if f else j.range[0] for f, j in zip(free, ranges)])
        self.high = np.array([np.inf if f else j.range[1] for f, j in zip(free, ranges)])
        self.ready = np.array(ready if ready is not None else kind.ready, float)
        self.most = np.array(kind.fast) * CONTROL_S
        self.jac, self.eye = np.zeros((6, self.alone.nv)), np.eye(n)
        self.joints, self.half = self.ready.copy(), self.hand.widest
        self.missed = 0.0  # the largest error of the solver, in m and rad together
        self.hurried = 0  # control steps in which a joint was asked for more than its limit, and so came late
        self.ahead = None, None, None  # what `needs` has found out last
        self.fastest = np.zeros(n)  # the largest share of its speed limit that each joint was asked for
        self.hardest = np.zeros(n)  # the largest share of its torque limit that each joint needed, with the weight of the arm

    def reachable(self, x, y, turn):
        """Whether the last joint can hold this heading there. The first joint turns the whole arm toward the place."""
        return self.kind.low < math.atan2(y - self.stand[1], x - self.stand[0]) - turn < self.kind.high

    def solve(self, q, place, turn, half, rounds=5, calm=0.05, still_last=True, data=None):
        """The angles of the joints that bring the fingertips to `place` with the hand pointing down. `turn` is the heading of the side with the camera, or the three axes of the hand.

        `data` tells where a base on wheels really is, as its odometry does. Without it, the base is where it should be.

        Where the arm is nearly straight, a whole step can land on the other side of the goal, and the next one goes back, for ever. So a step that leads farther away is halved,
        and the angles that come back are the last ones that were no worse than those before. The second result is how far the hand is off with them."""
        if np.ndim(turn) == 2:
            goal = np.asarray(turn, float)
        else:
            c, s = math.cos(turn), math.sin(turn)
            goal = np.array([[c, s, 0.0], [s, -c, 0.0], [0.0, 0.0, -1.0]])  # columns: the axes of the hand
        q, long, best, least = np.array(q, float), self.hand.long(half), None, np.inf
        if self.wheel_q:
            self.pose.qpos[self.own_wheels] = self.base if data is None else data.qpos[self.wheel_q]
        for _ in range(rounds):
            self.pose.qpos[self.own_q] = q
            mujoco.mj_kinematics(self.alone, self.pose)
            mujoco.mj_comPos(self.alone, self.pose)
            turned = self.pose.xmat[self.own_hand].reshape(3, 3)
            at = self.pose.xpos[self.own_hand] + long * turned[:, 2]
            twist = 0.5 * sum(np.cross(turned[:, i], goal[:, i]) for i in range(3))
            off = np.concatenate([np.subtract(place, at), twist])
            far = float(np.linalg.norm(off))
            if far > max(least, CLOSE):
                q = (q + best) / 2
                continue
            best, least = q, far
            mujoco.mj_jac(self.alone, self.pose, self.jac[:3], self.jac[3:], at, self.own_hand)
            j = self.jac[:, self.own_v]
            square = j @ j.T
            weak = math.sqrt(max(0.0, np.linalg.eigvalsh(square)[0]))  # the smallest singular value. It is 0 where the hand cannot move in some direction
            inverse = j.T @ np.linalg.inv(square + (DAMPING + STIFFER**2 * max(0.0, 1 - (weak / EDGE) ** 2)) * np.eye(6))
            back = calm * (self.ready - q)
            if still_last:
                back[-1] = 0.0
            q = np.clip(q + inverse @ off + (self.eye - inverse @ j) @ back, self.low, self.high)
        return best, least

    def reset(self, data, place, turn, half):
        """Puts the robot into its first pose at once, with the fingers `half` meters from the middle."""
        self.half = half = min(half, self.hand.widest)
        self.joints, off = self.solve(self.ready, place, turn, max(half, 0.0), rounds=80)
        data.qpos[self.q] = self.joints
        if self.hand.own:
            data.qpos[self.hand_q] = max(half, 0.0)
        else:
            angle = float(np.interp(half, HALF[::-1], DRIVER[::-1]))
            for at, share in self.links.items():
                data.qpos[at] = share * angle
        if self.wheel_q:
            data.qpos[self.wheel_q] = self.base
        self._send(data, True)
        return off

    def step(self, data, place, turn, half):
        """One control step: the targets for the motors. The ends of the fingers stay at their height while the hand opens and closes, because the arm gives way by what the linkage takes."""
        key = self._key(data, place, turn)
        wanted, off = self.ahead[1:] if self.ahead[0] == key else self.solve(self.joints, place, turn, self.soon(data), calm=CALM, data=data)
        self.missed = max(self.missed, off)
        ask = np.abs(wanted - self.joints) / self.most
        self.fastest = np.maximum(self.fastest, ask)
        self.hurried += bool(ask.max() > 1.0)
        self.joints = self.joints + np.clip(wanted - self.joints, -self.most, self.most)
        most = FINGERS_FAST * CONTROL_S
        if half > self.half:  # a hand that presses on something lets go at once
            self.half = max(self.half, min(half, self.opening(data)))
        self.half += max(-most, min(most, max(half, CLOSED) - self.half))
        self._send(data)
        weight, most = data.qfrc_gravcomp[self.v], np.array(self.kind.strong)
        self.model.actuator_forcerange[self.motors] = np.stack([-most - weight, most - weight], 1)  # the model holds up the arm for nothing, so the motors get only what that leaves of their limits
        self.hardest = np.maximum(self.hardest, self.load(data))

    def _key(self, data, place, turn):
        return data.time, np.asarray(place).tobytes(), np.asarray(turn).tobytes(), self.joints.tobytes()

    def needs(self, data, place, turn):
        """The largest share of its speed limit that a joint would need to get there in one control step. A skill asks this before it goes on, and takes a smaller step if it is above 1."""
        wanted, off = self.solve(self.joints, place, turn, self.soon(data), calm=CALM, data=data)
        self.ahead = self._key(data, place, turn), wanted, off  # so that `step` need not solve the same again
        return float((np.abs(wanted - self.joints) / self.most).max())

    def ease(self, need):
        """After `needs`: the joints go only so far toward what was found that none of them turns too fast. For a hand that stands still and waits for its arm."""
        key, wanted, off = self.ahead
        self.ahead = key, self.joints + (wanted - self.joints) * min(1.0, 0.95 / max(need, 1e-9)), off

    def _send(self, data, at_once=False):
        data.ctrl[self.motors] = self.joints
        data.ctrl[self.hand_motor] = self.hand.command(self.half)
        if at_once:
            data.act[self.model.actuator_actadr[self.motors]] = self.joints
        if self.wheel_q:
            data.ctrl[self.wheel_motors] = self.base
            if at_once:
                data.act[self.model.actuator_actadr[self.wheel_motors]] = self.base
            self.pushed = np.maximum(self.pushed, np.abs(data.actuator_force[self.wheel_motors]) / np.array(self.kind.wheels_strong)[[0, 0, 1]])

    def set_base(self, data, x, y, heading):
        """Puts a base on wheels somewhere at once. Only for the start of a level, after `reset`."""
        self.base = np.array([x, y, heading], float)
        data.qpos[self.wheel_q] = self.base
        self._send(data, True)

    def drive(self, data, x, y, heading):
        """One control step of driving: the target of the base moves toward this pose, and no faster than it may. The arm keeps its joints, and so rides along."""
        off = np.array([x, y, heading]) - self.base
        far, most = math.hypot(*off[:2]), self.kind.wheels_fast[0] * CONTROL_S
        self.base[:2] += off[:2] * min(1.0, most / max(far, 1e-9))
        self.base[2] += max(-self.kind.wheels_fast[1] * CONTROL_S, min(self.kind.wheels_fast[1] * CONTROL_S, off[2]))
        self._send(data)

    def strays(self, data):
        """How far a base on wheels is from where it should be, in m and rad."""
        off = data.qpos[self.wheel_q] - self.base
        return math.hypot(*off[:2]), abs(float(off[2]))

    def opening(self, data):
        """How far each finger really is from the middle, in m. Held things keep the fingers apart."""
        return self.hand.half(data.qpos[self.hand_q])

    def soon(self, data):
        """The opening as it will be when the arm has followed its next target."""
        if self.hand.own:
            return 0.0  # the length of this hand does not change
        angles = data.qpos[self.hand_q] + LAG * data.qvel[self.hand_v]
        return self.hand.half(np.clip(angles, 0.0, DRIVER[-1]))

    def load(self, data):
        """The torque of each joint as a share of its limit. The model holds up the weight of the arm for nothing, so that is added here."""
        return np.abs(data.actuator_force[self.motors] + data.qfrc_gravcomp[self.v]) / np.array(self.kind.strong)

    def fingertips(self, data):
        """The place of the fingertips as it is now."""
        return data.xpos[self.wrist] + self.hand.long(self.opening(data)) * data.xmat[self.wrist].reshape(3, 3)[:, 2]


def this_robot():
    """The robot of this folder."""
    return KINDS[(Path(__file__).resolve().parent / "which_robot.txt").read_text(encoding="utf-8").strip()]


def downloaded(kind):
    """Whether the files of a robot are here."""
    return all((DOWNLOADS / folder / "LICENSE").is_file() for folder in kind.folders)
