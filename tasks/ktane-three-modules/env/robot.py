"""The skills that every plan shares: look, turn the bomb, take the cutters, cut a wire, put the cutters back, push or hold the button, and press a key.

A skill is a generator. It yields once per control step, 50 times a second. The robot says where its fingertips should be, how the hand is turned, and
how far the fingers stand apart. env/arms.py turns this into targets for the motors, so no skill knows which robot it moves.
"""

import math

import mujoco
import numpy as np

from env import arms
from env import layout as lay
from env import scene
from env.arms import CONTROL_S, TIP

FAST, SLOW, SWIFT, TURN = 0.50, 0.12, 2.2, 1.6  # m/s, m/s, m/s2, and rad/s of the hand
STRAIGHT = 0.08  # m. So far from what it presses, cuts, or takes, the hand changes from a way led by the joints to a straight line, and back. The same for every robot and every thing
SHARE, SWING = 0.90, 4.0  # of its speed limit, and rad/s2: the most that a way led by the joints asks of any of them
ROOM, FREE = 0.12, 0.05  # rad, and the smallest singular value: a pose in which a joint is nearer to one of its ends, or in which the hand can hardly move in some direction, is taken only if there is no better one
ELBOW = 4.0  # rad, all joints together: so far the search for a pose swings the elbow to each side
DRIVE, SPIN = 0.45, 0.8  # m/s and rad/s, the most that the skills ask of a base on wheels
CLOSED, OPEN = arms.CLOSED, 0.040
HOLD = 0.0315  # m from the middle for each finger: the handles stand at 33.6 mm, so the spring of the cutters presses them against the fingers
REACH = scene.CUTTERS["grip at"] + scene.CUTTERS["tips at"]  # from the fingertips to the tips of the blades
NEAREST, FARTHEST = 0.10, 0.62 * math.pi  # rad around the turntable: a push begins at a post that stands at least this far to the right of its near end, and ends at the latest at this place on the left
AROUND = 0.025  # m, how far outside the posts the hand goes down and up again beside the bomb, and back around it. With more, the elbows of the Panda and the TidyBot bend almost as far as they go when the hand passes in front of them
FINGER = 0.011  # m, half the width of the closed fingers, sideways
THERE = 1e-3  # m and rad together: so near to the end of a way the angles of the joints have to bring the hand
SLOWEST = 0.01  # of the usual pace. Below this, the hand stands still and waits for the arm
LETS_GO_S = {"panda": 0.18, "ur5e": 0.18, "gen3": 0.22, "tidybot": 0.22}  # s, measured: so long after the decision to let go the button is up. Each number is the first control step after the longest time of 11 or 12 bombs with the button in all four cells: 0.16 s, 0.17 s, and 0.21 s. The hand has to gather speed first
LATE, LATE_S = 4, 5.0  # a movement may take so many times as long as it should, and so many seconds more


class RobotFailed(RuntimeError):
    """The robot could not finish a movement. Such a trial ends with the event "robot_failed". It is not won, and it is counted apart from the rounds that were lost by the rules."""


def turn_of(x, y, z):
    return np.stack([x, y, z], axis=1).astype(float)


DOWN = turn_of((0, 1, 0), (1, 0, 0), (0, 0, -1))  # the hand points down, its camera is on the left, and the fingers open toward and away from the robot


