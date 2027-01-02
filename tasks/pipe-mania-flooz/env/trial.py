"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import Game

LONGEST_S = 600.0      # own limit on simulated time, in case a plan never ends. Not a rule of the game


def max_points(layout):
    """Our own benchmark score counts one point per piece of the route that the flooz fills, and one for the level."""
    return len(layout["route"]) + 1


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    cells = [tuple(c) for c in lay["route"]]
    if len(set(cells)) != len(cells):
        problems.append("the route visits a cell twice")
    if len(cells) < lay["min_pieces"]:
        problems.append("the route is shorter than the minimum")
    if len(lay["queue"]) > L.QUEUE_MAX:
        problems.append("the queue does not fit into the dispenser")
    if L.late_repeat(lay["pieces"]) < 3:
        problems.append("the first piece does not come again late in the queue, so the decision would not matter")
    for name, pose in all_stands(lay).items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    way = sum(abs(q["x"] - L.cell_xy(*c)[0]) for q, c in zip(lay["queue"], cells))
    return {"objects": len(lay["queue"]), "way_m": round(way, 2), "pieces": lay["pieces"], "problems": problems, "layout": lay}


def all_stands(lay):
    out = {"start": L.START, "valve": L.stand_at(L.VALVE[0])}
    for q in lay["queue"]:
        out[f"rack:{q['id']}"] = L.stand_at(q["x"])
    for c in range(L.COLS):
        out[f"board:col{c}"] = L.stand_at(L.cell_xy(0, c)[0])
    return out


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout, rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.names = [q["id"] for q in self.layout["queue"]] + ["start", "end"]
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.names}
        self.button = D.Held(start_s=0.05, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.yaw0 = {n: self.sim.tile_yaw(n) for n in self.names}
        self.rest_z = {n: self.sim.tile_pos(n)[2] for n in self.names}
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "tiles": {n: [round(v, 3) for v in self.sim.tile_pos(n)] for n in self.names},
            "queue": self.layout["pieces"],
            "start_cell": self.layout["start_cell"], "end_cell": self.layout["end_cell"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        left = g.countdown_left()
        return {"countdown_s": None if math.isinf(left) else round(left, 1), "flowing": g.flowing, "fast": g.fast,
                "filling": list(g.filling_cell()) if g.filling_cell() else None, "fill_progress": round(g.progress, 2),
                "distance_left": g.distance_left(), "points": g.points, "score": g.score,
                "queue": [g.kind[t] for t in g.in_rack], "next_tile": g.in_rack[0] if g.in_rack else None,
                "board": {f"{r},{c}": g.kind.get(t, t) for (r, c), t in sorted(g.board.items())},
                "start_cell": list(g.start_cell), "end_cell": list(g.end_cell),
                "filled": [list(c) for c in g.filled], "holding": sorted(g.holding), "time_s": round(g.seconds, 1)}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        for n, grip in self.grip.items():
            pos = sim.tile_pos(n)
            lifted = pos[2] > self.rest_z[n] + 0.02 if n not in g.holding else True
            change = grip.step(dt, sim.held(n) and lifted)
            if change == "began":
                g.happen("picked_up", tile=n)
            elif change == "ended":
                cell = D.in_cell(pos)
                if cell is not None:
                    turned = D.turned(sim.tile_yaw(n), self.yaw0[n])
                    g.happen("placed_in_cell", tile=n, cell=list(cell), turned=bool(turned > D.TURN_LIMIT),
                             yaw_deg=round(math.degrees(turned), 1))
                elif D.on_floor(pos):
                    g.happen("dropped", tile=n, at=[round(v, 3) for v in pos])
                else:
                    g.happen("put_down", tile=n, at=[round(v, 3) for v in pos])
                self.rest_z[n] = pos[2]
        if self.button.step(dt, D.pressed(sim.button_depth("valve"))) == "began":
            g.happen("pressed", button="valve")
        g.tick(dt)
        if self.record is not None and round(sim.t / dt) % 5 == 0:
            self.record(self, sim)
        if sim.t >= LONGEST_S and not g.over:
            g.end("own_time_limit", timed_out=True, why=f"stopped after {LONGEST_S} s of simulated time")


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
    route = {tuple(c) for c in task.layout["route"]}
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": g.seconds,
        "source_score": g.points,                          # the points of the game, see RULES.md G6 to G9
        "benchmark_score": round(100.0 * (len([c for c in g.filled if c in route]) + (1 if g.completed else 0))
                                 / max_points(task.layout), 2),   # own, from 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
