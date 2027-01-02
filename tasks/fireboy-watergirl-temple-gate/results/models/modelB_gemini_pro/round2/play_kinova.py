"""Independent AI Player — Round 1 policy for Kinova Jaco2 J2N7S300 (jaco_fire / jaco_water)."""

import heapq
import math

from env.controls import Controller

FIRE_NAME = "jaco_fire"
WATER_NAME = "jaco_water"
CARRY_Z = 1.040
GRIP_OPEN = {"action": "grip", "gap": 0.08}
GRIP_GEM = {"action": "grip", "gap": 0.0484}
GRIP_LEVER = {"action": "grip", "gap": 0.040}

BASE_RADIUS = 0.25
WALL_HALF = 0.145
PLINTH_HALF = 0.205
BASIN_HALF = 0.210
CRATE_HALF = 0.215
PLATE_HALF = 0.465
PLINTH_Z = 0.805
BASIN_Z = 0.725
GEM_GRASP_OFFSET = 0.058
GRASP_Z = PLINTH_Z + GEM_GRASP_OFFSET
LIFT_CHECK_Z = GRASP_Z + 0.110
PLACE_Z = BASIN_Z + GEM_GRASP_OFFSET + 0.012
NOMINAL_REACH = 0.552
REACH_MIN = 0.36
REACH_MAX = 0.65
Z_MIN = 0.50
Z_MAX = 1.18

LEVER_PIVOT_Z = 0.915
LEVER_LEN = 0.142
LEVER_ROLLER_R = 0.026
LEVER_START_Z = 1.080
LEVER_APPROACH_REACH = 0.480
LEVER_NOMINAL_REACH = 0.490
LEVER_RETRACT_REACH = 0.450

DRIVE_SPEED_EST = 0.50
MAX_BUDGET_S = 30.0
GRID_RES = 0.10


def _clamp(val, lo, hi):
    return max(lo, min(hi, val))


def _ang_diff(target, current):
    return (target - current + math.pi) % (2.0 * math.pi) - math.pi


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _milestone_count(hud):
    m = hud.get("milestones", 0)
    if isinstance(m, int):
        return m
    if isinstance(m, dict):
        return sum(1 for v in m.values() if v)
    if isinstance(m, (list, tuple, set)):
        return len(m)
    return 0


def _milestone_hit(hud, before_count, keywords):
    m = hud.get("milestones", 0)
    if isinstance(m, dict):
        for k, v in m.items():
            kl = str(k).lower()
            if v and any(kw in kl for kw in keywords):
                return True
    return _milestone_count(hud) > before_count


def _rect_dist_point(px, py, rect):
    x0, x1, y0, y1 = rect
    dx = max(x0 - px, 0.0, px - x1)
    dy = max(y0 - py, 0.0, py - y1)
    return math.hypot(dx, dy)


def _point_in_inflated_rect(px, py, rect, r):
    x0, x1, y0, y1 = rect
    return (x0 - r) < px < (x1 + r) and (y0 - r) < py < (y1 + r)


def _segment_clear(a, b, rects, bounds, r, circles=(), step=0.04):
    x0, x1, y0, y1 = bounds
    length = _dist(a, b)
    n = max(1, int(math.ceil(length / step)))
    for i in range(n + 1):
        t = i / n
        px = a[0] + (b[0] - a[0]) * t
        py = a[1] + (b[1] - a[1]) * t
        if px < x0 + r or px > x1 - r or py < y0 + r or py > y1 - r:
            return False
        for rect in rects:
            if _point_in_inflated_rect(px, py, rect, r):
                return False
        for cx, cy, cr in circles:
            if math.hypot(px - cx, py - cy) < cr:
                return False
    return True


def _min_segment_pair_dist(segs_a, segs_b, step=0.08):
    def sample(segs):
        pts = []
        for a, b in segs:
            d = _dist(a, b)
            n = max(1, int(math.ceil(d / step)))
            for i in range(n + 1):
                t = i / n
                pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        return pts

    pa = sample(segs_a)
    pb = sample(segs_b)
    if not pa or not pb:
        return float("inf")
    best = float("inf")
    for ax, ay in pa:
        for bx, by in pb:
            d = math.hypot(ax - bx, ay - by)
            if d < best:
                best = d
    return best


