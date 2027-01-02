"""The skills of the robot on the raft. A plan calls them one after the other.

Each skill is a generator that yields once per control step. The hand gets goals in the room: a point for the middle of the
fingers, and three axes: where the hand points, where its left finger is, and where its camera is. Nothing here knows which
arm carries them out, see env/arm.py. Things stay in the hand by friction alone.
"""

import heapq
import math

import numpy as np

from env.arm import READY, Arm
from env.scene import BARREL_H, BARREL_R, BENCH_X, BENCH_Y, BENCH_Z, CANTEEN_Y, CANTEEN_Z, BASIN_Z, CUP_H, CUP_R, DISH_Y, GRILL, GRILL_Z, HAMMER_Y, HOOK_X, HOOK_Y, HOOK_Z, NAIL, PLATE, PURIFIER, SEA, STAND_X, STAND_Z, TABLE, TABLE_Z, TILE, TILES, TRAY_Y, at, corner, drawn, slot, turned
from env.tidybot import ARM, CLOSED, GRIPPER, OPEN, PADS

CONTROL_S = 0.02
SPEED, TURN = 0.5, 1.5  # m/s and rad/s
BRAKE, SPIN_UP = 0.8, 2.5  # m/s^2 and rad/s^2
ROOM, CLOSE, SHORE = 0.30, 0.25, 0.35  # m, from the middle of the base to furniture on the way, to the furniture it works at, and to open water
TILT = math.radians(40)  # the hand points this much down when it holds a level tool or cup
HAMMER_FACE = np.array([0.22, 0, -0.05])  # the place that hits, seen from the hammer
LIFT, FALL = 0.8, (-0.65, 0, -1)  # the share of its full speed at which the arm lifts the hammer, and the way it comes down. Straight down would be half as fast
OVER = np.array([0, 0, 1.0])


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def aim(heading, down=0.0, roll=0.0):
    """The axes of a hand that points to a heading and down, and is rolled about the way it points."""
    c, s, cd, sd = math.cos(heading), math.sin(heading), math.cos(down), math.sin(down)
    along, left = np.array([c * cd, s * cd, -sd]), np.array([-s, c, 0])
    up = np.cross(along, left)
    return np.column_stack([along, math.cos(roll) * left + math.sin(roll) * up, math.cos(roll) * up - math.sin(roll) * left])


def spin(axis, angle):
    """A turn about an axis, as a matrix."""
    x, y, z = axis
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * K @ K


def between(a, b, share):
    """The axes on the way from one pose to another."""
    R = b @ a.T
    way = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    size = np.linalg.norm(way)
    if size < 1e-9:
        return b if share >= 1 or np.trace(R) > 0 else a
    return spin(way / size, math.atan2(size, np.trace(R) - 1) * share) @ a


def crosses(a, b, box, margin):
    """Whether the straight line between two points meets a box, made larger by a margin."""
    first, last = 0.0, 1.0
    for start, end, least, most in ((a[0], b[0], box[0] - margin, box[1] + margin), (a[1], b[1], box[2] - margin, box[3] + margin)):
        step = end - start
        if abs(step) < 1e-9:
            if not least < start < most:
                return False
            continue
        one, two = sorted(((least - start) / step, (most - start) / step))
        first, last = max(first, one), min(last, two)
    return first < last


