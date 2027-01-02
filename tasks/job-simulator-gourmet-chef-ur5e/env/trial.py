"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import Game

MAX_POINTS = 6          # 4 items on the tray, the patty cooked, the order served
LONGEST_S = 900.0      # own limit on simulated time, in case a plan never ends. The customer leaves at 600 s before it


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    slots = [f["slot"] for f in lay["food"]]
    if len(set(slots)) != len(slots):
        problems.append("two foods on one place")
    if len(set(lay["order"])) != 4 or not set(lay["order"]) <= set(L.NAMES):
        problems.append(f"the order {lay['order']} is not a bun, a patty, and two toppings")
    for f in lay["food"]:
        stand = L.stand_at("pantry", f["x"], f["y"])
        reach = math.hypot(f["x"] - stand[0], f["y"] - stand[1])
        if not 0.70 <= reach <= 0.76:
            problems.append(f"{f['name']} is {reach:.2f} m from where the robot stands")
    for name, pose in L.all_stands(lay).items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    stands = L.all_stands(lay)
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
    way = sum(math.hypot(f["x"] - L.TRAY[0], f["y"] - L.TRAY[1]) for f in lay["food"] if f["name"] in lay["order"])
    return {"objects": len(lay["food"]), "way_m": round(way, 2), "order": lay["order"], "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout["order"], rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        names = [f["name"] for f in self.layout["food"]]
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in names}
        self.tray = {n: D.Held(start_s=0.3, end_s=0.0) for n in names}
        self.button = {n: D.Held(start_s=0.05, end_s=0.1) for n in ("stove", "bell")}
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "food": {n: [round(v, 3) for v in self.sim.food_pos(n)] for n in names},
            "order": self.layout["order"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        return {"ticket": list(g.order), "waiting_s": round(g.seconds, 1), "patience_s": g.number["patience_s"],
                "score": int(g.score), "stove": "on" if g.stove_on else "off", "patty": g.doneness["patty"],
                "on_tray": sorted(g.on_tray), "holding": sorted(g.holding)}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        # first what the food does on the griddle in the step that has passed, with the stove as it was
        griddle = [n for n in self.grip
                   if D.on_griddle(sim.food_pos(n), n) and sim.food_up(n) > 0.95 and sim.touches_geom(n, "griddle")]
        g.tick(dt, griddle)
        # then the events of this step: hands, tray, buttons
        for n, grip in self.grip.items():
            pos = sim.food_pos(n)
            held = sim.held(n)
            lifted = pos[2] > L.COUNTER_Z + L.half_height(n) + 0.03
            change = grip.step(dt, held and lifted)
            if change == "began":
                g.happen("picked_up", food=n)
            elif change == "ended":
                if D.on_tray(pos, n):
                    pass                  # the tray detector below says it
                elif D.on_griddle(pos, n):
                    g.happen("placed_on_griddle", food=n)
                elif D.on_floor(pos, n):
                    g.happen("dropped", food=n, at=[round(v, 3) for v in pos])
                else:
                    g.happen("put_down", food=n, at=[round(v, 3) for v in pos])
            # on the tray: it has to rest there, let go of, for 0.3 s. It is off at once when a finger
            # holds it again or it leaves the tray
            resting = sim.food_speed(n) < 0.05 and sim.food_up(n) > 0.95
            there = D.on_tray(pos, n) and not held and not grip.on
            t = self.tray[n].step(dt, there and (resting or self.tray[n].on))
            if t == "began":
                g.happen("placed_on_tray", food=n)
            elif t == "ended":
                g.happen("taken_off_tray", food=n)
        for n, b in self.button.items():
            if b.step(dt, D.pressed(sim.button_depth(n))) == "began":
                g.happen("pressed", button=n)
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
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": g.seconds,
        "source_score": 1 if g.completed else 0,                  # orders served, the only count the game keeps
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),  # own points, see RULES.md, from 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