class TempleMap:
    """Geometry and A* path planner derived strictly from env.survey."""

    def __init__(self, survey):
        self.survey = survey
        self.side = int(survey.get("side", 1))
        self.holder = int(survey.get("holder", 0))
        self.stations = {k: (float(v[0]), float(v[1])) for k, v in survey["stations"].items()}
        self.doors = {k: (float(v[0]), float(v[1]), float(v[2])) for k, v in survey["doors"].items()}
        self.pools = {k: tuple(float(x) for x in v) for k, v in survey["pools"].items()}
        self.wings = [tuple(float(x) for x in w) for w in survey["wings"]]

        max_sx = max(p[0] for p in self.stations.values())
        self.x_min = 0.0
        self.x_max = max(24.8, max_sx + 0.79)
        y_vals = []
        for pname in ("lava_pool", "water_pool"):
            if pname in self.pools:
                y_vals.extend((self.pools[pname][2], self.pools[pname][3]))
        self.y_min = min(y_vals) if y_vals else -4.79
        self.y_max = max(y_vals) if y_vals else 4.79
        self.bounds = (self.x_min, self.x_max, self.y_min, self.y_max)

        self.wing_fire, self.wing_water = self._match_wings()

    def _match_wings(self):
        if len(self.wings) < 2:
            return self.wings[0], self.wings[-1]

        def pool_center(name):
            p = self.pools[name]
            return (0.5 * (p[0] + p[1]), 0.5 * (p[2] + p[3]))

        if "lava_wing" in self.pools and "water_wing" in self.pools:
            lc = pool_center("lava_wing")
            wc = pool_center("water_wing")
            d01 = _dist(self.wings[0][:2], lc) + _dist(self.wings[1][:2], wc)
            d10 = _dist(self.wings[1][:2], lc) + _dist(self.wings[0][:2], wc)
            if d01 <= d10:
                return self.wings[0], self.wings[1]
            return self.wings[1], self.wings[0]
        return self.wings[0], self.wings[1]

    def _wing_open_x(self, wing, pool_name):
        if pool_name in self.pools:
            p = self.pools[pool_name]
            return (p[0], p[1])
        tx, _, w = wing
        return (tx - 0.5 * w, tx + 0.5 * w)

    def obstacles(self, role, crate_state="start", include_stations=True, ignore_doors=()):
        rects = []
        gb_x = self.doors["gate_b"][0]
        vt_x = self.doors["vault"][0]

        for dname, (dx, dy, dw) in self.doors.items():
            if dname == "bypass" or dname in ignore_doors:
                continue
            half_w = 0.5 * dw
            y_lo = dy - half_w
            y_hi = dy + half_w
            if y_lo > self.y_min:
                rects.append((dx - WALL_HALF, dx + WALL_HALF, self.y_min, y_lo))
            if y_hi < self.y_max:
                rects.append((dx - WALL_HALF, dx + WALL_HALF, y_hi, self.y_max))

        for wing, pname in ((self.wing_fire, "lava_wing"), (self.wing_water, "water_wing")):
            _, lip_y, _ = wing
            ox0, ox1 = self._wing_open_x(wing, pname)
            if ox0 > gb_x:
                rects.append((gb_x, ox0, lip_y - WALL_HALF, lip_y + WALL_HALF))
            if ox1 < vt_x:
                rects.append((ox1, vt_x, lip_y - WALL_HALF, lip_y + WALL_HALF))

        if "goo_pool" in self.pools:
            gx0, gx1, gy0, gy1 = self.pools["goo_pool"]
            rects.append((gx0, gx1, gy0 - 0.08, gy1 + 0.08))

        forbidden_pools = ("water_pool", "water_wing") if role == "fire" else ("lava_pool", "lava_wing")
        for pname in forbidden_pools:
            if pname in self.pools:
                rects.append(self.pools[pname])

        if include_stations:
            for sname, (sx, sy) in self.stations.items():
                if "_gem_" in sname:
                    rects.append((sx - PLINTH_HALF, sx + PLINTH_HALF, sy - PLINTH_HALF, sy + PLINTH_HALF))
                elif "_basin_" in sname:
                    rects.append((sx - BASIN_HALF, sx + BASIN_HALF, sy - BASIN_HALF, sy + BASIN_HALF))

            lx, ly = self.stations["temple_lever"]
            rects.append((min(lx - 0.05, gb_x), max(lx, gb_x), ly - 0.15, ly + 0.15))

        cx, cy = self.stations["stone_crate"]
        px, py = self.stations["plate_c"]
        if crate_state == "start":
            rects.append((cx - CRATE_HALF, cx + CRATE_HALF, cy - CRATE_HALF, cy + CRATE_HALF))
        elif crate_state == "plate":
            rects.append((px - PLATE_HALF, px + PLATE_HALF, py - PLATE_HALF, py + PLATE_HALF))

        sgn = 1.0 if py >= 0.0 else -1.0
        ry0 = py + 0.47 * sgn
        ry1 = py + 0.77 * sgn
        rects.append((min(cx, px) - 0.25, max(cx, px) + 0.50, min(ry0, ry1), max(ry0, ry1)))

        return rects

    def clearance(self, pt, role, crate_state="start"):
        rects = self.obstacles(role, crate_state=crate_state)
        best = min(
            pt[0] - self.x_min,
            self.x_max - pt[0],
            pt[1] - self.y_min,
            self.y_max - pt[1],
        )
        for rect in rects:
            d = _rect_dist_point(pt[0], pt[1], rect)
            if d < best:
                best = d
        return best - BASE_RADIUS

    def wall_only_rects(self):
        rects = []
        gb_x = self.doors["gate_b"][0]
        vt_x = self.doors["vault"][0]
        for dname, (dx, dy, dw) in self.doors.items():
            if dname == "bypass":
                continue
            half_w = 0.5 * dw
            y_lo = dy - half_w
            y_hi = dy + half_w
            if y_lo > self.y_min:
                rects.append((dx - WALL_HALF, dx + WALL_HALF, self.y_min, y_lo))
            if y_hi < self.y_max:
                rects.append((dx - WALL_HALF, dx + WALL_HALF, y_hi, self.y_max))
        for wing, pname in ((self.wing_fire, "lava_wing"), (self.wing_water, "water_wing")):
            _, lip_y, _ = wing
            ox0, ox1 = self._wing_open_x(wing, pname)
            if ox0 > gb_x:
                rects.append((gb_x, ox0, lip_y - WALL_HALF, lip_y + WALL_HALF))
            if ox1 < vt_x:
                rects.append((ox1, vt_x, lip_y - WALL_HALF, lip_y + WALL_HALF))
        return rects

    def wall_clearance_for_hand(self, base_xy, yaw, reach):
        hx = base_xy[0] + reach * math.cos(yaw)
        hy = base_xy[1] + reach * math.sin(yaw)
        wall_rects = self.wall_only_rects()
        best = min(hx - self.x_min, self.x_max - hx, hy - self.y_min, self.y_max - hy)
        for rect in wall_rects:
            d = _rect_dist_point(hx, hy, rect)
            if d < best:
                best = d
        return best

    def _hand_clear_at(self, px, py, wall_rects, hand_dx, hand_dy, hand_r):
        hx = px + hand_dx
        hy = py + hand_dy
        if (
            hx < self.x_min + hand_r
            or hx > self.x_max - hand_r
            or hy < self.y_min + hand_r
            or hy > self.y_max - hand_r
        ):
            return False
        for rect in wall_rects:
            if _point_in_inflated_rect(hx, hy, rect, hand_r):
                return False
        return True

    def _segment_clear_with_hand(self, a, b, rects, wall_rects, r, hand_dx, hand_dy, hand_r, circles=(), step=0.04):
        x0, x1, y0, y1 = self.bounds
        length = _dist(a, b)
        n = max(1, int(math.ceil(length / step)))
        for i in range(n + 1):
            t = i / n
            px = a[0] + (b[0] - a[0]) * t
            py = a[1] + (b[1] - a[1]) * t
            if px < x0 + r or px > x1 - r or py < y0 + r or py > y1 - r:
                return False
            for rect in rects:
                if _point_in_inflated_rect(px, py, rect, r):
                    return False
            for cx, cy, cr in circles:
                if math.hypot(px - cx, py - cy) < cr:
                    return False
            if hand_r > 0.0 and not self._hand_clear_at(px, py, wall_rects, hand_dx, hand_dy, hand_r):
                return False
        return True

    def choose_dock(self, station_xy, role, crate_state="start", reach=NOMINAL_REACH):
        sx, sy = station_xy
        candidates = (
            0.0,
            math.pi,
            0.5 * math.pi,
            -0.5 * math.pi,
            0.25 * math.pi,
            -0.25 * math.pi,
            0.75 * math.pi,
            -0.75 * math.pi,
        )
        best = None
        best_score = -1e9
        for yaw in candidates:
            bx = sx - reach * math.cos(yaw)
            by = sy - reach * math.sin(yaw)
            c = self.clearance((bx, by), role, crate_state=crate_state)
            if yaw == 0.0 and c >= 0.045:
                return (bx, by, yaw)
            bonus = 0.08 if yaw == 0.0 else (0.02 if abs(yaw) == math.pi else 0.0)
            score = c + bonus
            if score > best_score:
                best_score = score
                best = (bx, by, yaw)
        return best

    def plan_path(
        self,
        start,
        goal,
        role,
        crate_state="start",
        extra_circles=(),
        margin=0.07,
        yaw=0.0,
        reach=NOMINAL_REACH,
        hand_margin=0.14,
    ):
        start_xy = (float(start[0]), float(start[1]))
        goal_xy = (float(goal[0]), float(goal[1]))
        if _dist(start_xy, goal_xy) < 0.02:
            return [goal_xy]

        rects = self.obstacles(role, crate_state=crate_state)
        wall_rects = self.wall_only_rects()
        hand_dx = reach * math.cos(yaw)
        hand_dy = reach * math.sin(yaw)

        attempts = (
            (margin, hand_margin),
            (margin, 0.08),
            (0.04, 0.08),
            (0.04, 0.04),
            (0.015, 0.0),
        )
        for m, hr in attempts:
            r = BASE_RADIUS + m
            if self._segment_clear_with_hand(start_xy, goal_xy, rects, wall_rects, r, hand_dx, hand_dy, hr, extra_circles):
                return [goal_xy]
            path = self._astar(start_xy, goal_xy, rects, wall_rects, r, hand_dx, hand_dy, hr, extra_circles)
            if path:
                return self._smooth_path(start_xy, path, rects, wall_rects, r, hand_dx, hand_dy, hr, extra_circles)

        if extra_circles:
            return self.plan_path(
                start_xy,
                goal_xy,
                role,
                crate_state=crate_state,
                extra_circles=(),
                margin=margin,
                yaw=yaw,
                reach=reach,
                hand_margin=hand_margin,
            )
        return [goal_xy]

    def _astar(self, start_xy, goal_xy, rects, wall_rects, r, hand_dx, hand_dy, hand_r, extra_circles):
        nx = int(math.ceil((self.x_max - self.x_min) / GRID_RES)) + 1
        ny = int(math.ceil((self.y_max - self.y_min) / GRID_RES)) + 1

        def to_cell(pt):
            ix = int(round((pt[0] - self.x_min) / GRID_RES))
            iy = int(round((pt[1] - self.y_min) / GRID_RES))
            return (_clamp(ix, 0, nx - 1), _clamp(iy, 0, ny - 1))

        def to_xy(cell):
            return (self.x_min + cell[0] * GRID_RES, self.y_min + cell[1] * GRID_RES)

        blocked_cache = {}

        def is_free(cell):
            if cell in blocked_cache:
                return blocked_cache[cell]
            ix, iy = cell
            if ix < 0 or ix >= nx or iy < 0 or iy >= ny:
                blocked_cache[cell] = False
                return False
            px, py = to_xy(cell)
            if px < self.x_min + r or px > self.x_max - r or py < self.y_min + r or py > self.y_max - r:
                blocked_cache[cell] = False
                return False
            for rect in rects:
                if _point_in_inflated_rect(px, py, rect, r):
                    blocked_cache[cell] = False
                    return False
            for cx, cy, cr in extra_circles:
                if math.hypot(px - cx, py - cy) < cr:
                    blocked_cache[cell] = False
                    return False
            if hand_r > 0.0 and not self._hand_clear_at(px, py, wall_rects, hand_dx, hand_dy, hand_r):
                blocked_cache[cell] = False
                return False
            blocked_cache[cell] = True
            return True

        def nearest_free(cell):
            if is_free(cell):
                return cell
            best = None
            best_d = 1e9
            for rad in range(1, 5):
                for dx in range(-rad, rad + 1):
                    for dy in range(-rad, rad + 1):
                        cand = (cell[0] + dx, cell[1] + dy)
                        if is_free(cand):
                            d = math.hypot(dx, dy)
                            if d < best_d:
                                best_d = d
                                best = cand
                if best is not None:
                    return best
            return None

        sc = nearest_free(to_cell(start_xy))
        gc = nearest_free(to_cell(goal_xy))
        if sc is None or gc is None:
            return None

        def heur(c):
            dx = abs(c[0] - gc[0])
            dy = abs(c[1] - gc[1])
            return (dx + dy) + (1.41421356237 - 2.0) * min(dx, dy)

        open_heap = [(heur(sc), 0.0, sc)]
        g_score = {sc: 0.0}
        came_from = {}
        dirs = (
            (1, 0, 1.0),
            (-1, 0, 1.0),
            (0, 1, 1.0),
            (0, -1, 1.0),
            (1, 1, 1.41421356237),
            (1, -1, 1.41421356237),
            (-1, 1, 1.41421356237),
            (-1, -1, 1.41421356237),
        )

        while open_heap:
            _, cur_g, cur = heapq.heappop(open_heap)
            if cur == gc:
                out = [goal_xy]
                node = cur
                while node in came_from:
                    out.append(to_xy(node))
                    node = came_from[node]
                out.reverse()
                return out
            if cur_g > g_score.get(cur, float("inf")) + 1e-9:
                continue
            cx, cy = cur
            for dx, dy, step_cost in dirs:
                nxt = (cx + dx, cy + dy)
                if not is_free(nxt):
                    continue
                if dx != 0 and dy != 0:
                    if not (is_free((cx + dx, cy)) and is_free((cx, cy + dy))):
                        continue
                ng = cur_g + step_cost
                if ng < g_score.get(nxt, float("inf")):
                    g_score[nxt] = ng
                    came_from[nxt] = cur
                    heapq.heappush(open_heap, (ng + heur(nxt), ng, nxt))
        return None

    def _smooth_path(self, start_xy, raw_path, rects, wall_rects, r, hand_dx, hand_dy, hand_r, extra_circles):
        pts = [start_xy] + list(raw_path)
        out = []
        i = 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1:
                if self._segment_clear_with_hand(pts[i], pts[j], rects, wall_rects, r, hand_dx, hand_dy, hand_r, extra_circles):
                    break
                j -= 1
            out.append(pts[j])
            i = j
        return out

    def lever_dock(self):
        lx, ly = self.stations["temple_lever"]
        return (lx - LEVER_LEN - LEVER_NOMINAL_REACH, ly, 0.0)

    def crate_align_x(self):
        vt_x = self.doors["vault"][0]
        cx, _ = self.stations["stone_crate"]
        return max(vt_x + WALL_HALF + BASE_RADIUS + 0.08, cx - 0.66)

    def crate_push_targets(self):
        px, py = self.stations["plate_c"]
        gb_x = self.doors["gate_c"][0]
        max_safe_x = gb_x - WALL_HALF - max(BASE_RADIUS + 0.25, NOMINAL_REACH + 0.08)
        mid_x = min(max_safe_x, px - CRATE_HALF - BASE_RADIUS - 0.095)
        end_x = min(max_safe_x, px - CRATE_HALF - BASE_RADIUS - 0.008)
        return (mid_x, end_x, py, max_safe_x)

    def entry_lane_target(self, target_xy, sign):
        ex, ey, ew = self.doors["entry"]
        offset = _clamp(0.55 * sign, -(0.5 * ew - BASE_RADIUS - 0.22), 0.5 * ew - BASE_RADIUS - 0.22)
        return (ex, ey + offset)


