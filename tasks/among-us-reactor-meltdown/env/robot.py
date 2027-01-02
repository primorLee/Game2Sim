"""The skills that all robots share. Each robot runs its own plan, and there is no channel between them."""

import math

from env.scene import BUTTONS, CREW, DOOR, FURNITURE, OTHERS, PLATE_Z, ROBOTS, ROOMS, SIDE, SWIPE, TASKS, WALL_Y, WALLS

RADIUS, TRACK, GEAR = 0.0508, 0.3407, 3.0
SPEED, TURN = 0.3, 1.0  # m/s and rad/s
BRAKE, SPIN_UP = 0.3, 1.5  # m/s^2 and rad/s^2
CONTROL_S = 0.02
STAND = 0.80  # from the wall to the middle of the base while the arm works
TIP = 0.43  # from the middle of the base to the finger tips while the arm is drawn in
FOLDED, OUT = 3.0, 0.0  # angles of the wrist
AHEAD, AT_HAND = dict(head_pan=0.0, head_tilt=-0.15), dict(head_pan=-1.57, head_tilt=-0.45)  # where the head looks: along the way, or at the hand
ROOM, POLITE = 1.0, 1.3  # robots keep this distance while they drive, and the two others keep more from the crew
DOOR_ROOM = 1.7  # the two others stay out of a door while the crew is this close to it
SEES = 6.0  # m
OBSTACLES = WALLS + [(x0, x1, y0, y1) for x0, y0, x1, y1, _ in FURNITURE.values()]  # from x, to x, from y, to y
MIDDLE, AWAY = sum(DOOR) / 2, 0.7  # the middle of a door, and how far in front of it a robot lines up


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def crosses(a, b, margin=0.0):
    """Whether the straight line between two points meets an inner wall, made larger by a margin."""
    for low, high, bottom, top in WALLS:
        first, last, meets = 0.0, 1.0, True
        for start, end, least, most in ((a[0], b[0], low - margin, high + margin), (a[1], b[1], bottom - margin, top + margin)):
            step = end - start
            if abs(step) < 1e-9:
                meets = meets and least < start < most
                continue
            one, two = sorted(((least - start) / step, (most - start) / step))
            first, last = max(first, one), min(last, two)
        if meets and first < last:
            return True
    return False


def area(point):
    """The hall or the room that a point is in."""
    x, y = point[:2]
    return "left" if x < ROOMS[0] else "right" if x > ROOMS[1] else "upper" if y > 0 else "lower"


def through(start, end):
    """The two points in front of and behind the door between a hall and a room."""
    hall, room = (start, end) if start in ("left", "right") else (end, start)
    x, out = (ROOMS[0], -1) if hall == "left" else (ROOMS[1], 1)
    points = [(x + out * AWAY, SIDE[room] * MIDDLE), (x - out * AWAY, SIDE[room] * MIDDLE)]
    return points if start == hall else points[::-1]


def length(points):
    return sum(math.dist(p, q) for p, q in zip(points, points[1:]))


def way(a, b):
    """The shortest way through the doors, as a list of points that ends at b."""
    start, end = area(a), area(b)
    halls, rooms = ("left", "right"), ("upper", "lower")
    if start == end:
        return [b]
    if (start in halls) != (end in halls):
        chains = [(start, end), *((start, room, hall, end) for room in rooms for hall in halls if start in halls and hall != start and room != end),
                  *((start, hall, room, end) for room in rooms for hall in halls if start in rooms and hall != end and room != start)]
    else:
        chains = [(start, middle, end) for middle in (rooms if start in halls else halls)]
    ways = [[a, *(point for one, two in zip(chain, chain[1:]) for point in through(one, two)), b] for chain in chains]
    points = min(ways, key=length)[1:]
    while len(points) > 1 and not crosses(a, points[1], 0.35):  # it cuts the corner where there is room
        points.pop(0)
    return points


