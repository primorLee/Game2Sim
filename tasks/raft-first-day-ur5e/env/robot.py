"""The skills of the robot on the raft. A plan calls them one after the other.

Each skill is a generator that yields once per control step. The hand gets goals in the room: a point for the middle of the
grasp, and three axes: along the bar in the hand, from the fingers to the heel, and into the palm. Nothing here knows which
arm carries them out, see env/arm.py. Things stay in the hand by friction alone.
"""

import functools
import heapq
import math

import numpy as np

from env.arm import AHEAD, BACK, DIP, FALL, HOLD, LIFT, READY, Arm, Hand
from env.scene import (BARREL_R, BASIN_Z, BENCH_X, BENCH_Y, CANTEEN_Y, CANTEEN_Z, CUP_H, CUP_R, DISH_Y, GRILL, GRILL_Z, HAMMER_Y, HOOK_X, HOOK_Y, HOOK_Z, NAIL,
                       PLATE, PURIFIER, SEA, STAND_X, STAND_Z, TABLE, TABLE_Z, TILE, TILES, at, corner, drawn, slot, turned)
from env.ur5e import ARM, FINGERS, PADS

CONTROL_S = 0.02
SPEED, TURN = 0.5, 1.5  # m/s and rad/s
BRAKE, SPIN_UP = 0.8, 2.5  # m/s^2 and rad/s^2
ROOM, CLOSE, SHORE = 0.30, 0.238, 0.35  # m, from the middle of the base to furniture on the way, to the furniture it works at, and to open water
NAIL_IN = 0.96 * NAIL
HAMMER_FACE = np.array([0.22, 0, -0.05])  # the place that hits, seen from the hammer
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


def needs(name):
    """A skill that does nothing when the thing it works with is not in the hand."""
    def wrap_skill(skill):
        @functools.wraps(skill)
        def checked(self, *what):
            if self._has(name):
                yield from skill(self, *what)
        return checked
    return wrap_skill


