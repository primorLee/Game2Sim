"""Edges inferred from substep poses, speeds and contact forces. No action labels."""

from math import atan2, degrees, dist, hypot

from env.detect import Held
from env.fixtures import BAGS, DECK_Z, HEIGHT, LENGTH, TABLE_Z, WIDTH
from env.layout import BAY_X, DECK_HALF, HALF, LENGTH_BANK, door_box, in_plan, walls
from env.security import observers, patrol


def settled(p, v, support, touched, van_y, speed):
    x, y, z, w, a, b, c = p
    xx, xy = abs(1 - 2 * (b * b + c * c)), abs(2 * (a * b - w * c))
    yx, yy = abs(2 * (a * b + w * c)), abs(1 - 2 * (a * a + c * c))
    width_x = (xx * LENGTH + xy * WIDTH) / 2
    width_y = (yx * LENGTH + yy * WIDTH) / 2
    return (
        not touched
        and support > 4
        and width_x <= x <= BAY_X - width_x
        and abs(y - van_y) + width_y <= DECK_HALF
        and abs(z - DECK_Z) <= 0.006
        and a * a + b * b < 0.001
        and hypot(*v[:3]) < speed
        and hypot(*v[3:]) < 0.18
    )


def in_laser(laser, p, length, width=None, c=1.0, s=0.0):
    """Separating axes of the upright rectangular load or chassis and the beam segment.

    length and width are the two half extents. The last two inputs are cos and
    sin of measured yaw. Height is projected on the whole optical curtain.
    """
    width = length if width is None else width
    x, y0, y1 = laser
    dx, dy = p[0] - x, p[1] - (y0 + y1) / 2
    half = (y1 - y0) / 2
    return (
        abs(dx) <= length * abs(c) + width * abs(s)
        and abs(dx * c + dy * s) <= length + half * abs(s)
        and abs(dy * c - dx * s) <= width + half * abs(c)
    )


class Detectors:
    def __init__(self, layout, game):
        self.l, self.game = layout, game
        n = game.number
        self.static = tuple(b for _, b in walls(layout) if b[2] < 1.6)
        self.dwell = Held(n["detect_dwell_s"])
        self.block = Held(n["guard_block_s"])
        self.latch = Held(0.075)
        self.escape = Held(n["escape_hold_s"])
        self.deliveries = [Held(n["bag_settle_s"]) for _ in BAGS]
        self.release = [None] * len(BAGS)
        self.was_held = [False] * len(BAGS)
        self.carried = set()
        self.hand_on_lever = False
        self.angle = -45.0
        self.seen = (False, False)
        self.last_xy = layout["spawn"][:2]
        self.laser = Held()

    def step(self, w):
        g, n, dt = self.game, self.game.number, w.dt
        g.tick(dt)
        if g.over:
            return True
        q = w.watch
        xy = (float(w.base[0]), float(w.base[1]))
        speed = dist(self.last_xy, xy) / dt
        self.last_xy = xy
        door = door_box(self.l, self.l["mirror"] * q[3])
        boxes = (*self.static, door)
        if not (0 <= xy[0] <= LENGTH_BANK and abs(xy[1]) <= HALF) or any(in_plan(*xy, b) for b in boxes):
            g.happen("through_a_wall", body="ridgeback")

        error = dist(q[:2], patrol(self.l, g.seconds)[:2])
        if self.block.step(dt, w.bump > 10 or error > n["guard_error_m"]) == "began":
            g.happen("guard_blocked", force_n=round(w.bump, 2), deviation_m=round(error, 4))
        qz, qw = float(w.base[5]), float(w.base[6])
        gate = self.l["laser"]
        crossed = in_laser(gate, xy, 0.46625, 0.39658, 1 - 2 * qz * qz, 2 * qz * qw)
        if not crossed:
            for p in w.poses[:5]:
                if abs(p[0] - gate[0]) < 0.25 and in_laser(
                    gate, p, LENGTH / 2, WIDTH / 2, 1 - 2 * p[6] * p[6], 2 * p[6] * p[3]
                ):
                    crossed = True
                    break
        if self.laser.step(dt, crossed) == "began":
            g.happen("laser_alarm")
        self.seen = observers(self.l, xy, q[:3], q[4], boxes, q[-1])
        noticed = self.dwell.step(dt, any(self.seen))
        g.meter = self.dwell.fraction
        if noticed == "began":
            g.happen("alarm_triggered", guard=bool(self.seen[0]), cctv=bool(self.seen[1]))
        if g.over:
            return True

        self.angle = degrees(2 * atan2(w.poses[5, 4], w.poses[5, 3]))
        self.hand_on_lever |= bool(max(w.forces[5]) > 0.5)
        if self.latch.step(dt, self.hand_on_lever and self.angle >= n["lever_latch_deg"]) == "began":
            g.happen("vault_opened", angle_deg=round(self.angle, 3))

        for i, name in enumerate(BAGS):
            p, v, f = w.poses[i], w.vel[i], w.forces[i]
            if not (0 <= p[0] <= LENGTH_BANK and abs(p[1]) <= HALF and -0.03 < p[2] < 3.8 - HEIGHT) or any(
                b[2] <= p[2] + HEIGHT / 2 <= b[5] and in_plan(p[0], p[1], b) for b in boxes
            ):
                g.happen("through_a_wall", body=name)
            touch = max(f) > 0.05
            if min(f) > 1.0 and p[2] > TABLE_Z + 0.025 and name not in self.carried:
                self.carried.add(name)
                g.tell("lifted", bag=name, pad_n=[round(float(n), 2) for n in f])
            if not touch and self.was_held[i] and hypot(*v[:3]) > n["throw_speed_m_s"]:
                g.happen("thrown_bag", bag=name, speed=round(hypot(*v[:3]), 4))
            self.was_held[i] = touch
            if touch or hypot(*w.net[i]) > 1:
                self.release[i] = None
            elif self.release[i] is None:
                self.release[i] = tuple(p[:3])
            elif dist(self.release[i], p[:3]) > n["flight_m"]:
                g.happen("thrown_bag", bag=name, free_m=round(dist(self.release[i], p[:3]), 4))
            if name not in self.carried or name in g.secured:
                continue
            at_rest = settled(p, v, w.net[i, 2], touch, self.l["van_y"], n["rest_m_s"])
            if self.deliveries[i].step(dt, at_rest) == "began":
                g.happen("bag_secured", bag=name, speed_m_s=round(hypot(*v[:3]), 4))
        stopped = dist(xy, self.l["escape"]) <= 0.30 and speed < n["rest_m_s"]
        if self.escape.step(dt, stopped and g.secured == g.bags) == "began":
            g.happen("escaped")
        return g.over