class Robot:
    def __init__(self, name, model, data, plan, game):
        self.name, self.data, self.plan, self.game = name, data, plan, game
        self.all, self.eyes = {}, None  # every robot by its name, and the cameras, both filled in by the trial
        self.crew, self.impostor = CREW, name == plan["impostor"]  # only the others know who the impostor is
        self.rests_until = 0.0  # the impostor leaves everybody alone until then
        self.goal = None  # where one of the two others is going, so that they do not choose the same place
        self.working = False  # the arm is out, so it finishes this first
        self._at = model.jnt_qposadr[model.body_jntadr[model.body(f"{name} base_link").id]]
        self._ctrl = {key: model.actuator(f"{name} {key}").id for key in ("left_wheel_vel", "right_wheel_vel", "lift", "arm", "wrist_yaw", "gripper", "head_pan", "head_tilt")}
        self._joint = {key: model.joint(key).qposadr[0] for key in ("card", "breaker", "garbage")}
        self._v = self._w = 0.0
        self.set(lift=0.9, arm=0.0, wrist_yaw=FOLDED, gripper=-0.02, **AHEAD)

    # what it knows about itself and sees around it
    @property
    def partner(self):
        return self.all[{"red": "blue", "blue": "red"}.get(self.name, self.name)]

    def pose(self):
        x, y, _, w, i, j, k = self.data.qpos[self._at:self._at + 7]
        return float(x), float(y), math.atan2(2 * (w * k + i * j), 1 - 2 * (j * j + k * k))

    def far(self, point):
        return math.dist(self.pose()[:2], point)

    def area(self):
        return area(self.pose())

    def sees(self, other):
        a, b = self.pose()[:2], other.pose()[:2]
        return math.dist(a, b) < SEES and not crosses(a, b)

    def see(self, camera):
        """A picture from one of its cameras: head, wrist, or navigation."""
        return self.eyes.take(self.name, camera)

    def spot(self, x, wall):
        """Where to stand so that the arm, which points to the right of the base, reaches this place on the wall."""
        return x, SIDE[wall] * (WALL_Y - STAND)

    # what it does
    def set(self, **targets):
        for key, value in targets.items():
            self.data.ctrl[self._ctrl[key]] = value

    def reach(self, gap):
        """Brings the finger tips to this distance from the wall."""
        y = abs(self.pose()[1])
        self.set(arm=max(0.0, min(0.52, WALL_Y - gap - y - TIP)))

    def _move(self, v, w):
        """Speeds change no faster than the robot can."""
        self._v += max(-BRAKE * CONTROL_S, min(BRAKE * CONTROL_S, v - self._v))
        self._w += max(-SPIN_UP * CONTROL_S, min(SPIN_UP * CONTROL_S, w - self._w))
        for side, sign in (("left", -1), ("right", 1)):
            self.set(**{f"{side}_wheel_vel": GEAR * (self._v + sign * self._w * TRACK / 2) / RADIUS})

    def moving(self):
        return abs(self._v) > 0.01 or abs(self._w) > 0.05

    def stop(self):
        self._move(0, 0)

    def wait(self, seconds):
        for _ in range(round(seconds / CONTROL_S)):
            self._move(0, 0)
            yield

    def turn_to(self, heading, limit_s=12):
        for _ in range(round(limit_s / CONTROL_S)):
            error = wrap(heading - self.pose()[2])
            if abs(error) < 0.015 and abs(self._w) < 0.05:
                break
            self._move(0, math.copysign(min(TURN, math.sqrt(2 * 0.8 * SPIN_UP * abs(error)), 3 * abs(error) + 0.05), error))
            yield
        yield from self.wait(0.1)

    def _steer(self, point, last, ignore=None):
        """One step toward a point. Other robots push the course aside, a little more to the right, so that two robots pass each other."""
        x, y, heading = self.pose()
        dx, dy = point[0] - x, point[1] - y
        left = math.hypot(dx, dy)
        gx, gy, slow = dx / max(left, 1e-6), dy / max(left, 1e-6), 1.0
        if left > 0.3:
            for other in self.all.values():
                if other is self or other is ignore:
                    continue
                ox, oy, _ = other.pose()
                ax, ay = x - ox, y - oy
                near = math.hypot(ax, ay)
                room = POLITE if other.name in CREW and self.name not in CREW else ROOM
                if near < room and (ax * dx + ay * dy) < 0:  # it is ahead
                    push = 1.6 * (room - near) / room
                    ax, ay = ax / near, ay / near
                    across = ax * dy - ay * dx  # it passes on the side where its own way leads, and on the right if that is straight ahead
                    side = 1 if across > -0.3 * left else -1
                    gx, gy = gx + push * (ax - 1.2 * side * ay), gy + push * (ay + 1.2 * side * ax)
                    if near < 0.5:
                        slow = 0.3
            edge = WALL_Y - 0.45
            if abs(y) > edge:
                gy -= math.copysign(1.5 * (abs(y) - edge) / 0.2, y)
            for low, high, bottom, top in OBSTACLES:
                ax, ay = x - max(low, min(high, x)), y - max(bottom, min(top, y))
                near = math.hypot(ax, ay)
                if 1e-6 < near < 0.45:
                    gx, gy = gx + 4 * (0.45 - near) * ax / near, gy + 4 * (0.45 - near) * ay / near
        error = wrap(math.atan2(gy, gx) - heading)
        if last and left < 0.12:
            ahead = dx * math.cos(heading) + dy * math.sin(heading)
            self._move(math.copysign(min(SPEED, math.sqrt(2 * 0.7 * BRAKE * abs(ahead))), ahead), 0)
            return abs(ahead) < 0.008
        top = math.sqrt(2 * 0.7 * BRAKE * left) if last else SPEED
        v = 0.0 if abs(error) > 0.7 else slow * min(SPEED, top) * math.cos(error)
        self._move(v, max(-TURN, min(TURN, 2.5 * error)))
        return not last and left < 0.25

    def step_to(self, point, ignore=None):
        """One step on the way to a point that may move."""
        points = way(self.pose()[:2], point)
        self._steer(points[0], len(points) == 1, ignore)

    def follow(self, other, gap, ignore=None):
        """Stays this far behind another robot until the caller stops it, and gets out of the way if somebody blocks it. It does not walk up to its partner while that one works."""
        trail = []
        while True:
            if self.far(other.pose()[:2]) < gap or (other.working and other is self.partner):
                trail.clear()
                self.stop()
            else:
                trail = [*trail[-round(4 / CONTROL_S):], self.pose()]
                if len(trail) > 4 / CONTROL_S and math.dist(trail[0][:2], trail[-1][:2]) < 0.08 and abs(wrap(trail[0][2] - trail[-1][2])) < 0.5:
                    yield from self.make_room()
                    trail.clear()
                self.step_to(other.pose()[:2], ignore)
            yield

    def _let_crew_through(self):
        """The two others leave a door and stand aside while the crew is at it."""
        if self.name in CREW:
            return False
        here = self.pose()
        side = math.copysign(1, here[1])
        door = (min(ROOMS, key=lambda x: abs(x - here[0])), side * MIDDLE)
        near = [self.all[name] for name in CREW if self.all[name].far(door) < DOOR_ROOM and not self.all[name].working]
        if not near or self.far(door) > 2.0:
            return False
        out = here[0] - door[0]
        if abs(out) < 0.7:  # it stands in the door, so it leaves on the side where the crew is not
            out = door[0] - min(near, key=lambda robot: robot.far(door)).pose()[0]
        x = door[0] + math.copysign(1.4 if self.name == list(OTHERS)[0] else 2.2, out)  # each of the two has a place of its own
        aside = (x, side * (0.5 if ROOMS[0] < x < ROOMS[1] else 2.1))  # along the wall between the rooms, or in the corner of a hall
        if self.far(aside) > 0.25:
            self.step_to(aside)
        else:
            self.stop()
        return True

    def drive_to(self, point, limit_s=60, taken=lambda: False):
        """Drives through the doors and around the other robots. Stops early if the place is taken."""
        trail, patience = [], 6 if self.name in CREW else 3  # s. The two others give way first
        for step in range(round(limit_s / CONTROL_S)):
            if step % round(1 / CONTROL_S) == 0:
                trail.append(self.pose())
                before, now = trail[-1 - patience] if len(trail) > patience else None, trail[-1]
                if before and math.dist(before[:2], now[:2]) < 0.04 * patience and abs(wrap(before[2] - now[2])) < 0.5 and self.far(point) > 0.3:
                    if self.name not in CREW:
                        return  # it goes somewhere else
                    yield from self.make_room()
                    trail.clear()
            if step % 10 == 0:  # other robots may have pushed it aside, so it looks for the way again
                points = way(self.pose()[:2], point)
            if self._let_crew_through():
                trail.clear()
            elif self._steer(points[0], len(points) == 1) and len(points) == 1:
                break
            if taken():
                yield from self.wait(0.5)
                return
            yield
        yield from self.wait(0.2)

    def make_room(self):
        """Two robots block each other, so it drives away from the closest one for a moment. Every robot does it for a different time."""
        x, y, _ = self.pose()
        other = min((robot for robot in self.all.values() if robot is not self), key=lambda robot: robot.far((x, y)))
        ox, oy, _ = other.pose()
        near = max(0.1, math.hypot(x - ox, y - oy))
        for _ in range(round((1.5 + 0.8 * list(ROBOTS).index(self.name)) / CONTROL_S)):
            self._steer((x + 1.5 * (x - ox) / near, y + 1.5 * (y - oy) / near), False)
            yield

    def face_wall(self, x, wall):
        """Drives along the middle of the room to its place at the wall, and unfolds the wrist there."""
        if self.area() == wall and abs(self.pose()[0] - x) > 0.5:
            yield from self.drive_to((x, SIDE[wall] * 1.3))
        yield from self.drive_to(self.spot(x, wall))
        heading = math.pi if SIDE[wall] > 0 else 0.0
        yield from self.turn_to(heading)
        off = (x - self.pose()[0]) * math.cos(heading)
        if abs(off) > 0.008:  # it faces along the wall now, so it can correct its place
            yield from self.creep(off, 0.05)
        self.working = True
        self.set(wrist_yaw=OUT, **AT_HAND)
        yield from self.wait(1.6)

    def draw_in(self):
        self.set(arm=0.0)
        yield from self.wait(1.2)
        self.set(wrist_yaw=FOLDED, **AHEAD)
        self.working = False

    def creep(self, distance, speed):
        """Drives straight at a steady speed, with the arm out."""
        x, y, heading = self.pose()
        for _ in range(round(20 / CONTROL_S)):
            now = self.pose()
            done = (now[0] - x) * math.cos(heading) + (now[1] - y) * math.sin(heading)
            if (distance - done) * math.copysign(1, distance) < 0.004:
                break
            self._move(math.copysign(speed, distance), 2.0 * wrap(heading - now[2]))
            yield
        yield from self.wait(0.3)

    # the work
    def hold_scanner(self, wall):
        """Presses the hand scanner and keeps it pressed. If somebody stands there already, it waits behind."""
        spot = self.spot(self.plan["scanners"][wall], wall)
        taken = lambda: self.far(spot) < 1.3 and any(other.far(spot) < 0.35 for other in self.all.values() if other is not self)
        yield from self.drive_to(spot, taken=taken)
        if self.far(spot) > 0.2:
            return
        yield from self.face_wall(self.plan["scanners"][wall], wall)
        self.set(lift=PLATE_Z - 0.1)
        self.reach(-0.06)
        yield from self.wait(1.0)

    def swipe_card(self, speed=0.12):
        x, wall = self.plan["stations"]["card"], TASKS["card"]
        ahead = -SIDE[wall]
        yield from self.face_wall(x - ahead * (SWIPE / 2 + 0.07), wall)
        self.set(lift=0.9)
        yield from self.wait(0.5)
        self.reach(0.03)
        yield from self.wait(1.8)
        yield from self.creep(SWIPE + 0.06, speed)
        yield from self.draw_in()

    def press_buttons(self, order=(1, 2, 3)):
        yield from self.face_wall(self.plan["stations"]["buttons"], TASKS["buttons"])
        for number in order:
            self.set(lift=BUTTONS[number - 1] - 0.1)
            yield from self.wait(1.3)
            self.reach(-0.03)
            yield from self.wait(1.6)
            self.reach(0.14)
            yield from self.wait(0.7)
        yield from self.draw_in()

    def pull_lever(self, name, hold_s=0.0):
        """Puts the fingers on the lever from above and follows its arc down, so that they do not jam."""
        yield from self.face_wall(self.plan["stations"][name], TASKS[name])
        on = 0.14  # m from the hinge to the finger tips
        self.set(lift=1.06)
        yield from self.wait(1.2)
        self.reach(0.02 + on)
        yield from self.wait(1.6)
        steps = round(2.5 / CONTROL_S)
        for step in range(steps):
            angle = math.radians(68) * (step + 1) / steps
            self.set(lift=1.05 - 0.1 - 0.02 - on * math.sin(angle))
            self.reach(0.02 + on * math.cos(angle))
            self._move(0, 0)
            yield
        yield from self.wait(0.6 + hold_s)
        self.reach(0.3)
        yield from self.wait(0.8)
        yield from self.draw_in()

    def do(self, task):
        """One task of the crew."""
        return {"card": self.swipe_card, "buttons": self.press_buttons, "breaker": lambda: self.pull_lever("breaker"), "garbage": lambda: self.pull_lever("garbage", 3.5)}[task]()