class Robot:
    def __init__(self, model, data, plan, game):
        self.model, self.data, self.plan, self.game = model, data, plan, game
        self.eyes = None  # its cameras, filled in by the trial
        self._at = model.joint("robot joint_x").qposadr[0]
        self._ctrl = {model.actuator(k).name[len("robot "):]: k for k in range(model.nu) if model.actuator(k).name.startswith("robot ")}
        self._pads = [[model.geom(f"robot {name}").id for name in side] for side in PADS]
        self._v, self._steered, self._left = np.zeros(3), False, 0.0  # the speed of the base as it was told last, and how far it has to go
        self._above = False
        self.arm = Arm(self.set, CONTROL_S)
        self.set({GRIPPER: CLOSED})
        x, y, heading = plan["robot"]
        data.qpos[self._at:self._at + 3] = self._here = np.array([*at(plan, x, y), turned(plan, heading)])
        for joint, angle in zip(ARM, READY["folded"]):
            data.qpos[model.joint(f"robot {joint}").qposadr[0]] = angle

    # what it knows about itself
    def base(self):
        """The base in the room."""
        return self.data.qpos[self._at:self._at + 3].copy()

    def pose(self):
        """The base in the drawing of env/scene.py."""
        x, y, heading = self.base()
        return (*map(float, drawn(self.plan, x, y)), self.plan["mirror"] * wrap(float(heading) - turned(self.plan, 0)))

    def place(self):
        """The foundation under the middle of its base."""
        x, y, _ = self.pose()
        return next(tile for tile in TILES if corner(self.plan, tile) == (math.copysign(1, x), math.copysign(1, y)))

    @property
    def holding(self):
        """The name of the thing that both sides of the hand touch, or None."""
        pairs = self.data.contact.geom
        sides = []
        for side in self._pads:
            mine = np.isin(pairs, side)
            sides.append({self.model.geom_bodyid[g] for g in pairs[mine[:, ::-1]]})
        both = sides[0] & sides[1]
        return self.model.body(both.pop()).name if both else None

    def see(self, camera):
        """A picture from one of its cameras: wrist or base."""
        return self.eyes.take(camera)

    def set(self, targets):
        for key, value in targets.items():
            self.data.ctrl[self._ctrl[key]] = value

    # moves only send goals to the motors. play() runs them side by side and lets the time pass
    def play(self, *moves):
        moves = list(moves)
        while moves:
            self._steered = False
            moves = [move for move in moves if next(move, self) is not self]
            if not moves:
                break
            if not self._steered:
                self._steer(self._here)
            yield

    def wait(self, seconds):
        yield from self.play(self._pause(seconds))

    def _pause(self, seconds):
        for _ in range(round(seconds / CONTROL_S)):
            yield

    def _then(self, *moves):
        for move in moves:
            yield from move

    def _until(self, done, move):
        for _ in move:
            if done():
                break
            yield
        self._here = self.base()

    def _when_near(self, far, *moves):
        """Begins with these moves once the drive that runs beside them has this far to go."""
        while self._left > far:
            yield
        yield from self._then(*moves)

    def _ready(self, posture):
        """The arm goes to one of its postures. Where the hand is above something, the base backs off first."""
        start = self.base()[:2]
        while self._above and self._left > 0.05 and math.dist(start, self.base()[:2]) < 0.25:
            yield
        self._above = False
        yield from self.arm.ready(posture)

    def _steer(self, goal, left=0.0):
        """One step of the base toward a pose. `left` is how far it still has to go after that."""
        off = goal - self.base()
        far = math.hypot(*off[:2])
        want = np.zeros(3)
        if far > 1e-6:
            want[:2] = off[:2] / far * min(SPEED, math.sqrt(1.2 * BRAKE * (far + left)), 4 * (far + left))
        want[2] = math.copysign(min(TURN, math.sqrt(1.2 * SPIN_UP * abs(off[2])), 4 * abs(off[2])), off[2])
        change = want - self._v
        change[:2] *= min(1, BRAKE * CONTROL_S / max(1e-9, math.hypot(*change[:2])))
        change[2] = max(-SPIN_UP * CONTROL_S, min(SPIN_UP * CONTROL_S, change[2]))
        self._v = self._v + change
        self.set(dict(zip(("joint_x", "joint_y", "joint_th"), map(float, self._v))))
        self._steered = True
        return far

    def _way(self, a, b):
        """The shortest way between two points of the drawing, around the furniture and the missing foundations."""
        side, edge = self.plan["bench"], TILE - SHORE + 0.005
        boxes = [(PURIFIER[0] + STAND_X - 0.12, PURIFIER[0] + 0.17, PURIFIER[1] - 0.17, PURIFIER[1] + 0.17), (TABLE[0] - 0.17, TABLE[0] + 0.17, TABLE[1] - 0.31, TABLE[1] + 0.31),
                 (GRILL[0] - 0.2, GRILL[0] + 0.2, GRILL[1] - 0.2, GRILL[1] + 0.2), (HOOK_X + 0.16, 1.6, HOOK_Y - 0.03, HOOK_Y + 0.03),
                 (BENCH_X - 0.19, BENCH_X + 0.19, *sorted((side * (BENCH_Y - 0.28), side * (BENCH_Y + 0.28)))), (BENCH_X - 0.07, BENCH_X + 0.12, *sorted((side * (HAMMER_Y - 0.04), side * (HAMMER_Y + 0.04))))]
        for tile in self.game.lost:
            x, y = corner(self.plan, tile)
            more = SHORE - ROOM
            boxes.append((min(0, x * TILE) - more, max(0, x * TILE) + more, min(0, y * TILE) - more, max(0, y * TILE) + more))
        points = [tuple(a), tuple(b)]
        for x0, x1, y0, y1 in boxes:
            points += [(x, y) for x in (x0 - ROOM - 0.04, x1 + ROOM + 0.04) for y in (y0 - ROOM - 0.04, y1 + ROOM + 0.04) if abs(x) <= edge and abs(y) <= edge]
        free = lambda p, q: not any(crosses(p, q, box, CLOSE - 0.012 if any(crosses(end, end, box, ROOM) for end in (a, b) if end in (p, q)) else ROOM) for box in boxes)
        best, queue = {}, [(0.0, 0, [0])]
        while queue:
            length, here, way = heapq.heappop(queue)
            if here in best:
                continue
            best[here] = length
            if here == 1:
                return [points[k] for k in way[1:]]
            for other in range(1, len(points)):
                if other not in best and free(points[here], points[other]):
                    heapq.heappush(queue, (length + math.dist(points[here], points[other]), other, way + [other]))
        return [tuple(b)]  # it is stuck, so it tries the straight line

    def drive(self, x, y, heading, limit_s=20):
        """To a pose in the drawing. It can turn on the way."""
        way = [np.array(at(self.plan, *point)) for point in self._way(self.pose()[:2], (x, y))]
        here = self.base()
        turn, middle = wrap(turned(self.plan, heading) - here[2]), wrap(math.atan2(-here[1], -here[0]) - here[2])
        if abs(turn) > 2.4 and turn * middle < 0:  # what it holds swings over the middle of the raft, and not over the furniture at the edge
            turn -= math.copysign(2 * math.pi, turn)
        heading = here[2] + turn
        for _ in range(round(limit_s / CONTROL_S)):
            left = sum(math.dist(p, q) for p, q in zip(way, way[1:]))
            far = self._steer(np.array([*way[0], heading]), left)
            self._left = far + left
            if len(way) > 1 and far < 0.08:
                way.pop(0)
            self._here = np.array([*way[-1], heading])
            off = self._here - self.base()
            if len(way) == 1 and math.hypot(*off[:2]) < 0.01 and abs(off[2]) < 0.015:
                break
            yield
        self._left = 0.0

    def to(self, point, heading, ahead, aside=0.0):
        """Drives to where the hand reaches a point of the room in front of the base."""
        x, y = point[0] - ahead * math.cos(heading) + aside * math.sin(heading), point[1] - ahead * math.sin(heading) - aside * math.cos(heading)
        return self.drive(*drawn(self.plan, x, y), self.plan["mirror"] * (heading - turned(self.plan, 0)))

    def _toward(self, x, y, ahead):
        """The direction in which to reach for a place of the drawing, mostly straight on. It is at an angle where the base would stand too close to a missing foundation."""
        for turn in (sign * k * 0.05 for k in range(21) for sign in (-1, 1)):
            stand = x - ahead * math.cos(turn), y - ahead * math.sin(turn)
            if all(math.dist(stand, [max(min(0, side * TILE), min(max(0, side * TILE), at_)) for side, at_ in zip(corner(self.plan, tile), stand)]) > SHORE - 0.01 for tile in self.game.lost):
                return turned(self.plan, turn)
        return turned(self.plan, 0)

    def trace(self, *goals):
        """Leads the hand along straight lines, without a stop on the way. Each goal is (point, axes, seconds). If a joint cannot follow, it takes longer."""
        stops, clock, total = [(*self.arm.hand(self.base()), 0.0)], 0.0, 0.0
        for point, axes, seconds in goals:
            total += seconds
            stops.append((np.asarray(point), axes, total))
        while clock < total:
            ahead = min(total, clock + CONTROL_S)
            now = total * (ahead / total) ** 2 * (3 - 2 * ahead / total)
            k = next(k for k in range(1, len(stops)) if now <= stops[k][2] + 1e-9)
            (a, turn_a, start), (b, turn_b, end) = stops[k - 1:k + 1]
            share = (now - start) / (end - start)
            could = self.arm.bring(a + (b - a) * share, between(turn_a, turn_b, share), self.base())
            clock = ahead if could > 0.98 else clock + could * CONTROL_S
            yield

    # things
    def _grip(self, name):
        """Where the handle of a thing is, and its heading."""
        site = self.data.site(f"{name} grip")
        return site.xpos.copy(), math.atan2(site.xmat[3], site.xmat[0])

    def _has(self, name):
        """Whether the handle of a thing is between the fingers. After a blow it may have lost one of them for a moment."""
        return math.dist(self.data.site(f"{name} grip").xpos, self.data.site("robot tip").xpos) < 0.05

    def _body(self, name):
        body = self.data.body(name)
        return body.xpos.copy(), body.xmat.reshape(3, 3).copy()

    def _held(self, name):
        """The thing as the hand sees it: where it is, and its axes."""
        hand, (point, axes) = self.data.site("robot tip"), self._body(name)
        R = hand.xmat.reshape(3, 3)
        return R.T @ (point - hand.xpos), R.T @ axes

    def _bent(self, name):
        """How far the hand points down when the thing in it is level. A swing that goes on after the blow makes it more, and one that stops early makes it less."""
        return math.asin(max(-1.0, min(1.0, self._held(name)[1][2, 0])))

    def _so(self, held, point, axes):
        """Where the hand has to be so that a thing in it has this pose."""
        R = axes @ held[1].T
        return point - R @ held[0], R

    def _shut(self, name, limit_s=0.8):
        """Closes the hand until it holds the thing."""
        self.set({GRIPPER: CLOSED})
        firm = 0
        for _ in range(round(limit_s / CONTROL_S)):
            firm = firm + 1 if self.holding == name else 0
            if firm > 7:
                return
            yield

    def _take(self, name, down, ahead, ready, lift=0.06, heading=None):
        """Drives to a thing, takes it, and lifts it. The base looks the same way as the hand, or to `heading`. Tries three times."""
        if name in self.game.sunk:
            return False
        yield from self._clear()
        for _ in range(3):
            point, turn = self._grip(name)
            if name == "potato":
                turn = self._lies(name, heading)
            axes = aim(turn, down)
            self.set({GRIPPER: OPEN})
            yield from self.play(self.to(point, turn if heading is None else heading, ahead), self._then(self._ready(ready), self._when_near(0.2, self.trace((point - 0.09 * axes[:, 0], axes, 0.7), (point, axes, 0.4)))))
            yield from self.play(self._shut(name))
            yield from self.play(self.trace((point + lift * OVER, axes, 0.4)))
            if self.holding == name:
                return True
            self.set({GRIPPER: OPEN})
            yield from self.play(self.trace((point + lift * OVER - 0.05 * axes[:, 0], axes, 0.4)))
        return False

    def _clear(self, high=0.5):
        """Lifts a low hand above the tables before the base turns."""
        point, axes = self.arm.hand(self.base())
        if point[2] < high - 0.1:
            yield from self.play(self.trace(((*point[:2], high), axes, 0.5)))

    def _bring(self, name, point, axes, before, seconds):
        """Leads a thing in the hand to a pose in the room, through a place `before` it."""
        held, point = self._held(name), np.asarray(point)
        yield from self.trace((*self._so(held, point + before, axes), seconds), (*self._so(held, point, axes), 0.5))

    def _put(self, name, point, axes, ready, ahead, before=0.06 * OVER, seconds=0.8):
        """Drives to where a thing belongs, puts it there, lets go, and draws the hand back."""
        heading = math.atan2(axes[1, 0], axes[0, 0])
        yield from self._clear()
        yield from self.play(self.to(point, heading, ahead), self._then(self._ready(ready), self._when_near(0.1, self._bring(name, point, axes, before, seconds))))
        yield from self.wait(0.1)
        yield from self._let_go()

    def _let_go(self, back=0.10):
        self.set({GRIPPER: OPEN})
        yield from self.wait(0.3)
        point, axes = self.arm.hand(self.base())
        yield from self.play(self.trace((point - back * axes[:, 0], axes, 0.5)))

    # water
    def take_cup(self):
        if (yield from self._take("cup", TILT, 0.56, "level")):
            yield from self._away(0.10)

    def _away(self, far):
        """Backs off from what is in front, with the hand as it is."""
        x, y, heading = self.base()
        yield from self.play(self.drive(*drawn(self.plan, x - far * math.cos(heading), y - far * math.sin(heading)), self.pose()[2]))

    def _cup(self, mouth, heading, tilt=0.0):
        """Where the hand has to be so that the middle of the mouth of the cup is at a point, and it leans this much to the front."""
        axes = aim(heading, tilt)
        return self._so(self._held("cup"), np.asarray(mouth) - CUP_H * axes[:, 2], axes)

    def scoop(self):
        """Dips the cup into the sea with its mouth ahead, and lifts it out level."""
        y, out = 0.565, 1.95
        heading = turned(self.plan, 0)
        sea = lambda z: np.array([*at(self.plan, out, y), SEA + z])
        yield from self.play(self.drive(TILE - SHORE - 0.01, y, 0), self._ready("level"))
        yield from self.play(self.trace((*self._cup(sea(0.08), heading, 0.3), 1.2), (*self._cup(sea(-0.03), heading, 0.7), 0.6)))
        yield from self.wait(0.3)
        yield from self.play(self.trace((*self._cup(sea(-0.025), heading), 0.5), (*self._cup(sea(0.15), heading), 0.8)))
        yield from self.play(self._ready("level"))

    def pour(self, where):
        """Rolls the cup over the basin of the purifier or the funnel of the canteen. Its lower lip stays over the middle."""
        (x, y), rim = {"purifier": (PURIFIER, BASIN_Z), "canteen": ((TABLE[0], TABLE[1] + CANTEEN_Y), CANTEEN_Z)}[where]
        heading, target = self._toward(x, y, 0.70), np.array([*at(self.plan, x, y), rim + 0.03])
        yield from self.play(self.to(target, heading, 0.70), self._ready("high"))
        place, turn = self._held("cup")

        def rolled(angle):
            axes = aim(heading, TILT, math.radians(angle))
            up = (axes @ turn)[:, 2]  # the way the cup opens
            side = up[:2] / max(1e-6, math.hypot(*up[:2]))
            lip = axes @ (place + CUP_H * turn[:, 2]) + CUP_R * np.array([*(side * up[2]), -math.hypot(*up[:2])])
            return target - lip + 1.05 * CUP_H * max(0.0, up[2]) * OVER, axes  # its bottom stays above the rim too

        last = next((angle for angle in range(90, 181, 5) if (rolled(angle)[1] @ turn)[2, 2] < 0.17), 150)  # 80 degrees to the side, so nothing stays in it
        steps = [rolled(last * k / 12) for k in range(1, 13)]
        yield from self.play(self.trace((*rolled(0), 0.8)))
        yield from self.play(self.trace(*((*step, 0.15) for step in steps)))
        yield from self.wait(0.1)
        yield from self.play(self.trace(*((*step, 0.1) for step in steps[::-1]), (*rolled(0), 0.1)))
        yield from self.play(self._ready("high"))
        self._above = True

    def set_cup(self):
        """Puts the cup under the spout of the purifier."""
        axes, point = aim(turned(self.plan, 0)), np.array([*at(self.plan, PURIFIER[0] + STAND_X, PURIFIER[1]), STAND_Z])
        yield from self._put("cup", point, axes, "level", 0.74, 0.02 * OVER - 0.13 * axes[:, 0])

    # armor
    def take_plate(self, number):
        yield from self._take(f"plate {number}", math.pi / 2, 0.4 + 0.1 * number, "down", 0.12)

    def lay_plate(self, tile):
        """Puts the plate in the hand where the armor of a foundation belongs."""
        name = self.holding
        if not name:
            return
        (x, y), sea = slot(self.plan, tile)
        yield from self._put(name, np.array([*at(self.plan, x, y), PLATE[2]]), aim(turned(self.plan, sea)), "down", 0.55, 0.05 * OVER)

    def take_hammer(self):
        yield from self._take("hammer", TILT, 0.60, "level", 0.10)

    def nail(self, tile):
        """Drives in both nails of the plate on a foundation, blow by blow."""
        (x, y), sea = slot(self.plan, tile)
        spot, heading = at(self.plan, x, y), turned(self.plan, sea)
        number = min((1, 2), key=lambda n: math.dist(self.data.body(f"plate {n}").xpos[:2], spot))
        marks = sorted("ab", key=lambda mark: math.dist(self.data.geom(f"nail {number} {mark} head").xpos[:2], self.base()[:2]))
        self.blows = {}
        if self.place() != tile:
            yield from self._clear()
        for mark in marks:
            yield from self._clear(0.35)
            nail = f"nail {number} {mark}"
            head, depth = self.data.geom(f"{nail} head"), self.data.joint(nail)
            x, y = drawn(self.plan, *head.xpos[:2])
            x, y = math.copysign(max(SHORE + 0.03, abs(x)), x), y - math.copysign(0.86, y)  # it stays away from a foundation that may be gone
            spot = np.array([*at(self.plan, x, y), heading])
            up, _ = self._swing(head.xpos, heading, spot)
            up = self.arm.to(up, LIFT)
            yield from self.play(self.drive(x, y, sea), up if math.dist(self.pose()[:2], (x, y)) < 0.6 else self._then(self._ready("level"), self._when_near(0.4, up)))
            for blow in range(1, 13):
                if depth.qpos[0] > 0.96 * NAIL or not self._has("hammer"):
                    break
                up, down = self._swing(head.xpos, heading, self.base())
                yield from self.play(self.arm.to(up, LIFT))
                start, over = depth.qpos[0], max(-0.05, min(0.1, 0.35 * (TILT - self._bent("hammer"))))
                yield from self.play(self.arm.swing(down, lambda: depth.qpos[0] > start + 0.0005 and depth.qvel[0] < 0.05, over))
                self.blows[nail] = blow

    def _swing(self, nail, heading, base):
        """The postures before and at the end of a blow on the head of a nail."""
        held, axes = self._held("hammer"), aim(heading)
        down = self.arm.solve(*self._so(held, nail + 0.003 * OVER - axes @ HAMMER_FACE, axes), base)
        return self.arm.wind_up(down, held[0] + held[1] @ HAMMER_FACE, FALL, 0.28), down

    def put_hammer(self):
        point = np.array([*at(self.plan, BENCH_X + 0.18, HAMMER_Y * self.plan["bench"]), 0.452])
        yield from self._put("hammer", point, aim(turned(self.plan, math.pi)), "level", 0.64, 0.08 * OVER)

    # food
    def take_hook(self):
        yield from self._take("hook", TILT, 0.60, "level", 0.12)

    def _barrel(self):
        """Where the barrel is in the drawing."""
        return drawn(self.plan, *self.data.body("barrel").xpos[:2])

    def catch_barrel(self, y=-0.60, lean=math.radians(8)):
        """Reaches over the barrel with the prong, lowers it behind it, and pulls."""
        axes = aim(turned(self.plan, 0), lean)

        def prong(x, z):
            return self._so(self._held("hook"), np.array([*at(self.plan, x, y), z]) - 1.0 * axes[:, 0], axes)

        behind, near = self._barrel()[0] + BARREL_R + 0.07, TILE + 2 * BARREL_R + 0.03
        yield from self.play(self.drive(0.80, y, 0), self._when_near(0.3, self.trace((*prong(behind, 0.46), 1.5))))
        while self._barrel()[1] > y + 2.2 * self.plan["barrel_speed"]:
            yield from self.play(self.trace((*prong(behind, 0.46), 0.5)))  # the long hook sinks a little in the hand
        yield from self.play(self.trace((*prong(behind, 0.17), 1.0)))
        yield from self.play(self._until(lambda: self._barrel()[0] < TILE + BARREL_R + 0.05, self.drive(0.40, y, 0)), self._until(lambda: self._barrel()[0] < TILE + BARREL_R + 0.05, self.trace((*prong(near, 0.17), 2.0))))
        yield from self.wait(0.3)
        place, R = self._body("hook")
        out = drawn(self.plan, *(place + R[:, 0])[:2])[0] + 0.07  # off the barrel first, and then up
        yield from self.play(self.trace((*prong(out, 0.17), 0.5)))
        yield from self.play(self.trace((*prong(out, 0.46), 0.8)))

    def put_hook(self):
        point = np.array([*at(self.plan, HOOK_X, HOOK_Y), HOOK_Z + 0.002])
        yield from self._put("hook", point, aim(turned(self.plan, 0)), "level", 0.60, 0.10 * OVER)

    def _lies(self, name, heading):
        """The direction of the long side of a thing, the one that is closer to a heading."""
        way = self._body(name)[1][:, 0]
        off = wrap(math.atan2(way[1], way[0]) - heading) if math.hypot(*way[:2]) > 0.3 else 0.0
        return heading + (off + math.pi / 2) % math.pi - math.pi / 2

    def _put_potato(self, x, y, z, ahead=0.55):
        """The hand points straight down, and nobody cares how the potato lies."""
        heading, point = self._toward(x, y, ahead), np.array([*at(self.plan, x, y), z + 0.029])
        axes = aim(heading, math.pi / 2)
        yield from self._clear()
        yield from self.play(self.to(point, heading, ahead), self._then(self._ready("down"), self._when_near(0.1, self._lower(point, axes))))
        yield from self.wait(0.1)
        yield from self._let_go()

    def _lower(self, point, axes):
        low = point - axes @ self._held("potato")[0]
        yield from self.trace((low + 0.06 * OVER, axes, 0.7), (low, axes, 0.4))

    def take_potato(self):
        x, y = drawn(self.plan, *self._grip("potato")[0][:2])
        yield from self._take("potato", math.pi / 2, 0.55, "down", 0.10, self._toward(x, y, 0.55))

    def grill_potato(self):
        yield from self._put_potato(*GRILL, GRILL_Z)

    def lift_potato(self):
        yield from self.take_potato()

    def serve_potato(self):
        yield from self._put_potato(TABLE[0], TABLE[1] + DISH_Y, TABLE_Z + 0.008)

    # waiting, and getting out of trouble
    def let_go(self):
        """Opens the hand and lifts it, wherever it is."""
        yield from self._let_go(0.06)
        yield from self.play(self._ready("level"))

    def leave(self, tile):
        """Drives off a foundation if it is on it, to one that is there, and to one with armor if there is a choice."""
        if self.place() != tile:
            return
        x, y = corner(self.plan, tile)
        ways = [name for name in TILES if name not in self.game.lost and name != tile and 0 in (corner(self.plan, name)[0] - x, corner(self.plan, name)[1] - y)]
        if ways:
            to = min(ways, key=lambda name: (name not in self.game.armoured, math.dist(self.pose()[:2], [0.5 * side for side in corner(self.plan, name)])))
            yield from self.play(self.drive(*(0.5 * side for side in corner(self.plan, to)), self.pose()[2]), self._ready("level"))