class DualRunner:
    """Executes synchronized Controller actions with pose verification and retries."""

    def __init__(self, env, tm):
        self.ctrl = Controller(env, render=False)
        self.tm = tm
        self.obs = self.ctrl.observe()
        self.names = {"fire": FIRE_NAME, "water": WATER_NAME}
        self.crate_state = "start"

    @property
    def ended(self):
        return bool(self.obs["hud"].get("ended", False))

    def pose(self, role):
        q = self.obs["robots"][self.names[role]]["q"]
        return (float(q[0]), float(q[1]), float(q[2]))

    def call(self, actions_by_role, budget_s=10.0):
        if self.ended:
            return self.obs
        mapped = {self.names[r]: act for r, act in actions_by_role.items() if act is not None}
        b = _clamp(float(budget_s), 0.1, MAX_BUDGET_S)
        self.obs = self.ctrl.call(mapped, budget_s=b)
        return self.obs

    def hold_both(self, seconds):
        self.call(
            {
                "fire": {"action": "hold", "seconds": seconds},
                "water": {"action": "hold", "seconds": seconds},
            },
            budget_s=max(0.5, seconds + 1.0),
        )

    def drive_exact(self, role, target_pose, pos_tol=0.015, yaw_tol=0.025, max_tries=4):
        tx, ty, tyaw = target_pose
        for _ in range(max_tries):
            if self.ended:
                return
            qx, qy, qyaw = self.pose(role)
            d = math.hypot(tx - qx, ty - qy)
            dy = abs(_ang_diff(tyaw, qyaw))
            if d <= pos_tol and dy <= yaw_tol:
                return
            budget = _clamp(d / DRIVE_SPEED_EST + dy * 1.5 + 3.0, 2.0, MAX_BUDGET_S)
            self.call({role: {"action": "drive", "x": tx, "y": ty, "yaw": tyaw}}, budget_s=budget)

    def follow_path(self, role, waypoints, yaw=0.0, final_pos_tol=0.025, final_yaw_tol=0.03):
        if not waypoints:
            return
        for idx, (wx, wy) in enumerate(waypoints):
            if self.ended:
                return
            is_last = idx == len(waypoints) - 1
            tol = final_pos_tol if is_last else 0.06
            ytol = final_yaw_tol if is_last else 0.10
            tries = 4 if is_last else 2
            self.drive_exact(role, (wx, wy, yaw), pos_tol=tol, yaw_tol=ytol, max_tries=tries)

    def drive_pair_paths(self, path_fire, yaw_fire, path_water, yaw_water, final_tol=0.025):
        pf = list(path_fire)
        pw = list(path_water)
        idx_f = 0
        idx_w = 0
        tries_f = 0
        tries_w = 0

        while (idx_f < len(pf) or idx_w < len(pw)) and not self.ended:
            actions = {}
            max_budget = 2.0

            if idx_f < len(pf):
                qx, qy, qyaw = self.pose("fire")
                tx, ty = pf[idx_f]
                is_last = idx_f == len(pf) - 1
                tol = final_tol if is_last else 0.065
                ytol = 0.03 if is_last else 0.12
                d = math.hypot(tx - qx, ty - qy)
                dy = abs(_ang_diff(yaw_fire, qyaw))
                if d <= tol and dy <= ytol:
                    idx_f += 1
                    tries_f = 0
                elif tries_f >= (4 if is_last else 2):
                    idx_f += 1
                    tries_f = 0
                else:
                    actions["fire"] = {"action": "drive", "x": tx, "y": ty, "yaw": yaw_fire}
                    max_budget = max(max_budget, d / DRIVE_SPEED_EST + dy * 1.5 + 3.0)
                    tries_f += 1

            if idx_w < len(pw):
                qx, qy, qyaw = self.pose("water")
                tx, ty = pw[idx_w]
                is_last = idx_w == len(pw) - 1
                tol = final_tol if is_last else 0.065
                ytol = 0.03 if is_last else 0.12
                d = math.hypot(tx - qx, ty - qy)
                dy = abs(_ang_diff(yaw_water, qyaw))
                if d <= tol and dy <= ytol:
                    idx_w += 1
                    tries_w = 0
                elif tries_w >= (4 if is_last else 2):
                    idx_w += 1
                    tries_w = 0
                else:
                    actions["water"] = {"action": "drive", "x": tx, "y": ty, "yaw": yaw_water}
                    max_budget = max(max_budget, d / DRIVE_SPEED_EST + dy * 1.5 + 3.0)
                    tries_w += 1

            if not actions:
                continue
            self.call(actions, budget_s=_clamp(max_budget, 2.0, MAX_BUDGET_S))

    def move_pair_to(self, goal_fire, yaw_fire, goal_water, yaw_water, final_tol=0.025, reach_fire=NOMINAL_REACH, reach_water=NOMINAL_REACH):
        sf = self.pose("fire")[:2]
        sw = self.pose("water")[:2]
        pf = self.tm.plan_path(sf, goal_fire, "fire", crate_state=self.crate_state, yaw=yaw_fire, reach=reach_fire)
        pw = self.tm.plan_path(sw, goal_water, "water", crate_state=self.crate_state, yaw=yaw_water, reach=reach_water)

        segs_f = list(zip([sf] + pf[:-1], pf))
        segs_w = list(zip([sw] + pw[:-1], pw))
        if _min_segment_pair_dist(segs_f, segs_w) < 0.85:
            self.follow_path("fire", pf, yaw=yaw_fire, final_pos_tol=final_tol)
            pw = self.tm.plan_path(
                self.pose("water")[:2],
                goal_water,
                "water",
                crate_state=self.crate_state,
                extra_circles=[(self.pose("fire")[0], self.pose("fire")[1], 0.62)],
                yaw=yaw_water,
                reach=reach_water,
            )
            self.follow_path("water", pw, yaw=yaw_water, final_pos_tol=final_tol)
        else:
            self.drive_pair_paths(pf, yaw_fire, pw, yaw_water, final_tol=final_tol)

    def move_one_to(self, role, goal_xy, yaw=0.0, final_tol=0.025, avoid_partner=True, reach=NOMINAL_REACH):
        partner = "water" if role == "fire" else "fire"
        extra = ()
        if avoid_partner:
            px, py, _ = self.pose(partner)
            if _dist((px, py), goal_xy) > 0.70 and _dist((px, py), self.pose(role)[:2]) > 0.70:
                extra = ((px, py, 0.62),)
        path = self.tm.plan_path(
            self.pose(role)[:2],
            goal_xy,
            role,
            crate_state=self.crate_state,
            extra_circles=extra,
            yaw=yaw,
            reach=reach,
        )
        self.follow_path(role, path, yaw=yaw, final_pos_tol=final_tol)

    def station_reach(self, role, station_xy):
        qx, qy, qyaw = self.pose(role)
        dx = station_xy[0] - qx
        dy = station_xy[1] - qy
        proj = dx * math.cos(qyaw) + dy * math.sin(qyaw)
        return _clamp(proj, REACH_MIN, REACH_MAX)

    def trim_dock(self, role, dock_pose):
        self.drive_exact(role, dock_pose, pos_tol=0.008, yaw_tol=0.015, max_tries=3)

    def pick_pair(self, fire_gem_xy, fire_dock, water_gem_xy, water_dock):
        self.trim_dock("fire", fire_dock)
        self.trim_dock("water", water_dock)
        rf = self.station_reach("fire", fire_gem_xy)
        rw = self.station_reach("water", water_gem_xy)

        self.call({"fire": GRIP_OPEN, "water": GRIP_OPEN}, budget_s=3.0)
        self.call(
            {
                "fire": {"action": "tool", "z": CARRY_Z, "reach": rf},
                "water": {"action": "tool", "z": CARRY_Z, "reach": rw},
            },
            budget_s=4.0,
        )
        self.call(
            {
                "fire": {"action": "tool", "z": GRASP_Z, "reach": rf},
                "water": {"action": "tool", "z": GRASP_Z, "reach": rw},
            },
            budget_s=4.5,
        )
        self.hold_both(0.30)
        self.call({"fire": GRIP_GEM, "water": GRIP_GEM}, budget_s=3.5)
        self.hold_both(0.45)
        self.call(
            {
                "fire": {"action": "tool", "z": LIFT_CHECK_Z, "reach": rf},
                "water": {"action": "tool", "z": LIFT_CHECK_Z, "reach": rw},
            },
            budget_s=4.0,
        )
        self.hold_both(0.45)
        self.call(
            {
                "fire": {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH},
                "water": {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH},
            },
            budget_s=4.0,
        )

    def pick_one(self, role, gem_xy, dock_pose):
        self.trim_dock(role, dock_pose)
        rr = self.station_reach(role, gem_xy)
        self.call({role: GRIP_OPEN}, budget_s=3.0)
        self.call({role: {"action": "tool", "z": CARRY_Z, "reach": rr}}, budget_s=4.0)
        self.call({role: {"action": "tool", "z": GRASP_Z, "reach": rr}}, budget_s=4.5)
        self.call({role: {"action": "hold", "seconds": 0.30}}, budget_s=1.5)
        self.call({role: GRIP_GEM}, budget_s=3.5)
        self.call({role: {"action": "hold", "seconds": 0.45}}, budget_s=1.5)
        self.call({role: {"action": "tool", "z": LIFT_CHECK_Z, "reach": rr}}, budget_s=4.0)
        self.call({role: {"action": "hold", "seconds": 0.45}}, budget_s=1.5)
        self.call({role: {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH}}, budget_s=4.0)

    def deposit_pair(self, fire_basin_xy, fire_dock, water_basin_xy, water_dock):
        self.trim_dock("fire", fire_dock)
        self.trim_dock("water", water_dock)
        rf = self.station_reach("fire", fire_basin_xy)
        rw = self.station_reach("water", water_basin_xy)

        self.call(
            {
                "fire": {"action": "tool", "z": PLACE_Z, "reach": rf},
                "water": {"action": "tool", "z": PLACE_Z, "reach": rw},
            },
            budget_s=4.5,
        )
        self.hold_both(0.35)
        self.call({"fire": GRIP_OPEN, "water": GRIP_OPEN}, budget_s=3.0)
        self.hold_both(0.55)
        self.call(
            {
                "fire": {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH},
                "water": {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH},
            },
            budget_s=4.0,
        )

    def deposit_one(self, role, basin_xy, dock_pose):
        self.trim_dock(role, dock_pose)
        rr = self.station_reach(role, basin_xy)
        self.call({role: {"action": "tool", "z": PLACE_Z, "reach": rr}}, budget_s=4.5)
        self.call({role: {"action": "hold", "seconds": 0.35}}, budget_s=1.5)
        self.call({role: GRIP_OPEN}, budget_s=3.0)
        self.call({role: {"action": "hold", "seconds": 0.55}}, budget_s=1.5)
        self.call({role: {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH}}, budget_s=4.0)

    def sweep_lever(self, role, lever_dock, partner_stage_xy=None):
        lx, _ = self.tm.stations["temple_lever"]
        before = _milestone_count(self.obs["hud"])

        def do_sweep(x_bias, z_end):
            base_x = lever_dock[0] + x_bias
            dock = (base_x, lever_dock[1], 0.0)
            self.trim_dock(role, dock)
            qx = self.pose(role)[0]
            self.call({role: GRIP_LEVER}, budget_s=2.5)
            # Transition smoothly inside Kinova's downward IK envelope before extending to -45 deg.
            self.call({role: {"action": "tool", "z": LEVER_START_Z, "reach": LEVER_APPROACH_REACH}}, budget_s=3.0)
            r_start = _clamp((lx - LEVER_LEN * math.cos(math.radians(-45.0))) - qx, REACH_MIN, 0.560)
            self.call({role: {"action": "tool", "z": LEVER_START_Z, "reach": r_start}}, budget_s=3.0)
            arc = (
                (-45.0, 1.020),
                (-30.0, 0.971),
                (-15.0, 0.937),
                (0.0, 0.900),
                (15.0, 0.863),
                (30.0, 0.829),
                (45.0, 0.800),
                (55.0, z_end),
            )
            for deg, z_tgt in arc:
                if self.ended:
                    return
                a = math.radians(deg)
                r_tgt = _clamp((lx - LEVER_LEN * math.cos(a)) - qx, REACH_MIN, 0.580)
                self.call(
                    {role: {"action": "tool", "z": _clamp(z_tgt, Z_MIN, Z_MAX), "reach": r_tgt}},
                    budget_s=2.0,
                )
            self.call({role: {"action": "hold", "seconds": 0.35}}, budget_s=1.2)
            self.call({role: {"action": "tool", "z": z_end, "reach": LEVER_RETRACT_REACH}}, budget_s=2.5)
            self.drive_exact(role, (base_x - 0.08, lever_dock[1], 0.0), pos_tol=0.025, yaw_tol=0.03, max_tries=2)
            self.call({role: {"action": "tool", "z": CARRY_Z, "reach": LEVER_APPROACH_REACH}}, budget_s=3.5)
            self.call({role: {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH}}, budget_s=2.5)
            self.call({role: GRIP_OPEN}, budget_s=2.5)

        if partner_stage_xy is not None:
            self.move_pair_to(
                lever_dock[:2] if role == "fire" else partner_stage_xy,
                0.0,
                lever_dock[:2] if role == "water" else partner_stage_xy,
                0.0,
                final_tol=0.015,
            )
        else:
            self.move_one_to(role, lever_dock[:2], yaw=0.0, final_tol=0.015)

        do_sweep(0.0, 0.760)
        if not self.ended and not _milestone_hit(self.obs["hud"], before, ("lever", "gate_b")):
            do_sweep(0.012, 0.745)
        self.hold_both(1.1)

    def push_crate_with_partner_pick(self, pusher, non_pusher, non_pusher_gem_xy, non_pusher_dock):
        align_x = self.tm.crate_align_x()
        mid_x, end_x, crate_y, max_safe_x = self.tm.crate_push_targets()
        vt_x, vt_y, _ = self.tm.doors["vault"]

        self.move_pair_to(
            (vt_x + 0.85, vt_y) if pusher == "fire" else non_pusher_dock[:2],
            0.0,
            (vt_x + 0.85, vt_y) if pusher == "water" else non_pusher_dock[:2],
            0.0,
            final_tol=0.03,
        )
        self.move_one_to(pusher, (align_x, crate_y), yaw=0.0, final_tol=0.012, avoid_partner=True)
        self.drive_exact(pusher, (align_x, crate_y, 0.0), pos_tol=0.010, yaw_tol=0.015, max_tries=3)
        self.trim_dock(non_pusher, non_pusher_dock)
        rn = self.station_reach(non_pusher, non_pusher_gem_xy)

        before = _milestone_count(self.obs["hud"])

        self.call({non_pusher: GRIP_OPEN}, budget_s=3.0)
        self.call({non_pusher: {"action": "tool", "z": CARRY_Z, "reach": rn}}, budget_s=4.0)

        acts_1 = {non_pusher: {"action": "tool", "z": GRASP_Z, "reach": rn}}
        if mid_x > align_x + 0.05:
            acts_1[pusher] = {"action": "drive", "x": mid_x, "y": crate_y, "yaw": 0.0}
        self.call(acts_1, budget_s=6.0)
        self.hold_both(0.35)

        self.call(
            {
                pusher: {"action": "drive", "x": end_x, "y": crate_y, "yaw": 0.0},
                non_pusher: GRIP_GEM,
            },
            budget_s=5.0,
        )
        self.hold_both(0.55)

        self.call(
            {
                pusher: {"action": "hold", "seconds": 0.45},
                non_pusher: {"action": "tool", "z": LIFT_CHECK_Z, "reach": rn},
            },
            budget_s=4.0,
        )
        self.hold_both(0.45)

        self.call(
            {
                pusher: {"action": "hold", "seconds": 0.25},
                non_pusher: {"action": "tool", "z": CARRY_Z, "reach": NOMINAL_REACH},
            },
            budget_s=4.0,
        )

        cur_target_x = end_x
        for _ in range(3):
            if self.ended or _milestone_hit(self.obs["hud"], before, ("crate", "plate_c", "gate_c")):
                break
            cur_target_x = min(max_safe_x, cur_target_x + 0.045)
            self.drive_exact(pusher, (cur_target_x, crate_y, 0.0), pos_tol=0.010, yaw_tol=0.015, max_tries=2)
            self.call({pusher: {"action": "hold", "seconds": 0.75}}, budget_s=2.0)

        self.crate_state = "plate"
        self.drive_exact(pusher, (align_x, crate_y, 0.0), pos_tol=0.03, yaw_tol=0.03, max_tries=3)
        self.hold_both(0.9)

    def park_exit(self, role, exit_xy):
        ex, ey = exit_xy
        yaw = math.pi if ex + 0.40 > self.tm.x_max - 0.16 else 0.0
        reach = 0.36 if yaw == 0.0 else 0.45
        self.call({role: {"action": "tool", "z": CARRY_Z, "reach": reach}}, budget_s=3.5)
        self.move_one_to(role, (ex, ey), yaw=yaw, final_tol=0.04, reach=reach)
        self.drive_exact(role, (ex, ey, yaw), pos_tol=0.04, yaw_tol=0.05, max_tries=2)