class Robot:
    def __init__(self, model, data, plan, game):
        self.model, self.data, self.plan, self.game = model, data, plan, game
        self.eyes = None  # its cameras, filled in by the trial
        self._at = model.joint("robot joint_x").qposadr[0]
        self._ctrl = {model.actuator(k).name[len("robot "):]: k for k in range(model.nu) if model.actuator(k).name.startswith("robot ")}
        self._pads = [[model.geom(f"robot {name}").id for name in side] for side in PADS]
        self._v, self._steered, self._left = np.zeros(3), False, 0.0  # the speed of the base as it was told last, and how far it has to go
        self._above = False  # whether the hand is over something that is as high as the hand
        self._last = None  # what it held a moment ago
        self.blows = {}  # how many each nail has got
        self.arm, self.hand = Arm(self.set, CONTROL_S), Hand(self.set, CONTROL_S)
        x, y, heading = plan["robot"]
        data.qpos[self._at:self._at + 3] = self._here = np.array([*at(plan, x, y), turned(plan, heading)])
        for joint, angle in (*zip(ARM, READY["folded"]), *zip(FINGERS, self.hand.at)):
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
        """The name of the thing that both sides of the hand touch, or None. A blow can lift it off one side for a moment, so it also counts while it stays in its place in the closed hand."""
        pairs = self.data.contact.geom
        sides = []
        for side in self._pads:
            mine = np.isin(pairs, side)
            sides.append({self.model.geom_bodyid[g] for g in pairs[mine[:, ::-1]]})
        both = {self.model.body(body).name for body in sides[0] & sides[1]}
        now = next((name for name in both if not name.startswith("robot ")), None)  # the fingers touch each other too
        if now or not (self._last and self.hand.goal and self._has(self._last)):
            self._last = now
        return self._last

    def see(self, camera):
        """A picture from one of its cameras: wrist or base."""
        return self.eyes.take(camera)

    def set(self, targets):
        for key, value in targets.items():
            self.data.ctrl[self._ctrl[key]] = value

    # moves only send goals to the motors. play() runs them side by side and lets the time pass
    def play(self, *moves):
        moves, self._left = list(moves), 0.0  # a drive that was broken off is over
        while moves:
            self._steered = False
            moves = [move for move in moves if next(move, self) is not self]
            if not moves:
                break
            if not self._steered:
                self._steer(self._here)
            self.hand.step()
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
        """A move that ends early, once something is done."""
        for _ in move:
            if done():
                break
            yield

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
        self._above = posture == "high"  # from there it only pours, and a bite may stop it in the middle

    def _steer(self, goal, left=0.0):
        """One step of the base toward a pose, with speeds that change no faster than it can. `left` is how far it still has to go after that."""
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

    def _boxes(self):
        """What the base has to drive around, in the drawing: the furniture and the missing foundations."""
        side, more = self.plan["bench"], SHORE - ROOM
        boxes = [(PURIFIER[0] + STAND_X - 0.12, PURIFIER[0] + 0.17, PURIFIER[1] - 0.17, PURIFIER[1] + 0.17), (TABLE[0] - 0.17, TABLE[0] + 0.17, TABLE[1] - 0.31, TABLE[1] + 0.31),
                 (GRILL[0] - 0.2, GRILL[0] + 0.2, GRILL[1] - 0.2, GRILL[1] + 0.2), (HOOK_X + 0.16, TILE, HOOK_Y - 0.03, HOOK_Y + 0.03),
                 (BENCH_X - 0.19, BENCH_X + 0.19, *sorted((side * (BENCH_Y - 0.28), side * (BENCH_Y + 0.28)))), (BENCH_X - 0.07, BENCH_X + 0.12, *sorted((side * (HAMMER_Y - 0.04), side * (HAMMER_Y + 0.04))))]
        return boxes + [(x0 - more, x1 + more, y0 - more, y1 + more) for (x0, x1), (y0, y1) in map(self._hole, self.game.lost)]

    def _hole(self, tile):
        """A foundation in the drawing, as its range in x and its range in y."""
        return [sorted((0.0, side * TILE)) for side in corner(self.plan, tile)]

    def _shore(self, x, y, tiles=None):
        """How far a place of the drawing is from the closest foundation that is missing, or from the closest of these."""
        return min((math.dist((x, y), [max(low, min(high, v)) for v, (low, high) in zip((x, y), self._hole(tile))]) for tile in (self.game.lost if tiles is None else tiles)), default=math.inf)

    def _free(self, x, y):
        """Whether the base can stand at a place of the drawing."""
        return max(abs(x), abs(y)) < TILE - SHORE + 0.02 and self._shore(x, y) > SHORE - 0.02 and not any(crosses((x, y), (x, y), box, CLOSE) for box in self._boxes())

    def _way(self, a, b):
        """The shortest way between two points of the drawing."""
        boxes, edge, points = self._boxes(), TILE - SHORE + 0.005, [tuple(a), tuple(b)]
        for x0, x1, y0, y1 in boxes:
            points += [(x, y) for x in (x0 - ROOM - 0.04, x1 + ROOM + 0.04) for y in (y0 - ROOM - 0.04, y1 + ROOM + 0.04) if abs(x) <= edge and abs(y) <= edge]
        free = lambda p, q: not any(crosses(p, q, box, CLOSE if any(crosses(end, end, box, ROOM) for end in (a, b) if end in (p, q)) else ROOM) for box in boxes)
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
        """To a pose in the drawing. It turns on the way. Where it cannot stand, it does not go."""
        here, lost, way = self.base(), None, []
        turn, middle = wrap(turned(self.plan, heading) - here[2]), wrap(math.atan2(-here[1], -here[0]) - here[2])
        if abs(turn) > 2.4 and turn * middle < 0:  # what it holds swings over the middle of the raft, and not over the furniture at the edge
            turn -= math.copysign(2 * math.pi, turn)
        end = np.array([*at(self.plan, x, y), here[2] + turn])
        for _ in range(round(limit_s / CONTROL_S)):
            self._here = self.base()  # where it stays if somebody stops it now
            if lost != len(self.game.lost):  # a foundation has just sunk, so it looks for the way again
                lost = len(self.game.lost)
                if not self._free(x, y):
                    break
                way = [np.array(at(self.plan, *point)) for point in self._way(self.pose()[:2], (x, y))]
            self._left = max(math.dist(self._here[:2], way[0]) + sum(math.dist(p, q) for p, q in zip(way, way[1:])), 0.3 * abs(end[2] - self._here[2]))  # the hand does not reach out while the base still turns
            if self._left < 0.01 and abs(end[2] - self._here[2]) < 0.015:
                self._here = end
                break
            if len(way) > 1 and math.dist(self._here[:2], way[0]) < 0.08:
                way.pop(0)
            self._steer(np.array([*way[0], end[2]]), sum(math.dist(p, q) for p, q in zip(way, way[1:])))
            yield
        self._left = 0.0

    def _stand(self, point, heading, ahead):
        """Where the base has a point of the room this far in front of it, in the drawing."""
        x, y = drawn(self.plan, point[0] - ahead * math.cos(heading), point[1] - ahead * math.sin(heading))
        return x, y, self.plan["mirror"] * (heading - turned(self.plan, 0))

    def _toward(self, x, y, ahead):
        """The direction in which to reach for a place of the drawing: straight on, or at an angle where the base would stand too close to a missing foundation."""
        turns = [side * k * 0.05 for k in range(21) for side in (-1, 1)]
        return turned(self.plan, next((turn for turn in turns if self._shore(x - ahead * math.cos(turn), y - ahead * math.sin(turn)) > SHORE), 0.0))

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

    def _hold(self, name):
        """How the hand takes a thing: the posture of the arm, how far the hand points down, its roll, where its middle is, seen from the grip, and what the fingers do."""
        return HOLD[name.split()[0]]

    def _has(self, name):
        """Whether the handle of a thing is in the hand. After a blow it may have lost one side for a moment."""
        hand = self.data.site("robot tip")
        return math.dist(self.data.site(f"{name} grip").xpos, hand.xpos - hand.xmat.reshape(3, 3) @ self._hold(name)[3]) < 0.05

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

    def _shut(self, name, limit_s=1.2):
        """Closes the hand until it holds the thing."""
        self.hand.goal, firm = 1.0, 0
        for _ in range(round(limit_s / CONTROL_S)):
            firm = firm + 1 if self.hand.share == 1 and self.holding == name else 0
            if firm > 5:
                return
            yield

    def _take(self, name, lift, heading=None):
        """Drives to a thing, takes it, and moves it by `lift`. The base looks the same way as the hand, or to `heading`. Tries three times."""
        ready, down, roll, middle, grasp = self._hold(name)
        if self.hand.goal and self._has(name):  # it is still in the hand
            yield from self.play(self._shut(name))
            if self.holding == name:
                return
        yield from self._clear()
        for _ in range(3):
            point, turn = self._grip(name)
            if name == "potato":
                turn = self._lies(name, heading)
            axes = aim(turn, down, roll)
            point = point + axes @ middle
            stand = self._stand(point, turn if heading is None else heading, AHEAD[ready])
            lies = ready == "upright" and name != "potato" and self.data.site(f"{name} grip").xmat[8] < 0.9 or ready == "level" and point[2] < 0.13  # it has fallen over, or to the deck, where the fingers do not get around it
            if name in self.game.sunk or lies or not self._free(*stand[:2]):
                return
            self.hand.grasp, self.hand.goal = grasp, 0.0
            yield from self.play(self.drive(*stand),
                                 self._then(self._ready(ready), self._when_near(0.2, self.trace((point + axes @ BACK, axes, 0.7), (point, axes, 0.5)))))
            yield from self.play(self._shut(name))
            yield from self.play(self.trace((point + lift, axes, 0.5)))
            if self.holding == name:
                return
            self.hand.goal = 0.0
            yield from self.play(self.trace((point + lift + axes @ BACK, axes, 0.6)))

    def _clear(self, high=0.6):
        """Lifts a low hand above the tables before the base turns."""
        yield from self._out()
        point, axes = self.arm.hand(self.base())
        if point[2] < high - 0.1:
            yield from self.play(self.trace(((*point[:2], high), axes, 0.5)))

    def _out(self):
        """Draws the cup back first if it is in the hand and still under the spout, where the shark has stopped it."""
        if self.hand.goal and self._has("cup") and math.dist(self._body("cup")[0][:2], at(self.plan, PURIFIER[0] + STAND_X, PURIFIER[1])) < 0.1:
            point, axes = self.arm.hand(self.base())
            yield from self.play(self.trace((point + 0.02 * OVER - 0.16 * aim(turned(self.plan, 0))[:, 0], axes, 0.6)))

    def _bring(self, name, point, axes, before):
        """Leads a thing in the hand to a pose in the room, through a place `before` it."""
        held = self._held(name)
        yield from self.trace((*self._so(held, point + before, axes), 0.8), (*self._so(held, point, axes), 0.5))

    def _put(self, name, point, axes, before):
        """Drives to where a thing belongs, puts it there, lets go, and draws the hand back."""
        ready, hand, heading = self._hold(name)[0], self._so(self._held(name), point, axes)[0], math.atan2(axes[1, 0], axes[0, 0])
        yield from self._clear()
        yield from self.play(self.drive(*self._stand(hand, heading, AHEAD[ready])), self._then(self._ready(ready), self._when_near(0.1, self._bring(name, point, axes, before))))
        yield from self.wait(0.1)
        yield from self._let_go()

    def _let_go(self, back=1.0):
        self.hand.goal = 0.0
        yield from self.wait(0.5)
        point, axes = self.arm.hand(self.base())
        yield from self.play(self.trace((point + back * axes @ BACK, axes, 0.6)))

    # water
    def take_cup(self):
        yield from self._take("cup", 0.06 * OVER - 0.16 * aim(turned(self.plan, 0))[:, 0])  # out from under the spout

    def _cup(self, mouth, heading, tilt=0.0):
        """Where the hand has to be so that the middle of the mouth of the cup is at a point, and it leans this much to the front."""
        axes = aim(heading, tilt)
        return self._so(self._held("cup"), np.asarray(mouth) - CUP_H * axes[:, 2], axes)

    @needs("cup")
    def scoop(self):
        """Dips the cup into the sea with its mouth ahead, and lifts it out level."""
        yield from self._out()
        y, heading = 0.565, turned(self.plan, 0)
        sea = lambda z: np.array([*at(self.plan, 1.95, y), SEA + z])
        yield from self.play(self.drive(TILE - SHORE - 0.01, y, 0), self._ready("upright"))
        yield from self.play(self.trace((*self._cup(sea(0.08), heading, 0.3), 1.2), (*self._cup(sea(-0.03), heading, 0.7), 0.6)))
        yield from self.wait(0.3)
        yield from self.play(self.trace((*self._cup(sea(-0.025), heading), 0.5), (*self._cup(sea(0.15), heading), 0.8)))
        yield from self.play(self._ready("upright"))

    @needs("cup")
    def pour(self, where):
        """Rolls the cup over the basin of the purifier or the funnel of the canteen. Its lower lip stays over the middle."""
        yield from self._out()
        (x, y), rim = {"purifier": (PURIFIER, BASIN_Z), "canteen": ((TABLE[0], TABLE[1] + CANTEEN_Y), CANTEEN_Z)}[where]
        heading, target = self._toward(x, y, AHEAD["high"]), np.array([*at(self.plan, x, y), rim + 0.03])
        yield from self.play(self.drive(*self._stand(target, heading, AHEAD["high"])), self._ready("high"))
        place, turn = self._held("cup")

        def rolled(angle):
            axes = spin((math.cos(heading), math.sin(heading), 0), -math.radians(angle)) @ aim(heading, *self._hold("cup")[1:3])  # the thumb goes up, and the fingers go down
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

    @needs("cup")
    def set_cup(self):
        """Puts the cup under the spout of the purifier."""
        axes, point = aim(turned(self.plan, 0)), np.array([*at(self.plan, PURIFIER[0] + STAND_X, PURIFIER[1]), STAND_Z])
        yield from self._put("cup", point, axes, 0.02 * OVER - 0.13 * axes[:, 0])

    # armor
    def take_plate(self, number):
        yield from self._take(f"plate {number}", 0.12 * OVER)

    def lay_plate(self, tile):
        """Puts the plate in the hand where the armor of a foundation belongs."""
        name, ((x, y), sea) = self.holding, slot(self.plan, tile)
        if name in ("plate 1", "plate 2"):
            yield from self._put(name, np.array([*at(self.plan, x, y), PLATE[2]]), aim(turned(self.plan, sea)), 0.05 * OVER)

    def take_hammer(self):
        yield from self._take("hammer", 0.10 * OVER)

    def nail(self, tile):
        """Drives in both nails of the plate on a foundation, blow by blow. If it loses the hammer, it takes it again."""
        spot, sea = slot(self.plan, tile)
        number = min((1, 2), key=lambda n: math.dist(drawn(self.plan, *self.data.body(f"plate {n}").xpos[:2]), spot))
        nails = sorted((f"nail {number} {mark}" for mark in "ab"), key=lambda nail: math.dist(self.data.body(nail).xpos[:2], self.base()[:2]))
        for nail in (*nails, *nails):
            if self.data.joint(nail).qpos[0] < NAIL_IN:
                if not self._has("hammer"):
                    yield from self.take_hammer()
                yield from self._hit(nail, sea)

    @needs("hammer")
    def _hit(self, nail, sea):
        """Blows on one nail until it is in."""
        head, depth, heading = self.data.geom(f"{nail} head"), self.data.joint(nail), turned(self.plan, sea)
        x, y = drawn(self.plan, *head.xpos[:2])
        x, y = math.copysign(max(SHORE + 0.03, abs(x)), x), y - math.copysign(AHEAD["level"] + HAMMER_FACE[0] + 0.02, y)  # it stays away from a foundation that may be gone
        yield from self._clear(0.35)
        up, _ = self._swing(head.xpos, heading, np.array([*at(self.plan, x, y), heading]))
        near = math.dist(self.pose()[:2], (x, y)) < 0.6
        if not near:
            yield from self._clear()
        yield from self.play(self.drive(x, y, sea), self.arm.to(up, LIFT) if near else self._then(self._ready("level"), self._when_near(0.4, self.arm.to(up, LIFT))))
        self.blows[nail] = 0
        while depth.qpos[0] < NAIL_IN and self._has("hammer") and self.blows[nail] < 12:
            up, down = self._swing(head.xpos, heading, self.base())
            yield from self.play(self.arm.to(up, LIFT))
            start, over = depth.qpos[0], max(-0.05, min(0.05, -0.35 * self._bent("hammer")))
            yield from self.play(self.arm.swing(down, lambda: depth.qpos[0] > start + 0.0005 and depth.qvel[0] < 0.05, over))
            self.blows[nail] += 1

    def _swing(self, nail, heading, base):
        """The postures before and at the end of a blow on the head of a nail, for a base that stands there."""
        held, axes = self._held("hammer"), aim(heading, DIP)
        down = self.arm.solve(*self._so(held, nail + 0.003 * OVER - axes @ HAMMER_FACE, axes), base)
        return self.arm.wind_up(down, held[0] + held[1] @ HAMMER_FACE, FALL, 0.28), down

    @needs("hammer")
    def put_hammer(self):
        point = np.array([*at(self.plan, BENCH_X + 0.18, HAMMER_Y * self.plan["bench"]), 0.452])
        yield from self._put("hammer", point, aim(turned(self.plan, math.pi)), 0.08 * OVER)

    # food
    def take_hook(self):
        yield from self._take("hook", 0.12 * OVER)

    def _barrel(self):
        """Where the barrel is in the drawing."""
        return drawn(self.plan, *self.data.body("barrel").xpos[:2])

    @needs("hook")
    def catch_barrel(self):
        """Holds the prong behind the way of the barrel until it comes, lowers it there, and pulls by driving back. If the barrel gets away, it tries once more.

        The hand stays on one line between the table and the rest of the hook. If the barrel is already further down the current, the pole points there."""
        line, speed = -0.60, self.plan["barrel_speed"]

        def prong(x, y, z):
            axes = aim(turned(self.plan, -math.asin(line - y)), math.radians(8))
            return self._so(self._held("hook"), np.array([*at(self.plan, x, y), z]) - 1.0 * axes[:, 0], axes)

        near = lambda: self._barrel()[0] < TILE + BARREL_R + 0.05
        for _ in range(2):
            y = max(-0.95, min(line, self._barrel()[1] - 3 * speed))
            behind, soon = self._barrel()[0] + BARREL_R + 0.07 + 0.35 * (line - y), y + 2.2 * speed  # further out when it is turned, or one of its lips lands on the barrel
            yield from self.play(self.drive(0.80 + 0.4 * (line - y), line, 0), self._when_near(0.3, self.trace((*prong(behind, y, 0.46), 1.5))))
            while self._barrel()[1] > soon:
                yield from self.play(self.trace((*prong(behind, y, 0.46), 0.5)))  # again and again, because the long hook sinks a little in the hand
            if self._barrel()[1] < y - 0.15:  # it is past
                break
            yield from self.play(self.trace((*prong(behind, y, 0.17), 1.0)))
            yield from self.play(self._until(near, self.drive(0.40, line, 0)), self._until(near, self.trace((*prong(TILE + 2 * BARREL_R + 0.03, line, 0.17), 2.0))))
            yield from self.wait(0.3)
            place, R = self._body("hook")
            x, y = drawn(self.plan, *(place + R[:, 0])[:2])
            out, y = x + 0.07, max(-0.95, min(line, y))  # off the barrel first, and then up
            yield from self.play(self.trace((*prong(out, y, 0.17), 0.5)))
            yield from self.play(self.trace((*prong(out, y, 0.46), 0.8)))
            if near() or not self._has("hook"):
                break

    @needs("hook")
    def put_hook(self):
        point = np.array([*at(self.plan, HOOK_X, HOOK_Y), HOOK_Z + 0.002])
        yield from self._put("hook", point, aim(turned(self.plan, 0)), 0.10 * OVER)

    def _lies(self, name, heading):
        """The direction of the long side of a thing, the one that is closer to a heading. Not more than 35 degrees aside, because the arm would come over the canteen then."""
        way = self._body(name)[1][:, 0]
        off = wrap(math.atan2(way[1], way[0]) - heading) if math.hypot(*way[:2]) > 0.3 else 0.0
        return heading + max(-0.6, min(0.6, (off + math.pi / 2) % math.pi - math.pi / 2))

    @needs("potato")
    def _put_potato(self, x, y, z):
        """The palm points ahead, and nobody cares how the potato lies."""
        ready, down, roll, *_ = self._hold("potato")
        heading, point = self._toward(x, y, AHEAD[ready]), np.array([*at(self.plan, x, y), z + 0.029])
        axes = aim(heading, down, roll)
        yield from self._clear()
        yield from self.play(self.drive(*self._stand(point - axes @ self._held("potato")[0], heading, AHEAD[ready])), self._then(self._ready(ready), self._when_near(0.1, self._lower(point, axes))))
        yield from self.wait(0.1)
        yield from self._let_go()

    def _lower(self, point, axes):
        low = point - axes @ self._held("potato")[0]
        yield from self.trace((low + 0.06 * OVER, axes, 0.7), (low, axes, 0.4))

    def take_potato(self):
        x, y = drawn(self.plan, *self._grip("potato")[0][:2])
        yield from self._take("potato", 0.10 * OVER, self._toward(x, y, AHEAD["upright"]))

    def grill_potato(self):
        yield from self._put_potato(*GRILL, GRILL_Z)

    def lift_potato(self):
        yield from self.take_potato()

    def serve_potato(self):
        yield from self._put_potato(TABLE[0], TABLE[1] + DISH_Y, TABLE_Z + 0.008)

    # waiting, and getting out of trouble
    def let_go(self):
        """Opens the hand and lifts it, wherever it is."""
        yield from self._let_go(0.5)
        yield from self.play(self._ready("level"))

    def leave(self, tile):
        """Gets away from a foundation that may be gone soon, to one that is there, and to one with armor if there is a choice."""
        here, (x, y) = self.pose(), corner(self.plan, tile)
        beside = {name: corner(self.plan, name) for name in TILES if name not in self.game.lost and sum(a != b for a, b in zip(corner(self.plan, name), (x, y))) == 1}
        if beside and self._shore(*here[:2], [tile]) < SHORE:
            to = min(beside, key=lambda name: (name not in self.game.armoured, math.dist(here[:2], [0.5 * side for side in beside[name]])))
            yield from self._clear()
            yield from self.play(self.drive(*(0.5 * side for side in beside[to]), here[2]), self._ready("level"))
