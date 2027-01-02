"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import Game

MAX_POINTS = 10        # 5 plants planted, 5 attackers defeated
LONGEST_S = 420.0      # own limit on simulated time, in case a plan stalls. The game has no clock


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    order = lay["threat_order"]
    if sorted(order) != list(range(1, L.LANES + 1)) or order == sorted(order):
        problems.append(f"the threat order {order} is not a shuffle of the lanes other than 1..5")
    planted, chosen = L.plant_times(order, [p["y"] for p in lay["pots"]])
    for r, lane in enumerate(order):
        spare = lay["arrive_s"][lane] - planted[r] - L.DEFEAT_S
        if spare < L.MARGIN[0] - 1e-6:
            problems.append(f"lane {lane} leaves the winning plan only {spare:.1f} s")
    stands = L.all_stands(lay)
    for name, pose in stands.items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    names = list(stands)
    for a in names:
        for b in names:
            if a == b:
                continue
            for p in L.poses_along(stands[a], L.route(stands[a], stands[b])):
                hit = L.base_hits(*p, margin=0.0)
                if hit:
                    problems.append(f"the base touches the {hit} on the way from {a} to {b}")
                    break
    return {"objects": len(lay["pots"]), "threat_order": order, "first_arrival_s": min(lay["arrive_s"].values()),
            "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout["entry_s"], rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        names = [p["name"] for p in self.layout["pots"]]
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in names}
        self.rest = {n: D.Held(start_s=0.3, end_s=0.05, on=True) for n in names}   # they rest on the bench at the start
        self.moved = set()           # pots that have been lifted once
        self.planted = {}            # pot: lane
        self.button = D.Held(start_s=0.05, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self._draw()
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "pots": {n: [round(v, 3) for v in self.sim.pot_pos(n)] for n in names},
            "threat_order": self.layout["threat_order"],
            "entry_s": self.layout["entry_s"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        lanes = {}
        for lane in range(1, L.LANES + 1):
            lanes[lane] = {"attacker_cells_from_house": None if lane in g.defeated else g.cells_to_house(lane),
                           "planted": lane in g.shooter, "defeated": lane in g.defeated}
        return {"time_s": round(g.seconds, 1), "sun": g.sun, "sun_on_collector": g.waiting, "plant_cost": g.number["plant_cost"],
                "score": int(g.score), "lanes": lanes, "holding": sorted(g.holding)}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        for n, grip in self.grip.items():
            foot, up = sim.pot_pos(n), sim.pot_up(n)
            held = sim.held(n)
            lifted = foot[2] > L.WORK_Z + 0.03
            if grip.step(dt, held and lifted) == "began":
                self.moved.add(n)
                self.planted.pop(n, None)        # a pot lifted out of a cell can be set into it again
                g.happen("picked_up", pot=n)
            still = (not held) and (not grip.on) and sim.pot_speed(n) < 0.05
            if self.rest[n].step(dt, still) == "began" and n in self.moved:
                lane = D.cell_of(foot, up)
                if lane is not None:
                    if self.planted.get(n) != lane:
                        self.planted[n] = lane
                        g.happen("set_in_cell", pot=n, lane=lane)
                elif D.on_bench(foot, up):
                    g.happen("put_back", pot=n)
                else:
                    g.happen("placed_off_grid", pot=n, at=[round(v, 3) for v in foot], upright=bool(up > 0.95))
        if self.button.step(dt, D.pressed(sim.button_depth("sun"))) == "began":
            g.happen("pressed", button="sun")
        self._draw()
        if self.record is not None and round(sim.t / dt) % 5 == 0:
            self.record(self, sim)
        if sim.t >= LONGEST_S - 1e-9 and not g.over:
            g.end("own_time_limit", timed_out=True, why=f"stopped after {LONGEST_S} s of simulated time")

    def _draw(self):
        """Moves what the game moves and what is only drawn: the attackers, the peas, the sun in the dish."""
        sim, g = self.sim, self.game
        from env.world import PARK

        t = g.seconds
        back = (0.0, 0.0, 0.0, 1.0)      # facing the house, west
        for lane in range(1, L.LANES + 1):
            y = L.LANE_Y[lane - 1]
            p = g.progress(lane)
            wid, pid = sim.walker_m[lane], sim.pea_m[lane]
            if p is None:
                sim.set_mocap(wid, PARK)
                sim.set_mocap(pid, PARK)
                continue
            x = L.ENTRY_X - p * (L.ENTRY_X - L.STOP_X)
            if lane in g.defeated:
                u = min(1.0, (t - g.defeated[lane]) / 1.5)
                if u >= 1.0:
                    sim.set_mocap(wid, PARK)
                else:      # it falls over backwards and sinks into the lawn
                    a = u * math.pi / 2
                    q = (0.0, -math.sin(a / 2), 0.0, math.cos(a / 2))   # turned about y after facing west
                    sim.set_mocap(wid, (x, y, -0.4 * u), q)
                sim.set_mocap(pid, PARK)
                continue
            sway = 0.03 * math.sin(2 * math.pi * t / 1.6)
            sim.set_mocap(wid, (x, y + sway, 0.0), back)
            if lane in g.shooter:
                since = t - max(g.shooter[lane], g.entry[lane])
                f = (since % g.number["pea_every_s"]) / g.number["pea_every_s"]
                cx, cy = L.CELL[lane - 1]
                sx, sz = cx + 0.06, L.WORK_Z + 0.176
                sim.set_mocap(pid, (sx + f * (x - 0.15 - sx), cy, sz + f * (1.2 - sz)))
            else:
                sim.set_mocap(pid, PARK)
        n = min(len(sim.token_m), g.waiting // g.number["sun_value"])
        for k, mid in enumerate(sim.token_m):
            if k < n:
                sx, sy = L.SUN
                a = 2 * math.pi * k / 8
                sim.set_mocap(mid, (sx - 0.2 + 0.05 * math.cos(a) * (k > 0), sy + 0.05 * math.sin(a) * (k > 0), L.WORK_Z + 0.026 + 0.004 * (k % 2)))
            else:
                sim.set_mocap(mid, PARK)


def run(plan, seed, rules_off=(), look=False, record=None):
    from env.skills import RoundOver
    from policies import plans

    task = Task(seed, rules_off, look=look, record=record)
    notes = ""
    try:
        getattr(plans, plan)(task)
        # a plan that has finished stands still until the round ends
        while not task.game.over:
            task.skills.tick()
    except RoundOver:
        pass
    g = task.game
    if g.reason == "own_time_limit":
        notes = "stopped by our own limit of simulated time"
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": round(g.seconds, 2),
        "source_score": 1 if g.completed else 0,                    # levels won, the only count the game keeps here
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),  # own points, see RULES.md, from 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