def play(env):
    """Solve the Hydraulic Temple benchmark for Kinova Jaco2 J2N7S300."""
    tm = TempleMap(env.survey)
    runner = DualRunner(env, tm)

    roles = ("fire", "water")
    holder = roles[tm.holder]
    crosser = roles[1 - tm.holder]

    gem_xy = {
        "fire": [tm.stations["red_gem_1"], tm.stations["red_gem_2"], tm.stations["red_gem_3"]],
        "water": [tm.stations["blue_gem_1"], tm.stations["blue_gem_2"], tm.stations["blue_gem_3"]],
    }
    basin_xy = {
        "fire": [tm.stations["red_basin_1"], tm.stations["red_basin_2"], tm.stations["red_basin_3"]],
        "water": [tm.stations["blue_basin_1"], tm.stations["blue_basin_2"], tm.stations["blue_basin_3"]],
    }
    exit_xy = {
        "fire": tm.stations["fire_exit"],
        "water": tm.stations["water_exit"],
    }

    # Phase 1: Pick gem_1 simultaneously.
    d_f1 = tm.choose_dock(gem_xy["fire"][0], "fire")
    d_w1 = tm.choose_dock(gem_xy["water"][0], "water")
    runner.move_pair_to(d_f1[:2], d_f1[2], d_w1[:2], d_w1[2], final_tol=0.012)
    if runner.ended:
        return
    runner.pick_pair(gem_xy["fire"][0], d_f1, gem_xy["water"][0], d_w1)
    if runner.ended:
        return

    # Phase 2: Enter Chamber 2 safely and position for Gate A handover.
    btn_a = tm.stations["hold_button_a"]
    btn_b = tm.stations["hold_button_b"]
    ga_x, ga_y, _ = tm.doors["gate_a"]
    stage_ga_w = (ga_x - 0.90, ga_y)
    stage_ga_e = (ga_x + 0.98, ga_y)

    goals_p2 = {holder: btn_a, crosser: stage_ga_w}
    lane_sgn = {
        holder: -1.0 if gem_xy[holder][0][1] < gem_xy[crosser][0][1] else 1.0,
        crosser: 1.0 if gem_xy[holder][0][1] < gem_xy[crosser][0][1] else -1.0,
    }
    entry_f = tm.entry_lane_target(goals_p2["fire"], lane_sgn["fire"])
    entry_w = tm.entry_lane_target(goals_p2["water"], lane_sgn["water"])
    runner.move_pair_to(entry_f, 0.0, entry_w, 0.0, final_tol=0.05)
    if runner.ended:
        return
    runner.move_pair_to(goals_p2["fire"], 0.0, goals_p2["water"], 0.0, final_tol=0.025)
    if runner.ended:
        return

    # Phase 3: Cooperative Gate A handover.
    runner.hold_both(1.3)
    runner.move_one_to(crosser, stage_ga_e, yaw=0.0, final_tol=0.04, avoid_partner=True)
    runner.move_one_to(crosser, btn_b, yaw=0.0, final_tol=0.025, avoid_partner=True)
    if runner.ended:
        return
    runner.hold_both(1.3)
    runner.move_one_to(holder, stage_ga_w, yaw=0.0, final_tol=0.04, avoid_partner=True)
    runner.move_one_to(holder, stage_ga_e, yaw=0.0, final_tol=0.04, avoid_partner=True)
    if runner.ended:
        return

    # Phase 4: Deposit gem_1 into basin_1 and sweep temple_lever.
    b_f1 = tm.choose_dock(basin_xy["fire"][0], "fire")
    b_w1 = tm.choose_dock(basin_xy["water"][0], "water")
    runner.move_pair_to(b_f1[:2], b_f1[2], b_w1[:2], b_w1[2], final_tol=0.012)
    if runner.ended:
        return
    runner.deposit_pair(basin_xy["fire"][0], b_f1, basin_xy["water"][0], b_w1)
    if runner.ended:
        return

    lever_xy = tm.stations["temple_lever"]
    d_lev_f = _dist(basin_xy["fire"][0], lever_xy)
    d_lev_w = _dist(basin_xy["water"][0], lever_xy)
    lever_bot = "fire" if d_lev_f <= d_lev_w else "water"
    other_bot = "water" if lever_bot == "fire" else "fire"
    gb_x, gb_y, _ = tm.doors["gate_b"]
    stage_gb_w = (gb_x - 0.92, gb_y)
    stage_gb_e = (gb_x + 0.92, gb_y)

    runner.sweep_lever(lever_bot, tm.lever_dock(), partner_stage_xy=stage_gb_w)
    if runner.ended:
        return

    # Phase 5: Cross Gate B, enter elemental wings, pick gem_2, deposit basin_2.
    d_f2 = tm.choose_dock(gem_xy["fire"][1], "fire")
    d_w2 = tm.choose_dock(gem_xy["water"][1], "water")
    d_2 = {"fire": d_f2, "water": d_w2}

    runner.move_one_to(other_bot, stage_gb_e, yaw=0.0, final_tol=0.05)
    runner.move_pair_to(
        d_2[other_bot][:2] if other_bot == "fire" else stage_gb_w,
        d_2[other_bot][2] if other_bot == "fire" else 0.0,
        d_2[other_bot][:2] if other_bot == "water" else stage_gb_w,
        d_2[other_bot][2] if other_bot == "water" else 0.0,
        final_tol=0.03,
    )
    runner.move_one_to(lever_bot, stage_gb_e, yaw=0.0, final_tol=0.05)
    runner.move_one_to(lever_bot, d_2[lever_bot][:2], yaw=d_2[lever_bot][2], final_tol=0.012)
    if runner.ended:
        return
    runner.pick_pair(gem_xy["fire"][1], d_f2, gem_xy["water"][1], d_w2)
    if runner.ended:
        return

    b_f2 = tm.choose_dock(basin_xy["fire"][1], "fire")
    b_w2 = tm.choose_dock(basin_xy["water"][1], "water")
    runner.move_pair_to(b_f2[:2], b_f2[2], b_w2[:2], b_w2[2], final_tol=0.012)
    if runner.ended:
        return
    runner.deposit_pair(basin_xy["fire"][1], b_f2, basin_xy["water"][1], b_w2)
    if runner.ended:
        return

    # Phase 6: Push stone_crate empty-handed while partner fetches gem_3.
    crate_xy = tm.stations["stone_crate"]
    d_cr_f = _dist(basin_xy["fire"][1], crate_xy)
    d_cr_w = _dist(basin_xy["water"][1], crate_xy)
    pusher = "fire" if d_cr_f <= d_cr_w else "water"
    non_pusher = "water" if pusher == "fire" else "fire"

    d_f3 = tm.choose_dock(gem_xy["fire"][2], "fire", crate_state="plate")
    d_w3 = tm.choose_dock(gem_xy["water"][2], "water", crate_state="plate")
    d_3 = {"fire": d_f3, "water": d_w3}

    runner.push_crate_with_partner_pick(
        pusher,
        non_pusher,
        gem_xy[non_pusher][2],
        d_3[non_pusher],
    )
    if runner.ended:
        return

    # Clear vault westward with pusher while non_pusher stays in its wing, then swap cleanly.
    vt_x, vt_y, _ = tm.doors["vault"]
    runner.move_one_to(pusher, (vt_x - 0.95, vt_y), yaw=0.0, final_tol=0.05)
    if runner.ended:
        return

    # Phase 7: non_pusher delivers gem_3 to basin_3 and parks; pusher picks gem_3, delivers, and parks.
    b_f3 = tm.choose_dock(basin_xy["fire"][2], "fire", crate_state="plate")
    b_w3 = tm.choose_dock(basin_xy["water"][2], "water", crate_state="plate")
    b_3 = {"fire": b_f3, "water": b_w3}

    runner.move_pair_to(
        d_3[pusher][:2] if pusher == "fire" else b_3[non_pusher][:2],
        d_3[pusher][2] if pusher == "fire" else b_3[non_pusher][2],
        d_3[pusher][:2] if pusher == "water" else b_3[non_pusher][:2],
        d_3[pusher][2] if pusher == "water" else b_3[non_pusher][2],
        final_tol=0.015,
    )
    if runner.ended:
        return

    runner.deposit_one(non_pusher, basin_xy[non_pusher][2], b_3[non_pusher])
    if runner.ended:
        return
    runner.pick_one(pusher, gem_xy[pusher][2], d_3[pusher])
    if runner.ended:
        return

    np_ex, np_ey = exit_xy[non_pusher]
    np_yaw = math.pi if np_ex + 0.40 > tm.x_max - 0.16 else 0.0
    np_reach = 0.36 if np_yaw == 0.0 else 0.45
    runner.call({non_pusher: {"action": "tool", "z": CARRY_Z, "reach": np_reach}}, budget_s=3.0)
    runner.move_pair_to(
        b_3[pusher][:2] if pusher == "fire" else (np_ex, np_ey),
        b_3[pusher][2] if pusher == "fire" else np_yaw,
        b_3[pusher][:2] if pusher == "water" else (np_ex, np_ey),
        b_3[pusher][2] if pusher == "water" else np_yaw,
        final_tol=0.015,
        reach_fire=NOMINAL_REACH if pusher == "fire" else np_reach,
        reach_water=NOMINAL_REACH if pusher == "water" else np_reach,
    )
    if runner.ended:
        return
    runner.deposit_one(pusher, basin_xy[pusher][2], b_3[pusher])
    if runner.ended:
        return
    runner.park_exit(pusher, exit_xy[pusher])

    # Simultaneous exit dwell (>= 0.50 s).
    for _ in range(4):
        if runner.ended:
            break
        runner.drive_exact("fire", (exit_xy["fire"][0], exit_xy["fire"][1], np_yaw if non_pusher == "fire" else (math.pi if exit_xy["fire"][0] + 0.40 > tm.x_max - 0.16 else 0.0)), pos_tol=0.05, yaw_tol=0.08, max_tries=1)
        runner.drive_exact("water", (exit_xy["water"][0], exit_xy["water"][1], np_yaw if non_pusher == "water" else (math.pi if exit_xy["water"][0] + 0.40 > tm.x_max - 0.16 else 0.0)), pos_tol=0.05, yaw_tol=0.08, max_tries=1)
        runner.hold_both(1.0)
