"""Cooperative temple run. All travel is holonomic, facing world +x."""
from heapq import heappop, heappush
from math import cos, hypot, radians, sin

from env.controls import Controller


NAMES = ("jaco_fire", "jaco_water")
HIGH = 1.040
# Reserve room for longitudinal docking correction below the 0.552 m limit.
REACH = 0.540
BOTH = (0, 1)


def grip(mode):
    gap = {"open": 0.08, "gem": 0.0484, "lever": 0.040}[mode]
    return {"action": "grip", "gap": gap}


def tool(z, reach=REACH):
    return {"action": "tool", "z": z, "reach": reach}


def box(x, y, dx, dy):
    return x - dx, x + dx, y - dy, y + dy


def intersects(p, q, rect):
    """Clip the whole drive segment to a closed axis-aligned rectangle."""
    lo, hi = 0.0, 1.0
    for start, end, low, high in ((p[0], q[0], *rect[:2]),
                                  (p[1], q[1], *rect[2:])):
        d = end - start
        if abs(d) < 1e-10:
            if not low <= start <= high:
                return False
        else:
            a, b = (low - start) / d, (high - start) / d
            lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
            if lo > hi:
                return False
    return True


def obstacles(survey, i):
    """Configuration-space obstacles. The elevated hand extends east of the base."""
    doors = survey["doors"]
    walls = []
    # Treat the entire bypass as a wall. The sump also projects into both rooms.
    for name in ("entry", "gate_a", "gate_b", "vault", "gate_c"):
        x, y, w = doors[name]
        walls.extend([(x - .145, x + .145, -5, y - w / 2),
                      (x - .145, x + .145, y + w / 2, 5)])
    for x, y, w in survey["wings"]:
        walls.extend([(doors["gate_b"][0], x - w / 2, y - .145, y + .145),
                      (x + w / 2, doors["vault"][0], y - .145, y + .145)])
    for left, right, bottom, top in walls:
        yield left - .71, right + .30, bottom - .30, top + .30

    wrong = ("water", "lava")[i]
    for name, (left, right, bottom, top) in survey["pools"].items():
        if name == "goo_pool":
            # Include the stone curbs on both long edges.
            yield left - .71, right + .31, bottom - .46, top + .46
        elif name.startswith(wrong):
            yield left - .31, right + .31, bottom - .31, top + .31
    for name, (x, y) in survey["stations"].items():
        if "_gem_" in name or "_basin_" in name:
            radius = (.205 if "_gem_" in name else .210) + .29
            yield box(x, y, radius, radius)


def route(start, goal, blocks):
    """Usually a single drive. Detour around padded corners if the line clips one."""
    def free(p, q):
        return not any(intersects(p, q, r) for r in blocks)

    def inside(p):
        return .28 <= p[0] <= 24.8 - .69 and abs(p[1]) <= 4.50

    if not inside(goal):
        return None
    if free(start, goal):
        return [goal]
    # Only local detours are needed between successive doorway/station targets.
    corners = [goal]
    for left, right, bottom, top in blocks:
        for x in (left - .025, right + .025):
            for y in (bottom - .025, top + .025):
                p = (x, y)
                if (inside(p) and min(start[0], goal[0]) - 2 < x < max(start[0], goal[0]) + 2
                        and free(p, p)):
                    corners.append(p)
    queue = [(0.0, start, [])]
    seen = set()
    while queue:
        cost, p, path = heappop(queue)
        if p in seen:
            continue
        if p == goal:
            return path
        seen.add(p)
        for q in corners:
            if q not in seen and free(p, q):
                # Penalize an extra stop as well as the distance traveled.
                heappush(queue, (cost + hypot(q[0]-p[0], q[1]-p[1]) + .25,
                                 q, path + [q]))
    return None


class StopRun(Exception):
    """The controller has ended the run, or a drive could not safely continue."""