def about(axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    return np.array({"y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def blend(first, last, k):
    """The turn that is the share k of the way from one to the other, and the whole angle between them."""
    q, v, out = np.zeros(4), np.zeros(3), np.zeros(9)
    mujoco.mju_mat2Quat(q, (last @ first.T).ravel())
    mujoco.mju_quat2Vel(v, q, 1.0)
    angle = float(np.linalg.norm(v))
    if angle < 1e-7:
        return first, 0.0
    mujoco.mju_axisAngle2Quat(q, v / angle, k * angle)
    mujoco.mju_quat2Mat(out, q)
    return out.reshape(3, 3) @ first, angle


def ease(k):
    return k**3 * (10 - 15 * k + 6 * k * k)


class Robot:
    def __init__(self, world):
        self.world, self.plan, self.drive = world, world.plan, world.drive
        self.pace, self.lets_go_s = self.drive.kind.pace, LETS_GO_S[self.drive.kind.name] + 2 * CONTROL_S  # with two control steps to spare
        self.looking = about("y", -lay.LOOK_AHEAD) @ DOWN
        self.place, self.turn, self.fingers = np.array(lay.LOOK), self.looking, CLOSED
        self.doing = "waiting"
        self.away, self.goal = bool(self.drive.kind.wheels), lay.AWAY  # a robot on wheels starts at some distance from the table. The goal is where its base should be
        self.off = self.drive.reset(world.data, self.place, self.turn, 0.0)
        self.home, self.known = self.drive.joints.copy(), {}  # the pose at the first lookout, and the end poses that were already looked for
        self.bent = self.drive.ready  # the pose to which an arm with seven joints slowly returns where the hand does not notice it

    def advance(self):
        """One control step."""
        if self.away:
            self.drive.drive(self.world.data, *self.goal)
        else:
            self.drive.step(self.world.data, self.place, self.turn, self.fingers)

    # moving

    def wait(self, seconds):
        for _ in range(round(seconds * self.pace / CONTROL_S)):
            yield

    def until(self, true, most_s):
        for _ in range(round(most_s / CONTROL_S)):
            if true():
                return True
            yield
        return bool(true())

    def arrive(self):
        """Drives a robot on wheels to the table, and parks it with its front below the top. The arm rides along. Every other robot stands there already."""
        if not self.away:
            return
        self.doing, data, (x, y) = "driving", self.world.data, lay.PARKED
        for goal, near in (((x - 0.45, y, 0.0), 0.02), ((x, y, 0.0), 0.0005)):  # first in front of its place and straight, and then ahead
            begin = np.array(self.goal)
            steps = math.ceil(1.875 * max(math.dist(begin[:2], goal[:2]) / DRIVE, abs(begin[2] - goal[2]) / SPIN) / CONTROL_S)
            for i in range(1, steps + 1):
                self.goal = tuple(begin + ease(i / steps) * (np.array(goal) - begin))
                yield
            yield from self.until(lambda: self.drive.strays(data)[0] < near, 3.0)
        self.away = False
        yield from self.wait(0.2)

    def follow(self, path, seconds, done=lambda: False):
        """Leads the hand along a path, which is a function from 0 to 1 to a place and a turn, and starts and stops gently.

        Where a joint would have to turn too fast, the hand goes slower. If even a very small step asks too much, the hand stands still until the arm has caught up, and then
        tries again. At the end it waits until the angles of the joints really bring it there. A movement that takes far longer than it should is a failure of the robot, and
        ends the trial."""
        steps, i, rate, gone, off = max(1, math.ceil(seconds * self.pace / CONTROL_S)), 0.0, 1.0, 0, np.inf
        drive, data = self.drive, self.world.data
        while i < steps or off > THERE:
            gone += 1
            if gone > LATE * steps + LATE_S * self.pace / CONTROL_S:
                raise RobotFailed(f"while {self.doing}, after {100 * i / steps:.0f}% of a way, the hand should be at {np.round(self.place, 3).tolist()} and is {1000 * off:.0f} mm off")
            while True:
                place, turn = path(ease(min(steps, i + rate) / steps))
                need = drive.needs(data, place, turn)
                if need <= 0.95:
                    break
                rate *= min(0.8, 0.9 / need)
                if rate < SLOWEST:
                    rate, place, turn = 0.0, self.place, self.turn
                    drive.ease(drive.needs(data, place, turn))
                    break
            i = min(steps, i + rate)
            self.place, self.turn, off = place, turn, drive.ahead[2]
            yield
            if done():
                return
            rate = min(1.0, 0.9 * rate / max(need, 1e-6)) if rate else 5 * SLOWEST

    def glide(self, goal, turn=None, fast=FAST):
        """Moves the fingertips in a straight line."""
        begin, goal, first = self.place.copy(), np.array(goal, float), self.turn
        last = first if turn is None else turn
        far, angle = float(np.linalg.norm(goal - begin)), blend(first, last, 1.0)[1]
        yield from self.follow(lambda k: (begin + k * (goal - begin), blend(first, last, k)[0]), max(1.875 * far / fast, math.sqrt(5.78 * far / SWIFT), 1.875 * angle / TURN))

    def pose_for(self, place, turn, end=None):
        """The angles of the joints for a place over the table. An arm with seven joints can swing its elbow around while its hand stands still, and so has many poses for one place. The search begins
        with two poses, one with the upper arm as at the lookout and one with it farther ahead, and swings the elbow to either side in small steps. From each pose it goes along the straight way to
        `end` that the hand will take next, until no joint comes near one of its ends there, and no two joints nearly turn about one line. Of these it takes the one nearest to the pose at the
        lookout. It does not ask where the arm is now. So the same place always gets the same pose, whatever was done before."""
        drive, place = self.drive, np.asarray(place, float)
        half, end = min(max(self.fingers, 0.0), drive.hand.widest), place if end is None else np.asarray(end, float)
        key = tuple(np.round((*place, *end, *np.ravel(turn), half), 6).tolist())
        if key not in self.known:
            line = [*np.linspace(place, end, 1 + math.ceil(math.dist(place, end) / 0.01)), end, end, end]  # the hand stays at the end for a while
            ahead, found = math.atan2(place[1] - drive.stand[1], place[0] - drive.stand[0]), []
            for lean in (0.0, 0.9) if len(self.home) == 7 else (0.0,):
                q = self.home.copy()
                q[0] += ahead
                if lean:  # the upper arm farther ahead, and the elbow open
                    q[[1, 3]] += lean, math.copysign(0.5, -q[3])
                drive.ready = self.bent
                q, off = drive.solve(q, place, turn, half, rounds=100, calm=arms.CALM)
                if off > THERE / 2:
                    continue
                for side in (0, 1, -1) if len(q) == 7 else (0,):
                    for pose in self.elbows(q, side, place, turn, half):
                        lack = self.lacks(pose, line, turn, half)
                        found.append((lack, float(np.abs(pose - self.home).max()), pose.tolist()))
                        if lack == 0.0:
                            break
                    if side == 0 and lack == 0.0:
                        break
            drive.ready = self.bent
            if not found or min(found)[0] == np.inf:
                raise RobotFailed(f"while {self.doing}, no pose was found for the hand at {np.round(place, 3).tolist()}")
            self.known[key] = min(found)[2]
        return np.array(self.known[key])

    def elbows(self, pose, side, place, turn, half):
        """The poses that the arm can take on while its hand stands still, with the elbow farther and farther to one side. Side 0 is only the pose itself."""
        drive, along = self.drive, None
        if not side:
            yield pose
            return
        for step in range(1, 1 + round(ELBOW / 0.08)):
            drive.solve(pose, place, turn, half, rounds=1)
            free = np.linalg.svd(drive.jac[:, drive.own_v])[2][-1]  # the only way in which the joints can turn without moving the hand
            along = free * (np.sign(free @ along) if along is not None else side * math.copysign(1.0, free[2]))
            pose, off = drive.solve(pose + 0.08 * along, place, turn, half, rounds=8, calm=0.0)
            if off > THERE / 2 or np.minimum(pose - drive.low, drive.high - pose).min() < 0.02:
                return
            if step % 2 == 0:
                yield pose

    def lacks(self, pose, line, turn, half):
        """What is missing on a straight way from this pose, to ROOM before the ends of the joints and to FREE: 0 if nothing is, and without an end if the hand does not stay on the line."""
        drive, q, room, free = self.drive, pose, np.inf, np.inf
        drive.ready = pose  # as in over()
        for at in line:
            q, off = drive.solve(q, at, turn, half, rounds=5, calm=arms.CALM)
            if off > THERE / 2:
                return np.inf
            room = min(room, float(np.minimum(q - drive.low, drive.high - q).min()))
            free = min(free, float(np.linalg.svd(drive.jac[:, drive.own_v], compute_uv=False)[-1]))
        return max(0.0, ROOM - room) + max(0.0, FREE - free)

    def hand_at(self, q):
        """Where the angles of the joints bring the fingertips, and how the hand is turned then."""
        drive, data = self.drive, self.world.data
        drive.pose.qpos[drive.own_q] = q
        if drive.wheel_q:
            drive.pose.qpos[drive.own_wheels] = data.qpos[drive.wheel_q]
        mujoco.mj_kinematics(drive.alone, drive.pose)
        turn = drive.pose.xmat[drive.own_hand].reshape(3, 3).copy()
        return drive.pose.xpos[drive.own_hand] + drive.hand.long(drive.soon(data)) * turn[:, 2], turn

    def swing(self, goal):
        """Leads the arm through the air to a pose. All joints start and stop together, so no joint can wind up on the way, as it can where the hand is led along a line. The hand goes along a curve."""
        drive, data = self.drive, self.world.data
        begin, endless = drive.joints.copy(), np.isinf(drive.high)
        way = np.where(endless, np.remainder(goal - begin + math.pi, 2 * math.pi) - math.pi, goal - begin)  # a joint without an end goes the short way around
        far = np.abs(way)
        steps = max(1, math.ceil(max(float((1.875 * far / (SHARE * drive.most)).max()), math.sqrt(5.78 * float(far.max()) / SWING) / CONTROL_S)))
        for i in range(1, steps + 1):
            q = begin + ease(i / steps) * way
            self.place, self.turn = self.hand_at(q)
            drive.ahead = drive._key(data, self.place, self.turn), q, 0.0  # the next step takes these angles as they are
            yield

    def over(self, place, turn, end=None):
        """Goes through the air to a place from which the hand then goes straight on to `end`. On that way the arm is drawn back to the pose it came with, and so it stays near it, however long the
        hand waits there. With the general bent pose instead, it crept away while it cut or held the button, and came near poses that the search had dropped."""
        pose = self.pose_for(place, turn, end)
        yield from self.swing(pose)
        self.drive.ready = self.bent if end is None else pose
        yield from self.glide(place, turn)  # what is left of the way is less than a millimeter, or what the ends of the fingers moved while they opened or closed

    # places on the bomb

    def on(self, u, v, n):
        return np.array(lay.place(self.plan, u, v, n, self.world.yaw()))

    def facing(self):
        """The turn of the hand that points straight into the front of the bomb."""
        yaw = self.world.yaw()
        return turn_of(*(lay.turned(*way, yaw) for way in ((0, 1, 0), (1, 0, 0), (0, 0, -1))))

    # the skills

    def look(self):
        """Goes back to the place from which the camera beside the hand sees the whole bomb."""
        self.doing = "looking"
        yield from self.swing(self.home)
        self.drive.ready = self.bent
        yield from self.wait(0.15)

    def look_side(self):
        """Goes to the second lookout. From there, the camera beside the hand sees whatever side of the bomb stands at the left of the robot."""
        self.doing = "looking"
        x, y, _ = self.plan["table"]
        a, b, c = lay.LOOK_SIDE
        aside = math.atan2(b, -a)
        yield from self.over(np.array((x + a, y + b, c)), about("z", -aside) @ about("y", -math.radians(45)) @ DOWN)
        yield from self.wait(0.15)

    def turn_bomb(self, to):
        """Pushes posts of the turntable to the left with closed fingers, until the bomb stands turned to the right by `to` quarters."""
        self.doing, self.fingers = "turning the bomb", CLOSED
        x, y, _ = self.plan["table"]
        post = lambda angle, r=lay.POST_R, up=lay.PUSH_AT + TIP: np.array((x + r * math.cos(angle), y + r * math.sin(angle), up))
        here = lambda: math.atan2(self.place[1] - y, self.place[0] - x) % (2 * math.pi)
        goal, high, wide = -to * math.pi / 2, 0.125, lay.POST_R + AROUND  # back around the bomb, and not straight through its corner
        ahead = (lay.POST_THICK + FINGER + 0.012) / lay.POST_R
        yield from self.over(post(3.9 if abs(here() - math.pi) < 0.3 else min(max(here(), 2.3), 3.9), wide, high), DOWN)  # from the first lookout straight to the right side: in front of it, an arm has little room
        while self.world.yaw() > goal + 0.06:
            angle = min(a for a in ((self.world.yaw() + (k + 0.5) * math.pi / 2) % (2 * math.pi) for k in range(4)) if a > math.pi + NEAREST)  # the next post on the right
            far = min(self.world.yaw() - goal, angle - FARTHEST)
            stop, begin, a = self.world.yaw() - far, here(), angle + ahead
            yield from self.follow(lambda k: (post(begin + k * (a - begin), wide, high), DOWN), 1.875 * abs(a - begin) * wide / 0.45)
            yield from self.glide(post(a, wide), fast=0.4)  # down outside the edge of the bomb, and then in under it
            yield from self.glide(post(a), fast=0.3)
            yield from self.follow(lambda k: (post(a - k * (far + ahead)), DOWN), 1.875 * (far + ahead) * lay.POST_R / 0.32, lambda: self.world.yaw() < stop + 0.01)
            back = here() + 0.16  # far enough to leave the post beside the fingers, however the hand is turned against it
            yield from self.glide(post(back), fast=0.2)
            yield from self.glide(post(back, wide), fast=0.3)  # first out from under the edge of the bomb, and then up
            yield from self.glide(post(back, wide, high), fast=0.4)

    def led(self, tips, tool):
        """Where the hand has to go so that the tips of the cutters come to `tips` and the cutters into the turn `tool` (columns: across the handles, along the pivot, up). The robot sees how the cutters lie in its hand."""
        d, m = self.world.data, self.world.model
        now = d.body("cutters").xmat.reshape(3, 3) @ about("y", d.qpos[self.world.q["pivot"]] / 2)
        turn = tool @ now.T
        return tips + turn @ (self.drive.fingertips(d) - d.site("cutter tips").xpos), turn @ d.xmat[self.world.wrist].reshape(3, 3)

    def over_stand(self, up):
        x, y, turn = self.plan["stand"]
        return np.array((x, y, lay.CUTTERS_Z + scene.CUTTERS["grip at"] + up)), about("z", turn) @ DOWN

    def take_cutters(self):
        """Takes the cutters by both handles. Their spring holds them open, so a light grip is enough to carry them."""
        self.doing, self.fingers = "grasping", OPEN
        place, turn = self.over_stand(0.0)
        yield from self.over(place + [0, 0, STRAIGHT], turn, place)
        yield from self.glide(place, turn, fast=0.25)
        self.fingers = HOLD
        yield from self.wait(0.5)
        self.doing = "carrying"
        yield from self.glide(place + [0, 0, STRAIGHT], turn, fast=0.3)

    def cut(self, wire, up=0.0, aside=0.0, squeeze=CLOSED):
        """Cuts a wire in its middle, where it lies now. Wires count from the top. The other words only serve to try out what a bad aim does."""
        u, v, n = self.world.wire_lies(wire)
        yield from self.cut_at(u + up, v + aside, squeeze, min(max(n, lay.RISE + 0.001), lay.RISE + 0.005))

    def cut_at(self, u, v, squeeze=CLOSED, deep=lay.RISE + 0.005):
        """Brings the blades around what is at this place on the front of the bomb, and closes them. `deep` is how far the middle of the blades stays from the panel."""
        self.doing, front = "aiming", self.facing()
        out, tool = -front[:, 2], turn_of(front[:, 1], np.cross(-front[:, 2], front[:, 1]), -front[:, 2])
        tips = self.on(u, v, deep)
        yield from self.over(tips + out * (REACH + STRAIGHT), front, tips + out * REACH)
        yield from self.wait(0.25)
        place, turn = self.led(tips, tool)
        yield from self.glide(place + out * 0.03, turn)
        yield from self.glide(place, turn, fast=SLOW)
        yield from self.wait(0.2)
        self.doing, self.fingers = "cutting", squeeze
        yield from self.wait(0.7)
        half, steps = self.drive.opening(self.world.data) - 0.002, round(0.6 * self.pace / CONTROL_S)  # the spring opens the cutters, and the fingers stay on the handles
        for i in range(1, steps + 1):
            self.fingers = half + (HOLD - half) * min(1.0, 1.3 * i / steps)
            yield
        self.doing = "carrying"
        yield from self.glide(place + out * STRAIGHT, turn, fast=0.25)

    def put_cutters(self):
        """Puts the cutters back into their stand."""
        self.doing = "placing"
        above, turn = self.over_stand(STRAIGHT)
        x, y, heading = self.plan["stand"]
        yield from self.over(above, turn, above - [0, 0, STRAIGHT])
        yield from self.wait(0.25)
        place, turn = self.led(np.array((x, y, lay.CUTTERS_Z + 0.004 - scene.CUTTERS["tips at"])), about("z", heading))
        yield from self.glide(place + [0, 0, STRAIGHT], turn)
        yield from self.glide(place, turn, fast=0.10)
        self.fingers = OPEN
        yield from self.wait(0.3)
        yield from self.glide(place + [0, 0, STRAIGHT], turn, fast=0.3)

    def push_in(self, u, v, top, deep, doing):
        """Pushes something into the front of the bomb with closed fingers, and leaves it pushed."""
        self.doing, self.fingers = doing, CLOSED
        front = self.facing()
        yield from self.over(self.on(u, v, top + TIP + STRAIGHT), front, self.on(u, v, top + TIP - deep - 0.001))
        yield from self.glide(self.on(u, v, top + TIP + 0.004), front, fast=0.3)
        yield from self.glide(self.on(u, v, top + TIP - deep - 0.001), front, fast=0.08)
        yield from self.wait(0.10)

    def let_go(self, u, v, top):
        yield from self.glide(self.on(u, v, top + TIP + STRAIGHT), fast=0.35)

    def button_place(self):
        u, v = lay.CELLS[self.plan["cells"]["button"]]
        return u + lay.BUTTON_AT[0], v + lay.BUTTON_AT[1], lay.BUTTON_HIGH

    def press_at(self, u, v, top):
        """Pushes down whatever stands `top` over the front of the bomb at this place, and lets go at once."""
        yield from self.push_in(u, v, top, lay.BUTTON_TRAVEL, "pressing")
        yield from self.let_go(u, v, top)

    def press_button(self):
        """Pushes the button and lets go at once."""
        yield from self.press_at(*self.button_place())

    def hold_button(self, until, place=None):
        """Pushes the button, keeps it down until `until()` is true, and lets go."""
        u, v, top = place or self.button_place()
        yield from self.push_in(u, v, top, lay.BUTTON_TRAVEL, "pressing")
        self.doing = "holding the button"
        yield from self.until(until, 300.0)
        yield from self.let_go(u, v, top)

    def key_place(self, position):
        u, v = lay.CELLS[self.plan["cells"]["memory"]]
        return u + lay.KEY_U, v + lay.key_v(position), lay.CAP[2]

    def press_key(self, position):
        """Pushes one key of Memory down until it stops, and lets it come up."""
        u, v, top = self.key_place(position)
        yield from self.push_in(u, v, top, lay.KEY_TRAVEL, "pressing")
        yield from self.let_go(u, v, top)

    def press_all_keys(self, half=0.0205):
        """Turns the hand by a quarter, opens the fingers so far that each one lies on two keys, and pushes the whole row down at once."""
        self.doing = "pressing"
        front = self.facing()
        u, v, top = self.key_place(2.5)
        place, drive = self.on(u, v, top + TIP + STRAIGHT), self.drive
        ahead = math.atan2(place[1] - drive.stand[1], place[0] - drive.stand[0])

        def room(turn):
            """How far the last joint stays from its ends. A quarter to the left and a quarter to the right put the two fingers onto the same keys, and the wrist may have room for one only."""
            off = math.remainder(ahead - math.atan2(turn[1, 0], turn[0, 0]) - (drive.kind.low + drive.kind.high) / 2, 2 * math.pi)
            return (drive.kind.high - drive.kind.low) / 2 - abs(off)

        across = max((turn_of(s * front[:, 1], -s * front[:, 0], front[:, 2]) for s in (-1, 1)), key=room)
        self.fingers = half  # m, the inner face of each finger. Each finger then reaches over the gap between two keys
        yield from self.over(place, across, self.on(u, v, top + TIP - lay.KEY_TRAVEL - 0.004))
        yield from self.glide(self.on(u, v, top + TIP + 0.004), fast=0.3)
        yield from self.glide(self.on(u, v, top + TIP - lay.KEY_TRAVEL - 0.004), fast=0.08)  # four springs at once push back harder
        yield from self.wait(0.30)
        yield from self.glide(self.on(u, v, top + TIP + STRAIGHT), fast=0.3)