class Team:
    def __init__(self, env):
        self.ctrl = Controller(env, render=False)
        self.obs = self.ctrl.observe()
        s = env.survey
        self.doors, self.st, self.wings = s["doors"], s["stations"], s["wings"]
        self.holder = int(s["holder"])
        # Use measured lip signs even when the entry arrangement is mirrored.
        self.sign = [1 if y > 0 else -1 for _, y, _ in self.wings]
        self.static = [list(obstacles(s, i)) for i in BOTH]
        self.crate = self.st["stone_crate"]

    def pos(self, i):
        q = self.obs["robots"][NAMES[i]]["q"]
        return float(q[0]), float(q[1])

    def call(self, actions, budget=12.0):
        if self.obs["hud"]["ended"]:
            raise StopRun
        self.obs = self.ctrl.call({NAMES[i]: a for i, a in actions.items()},
                                  budget_s=budget)
        if self.obs["hud"]["ended"]:
            raise StopRun

    def together(self, action):
        self.call({i: dict(action) for i in BOTH})

    def wait(self, seconds):
        self.together({"action": "hold", "seconds": seconds})

    def drive(self, goals):
        # Refresh actual base positions after every call. Retry a short drive
        # once if the budget expired, but never skip a missed waypoint.
        for _ in range(2):
            self.call({i: {"action": "drive", "x": x, "y": y, "yaw": 0.0}
                       for i, (x, y) in goals.items()})
            if all(hypot(self.pos(i)[0]-x, self.pos(i)[1]-y) < .025
                   for i, (x, y) in goals.items()):
                return
        raise StopRun

    def path(self, i, goal, solo):
        blocks = self.static[i] + [box(*self.crate, .50, .50)]
        if solo:
            blocks.append(box(*self.pos(1-i), 1.00, .74))
        return route(self.pos(i), tuple(goal), blocks)

    def solo(self, i, goal):
        path = self.path(i, goal, True)
        if path is None:
            raise StopRun
        for p in path:
            self.drive({i: p})

    def pair(self, goals):
        # Prove separation for arbitrary relative speeds, including a stopped
        # partner. Fall back to sequential moves in a shared corridor.
        paths = [self.path(i, goals[i], False) for i in BOTH]
        if not all(paths):
            raise StopRun
        while any(paths):
            starts = [self.pos(i) for i in BOTH]
            ends = [paths[i][0] if paths[i] else starts[i] for i in BOTH]
            separated = any(
                max(starts[i][axis], ends[i][axis]) + gap <
                min(starts[1-i][axis], ends[1-i][axis])
                for i in BOTH for axis, gap in ((0, 1.00), (1, .74)))
            if not separated:
                for i in BOTH:
                    if self.path(i, goals[i], True):
                        self.solo(i, goals[i])
                        self.solo(1-i, goals[1-i])
                        return
                raise StopRun
            self.drive({i: paths[i].pop(0) for i in BOTH if paths[i]})

    def dock(self, i, kind, number):
        color = ("red", "blue")[i]
        x, y = self.st[f"{color}_{kind}_{number}"]
        return x - REACH, y

    def stations(self, kind, number):
        self.pair([self.dock(i, kind, number) for i in BOTH])

    def pick(self, number):
        # Each grip stays loaded until release. Separate vertical movement
        # from driving and allow continuous contact at full lift.
        self.wait(.14)
        # Remove residual longitudinal error at the millimetre-scale waist.
        reach = [max(.53, min(.551, REACH + self.dock(i, "gem", number)[0]
                              - self.pos(i)[0])) for i in BOTH]
        self.call({i: tool(.863, reach[i]) for i in BOTH})
        self.wait(.15)
        self.together(grip("gem"))
        self.wait(.28)
        self.call({i: tool(HIGH, reach[i]) for i in BOTH})
        self.wait(.43)

    def place(self):
        self.wait(.14)
        self.together(tool(.795))  # Nominal foot 12 mm above the bed.
        self.wait(.16)
        self.together(grip("open"))
        self.wait(.50)
        self.together(tool(HIGH))

    def handover(self):
        h, lead = self.holder, 1 - self.holder
        a, b = self.st["hold_button_a"], self.st["hold_button_b"]
        x, y, _ = self.doors["gate_a"]
        # Keep the hand clear of the entry jamb during lateral travel.
        self.solo(h, (self.pos(h)[0], a[1]))
        self.solo(h, a)
        self.wait(1.25)
        self.solo(lead, (x - 1.00, y))
        self.solo(lead, (x + .72, y))
        self.solo(lead, b)
        self.wait(.80)
        self.solo(h, (x - 1.00, y))
        self.solo(h, (x + .72, y))
        # Both chassis and hands are now east of the closing slab. Clear
        # the second plate first if the destinations are transposed.
        targets = [self.dock(i, "basin", 1) for i in BOTH]
        if (targets[h][1] - targets[lead][1]) * (y - b[1]) > 0:
            self.pair(targets)
        else:
            self.solo(lead, targets[lead])
            self.solo(h, targets[h])

    def milestone_count(self):
        state = self.obs["hud"].get("milestones")
        if isinstance(state, (int, float)):
            return state
        if isinstance(state, dict):
            state = list(state.values())
        if isinstance(state, (tuple, list)) and state and all(isinstance(v, bool) for v in state):
            return sum(state)
        return None

    def lever(self):
        lx, ly = self.st["temple_lever"]
        i = min(BOTH, key=lambda j: abs(self.pos(j)[1] - ly))
        # Move closer so the far end of the roller arc stays in reach.
        # With 25 mm docking error, dx is 0.570..0.620 m and the
        # requested roller reach spans 0.428..0.537 m.
        base = lx - .595
        above, retract = 1.080, .370
        self.call({i: grip("lever")})
        self.call({i: tool(above, retract)})
        self.solo(i, (base, ly))
        dx = lx - self.pos(i)[0]
        # Follow the top of the roller with the closed fingers. Finish
        # below the latch, then withdraw west before moving upward.
        before = self.milestone_count()
        for offset in (.047, .025):
            self.call({i: tool(above, dx - .100)}, budget=2.0)
            for degrees in (-45, -30, -15, 0, 15, 30, 45, 54):
                a = radians(degrees)
                z = .915 - .142 * sin(a) + offset
                self.call({i: tool(z, dx - .142 * cos(a))}, budget=1.6)
            self.call({i: tool(.764, dx - .100)}, budget=1.6)
            self.wait(.40)
            self.call({i: tool(.764, retract)}, budget=2.0)
            self.call({i: tool(above, retract)}, budget=2.0)
            # Retry with the grasp center closer to the surface only
            # when the HUD reports no new milestone after the sweep.
            if before is None or self.milestone_count() != before:
                break
        self.solo(i, (base - .43, ly))
        self.call({i: grip("open")})
        self.call({i: tool(HIGH)})
        self.wait(.60)

    def lanes(self, door, offset):
        x, y, width = self.doors[door]
        spread = min(.52, width / 2 - .39)
        return [(x + offset, y + s*spread) for s in self.sign]

    def throat(self, number=None, outside=None):
        points = []
        for i, (x, y, _) in enumerate(self.wings):
            # Center the combined base and projected hand in the opening.
            if number is not None:
                line = self.dock(i, "gem", number)[1]
            elif outside is not None:
                line = outside[i][1]
            else:
                line = self.sign[i] * min(abs(y) - .55,
                                          abs(self.dock(i, "basin", 2)[1]))
            points.append((x - .22, line))
        self.pair(points)

    def wing_pick(self, number):
        self.throat(number)
        self.stations("gem", number)
        self.pick(number)
        self.throat(number)

    def ballast(self):
        cx, cy = self.crate
        px, py = self.st["plate_c"]
        i = min(BOTH, key=lambda j: abs(self.pos(j)[1] - cy))
        self.solo(i, (cx - .60, cy))
        self.wait(.15)
        # Straight bumper contact only. Leave the last few cm to a
        # short drive so the box doesn't coast off the scale.
        target = px - .215 - .25
        for x in (target - .105, target - .008):
            self.drive({i: (x, py)})
        self.wait(.50)
        self.drive({i: (target - .40, py)})
        self.crate = (px, py)
        self.wait(1.10)

    def run(self):
        self.together(grip("open"))
        self.together(tool(HIGH))
        self.stations("gem", 1)
        self.pick(1)
        self.handover()
        self.place()
        self.lever()

        self.pair(self.lanes("gate_b", -1.16))
        self.throat(outside=self.lanes("gate_b", 0))
        self.wing_pick(2)
        self.throat()
        self.stations("basin", 2)
        self.place()
        self.throat()
        self.wing_pick(3)

        self.throat(outside=self.lanes("vault", 0))
        self.pair(self.lanes("vault", .61))
        self.ballast()
        self.pair(self.lanes("gate_c", -1.13))
        self.pair(self.lanes("gate_c", .64))
        self.stations("basin", 3)
        self.place()
        # Preserve hand clearance at the end wall while parking.
        self.pair([(min(x, 24.08), y) for x, y in
                   (self.st["fire_exit"], self.st["water_exit"])])
        self.wait(.95)


def play(env):
    try:
        Team(env).run()
    except StopRun:
        return
