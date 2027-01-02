"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import Game

MAX_POINTS = 7          # 6 parts salvaged into the right receptacle, and the contract met
LONGEST_S = 1000.0     # own limit on simulated time, in case a plan never ends. The shift ends at 900 s before it


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    slots = [f["slot"] for f in lay["parts"]]
    if len(set(slots)) != len(slots):
        problems.append("two parts on one place")
    for f in lay["parts"]:
        stand = L.stand_at("table", f["x"], f["y"])
        reach = math.hypot(f["x"] - stand[0], f["y"] - stand[1])
        if not 0.70 <= reach <= 0.76:
            problems.append(f"{f['name']} is {reach:.2f} m from where the robot stands")
    stands = L.all_stands(lay)
    for name, pose in stands.items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    names = [n for n in stands if n == "start" or n.startswith("table:") or n.endswith(("spot0", "spot5"))]
    for a in names:
        for b in names:
            if a == b:
                continue
            for p in L.poses_along(stands[a], L.route(stands[a], stands[b])):
                hit = L.base_hits(*p, margin=0.0)
                if hit:
                    problems.append(f"the base touches the {hit} on the way from {a} to {b}")
                    break
    way = 0.0
    for f in lay["parts"]:
        wx, wy = L.well_centre(L.PARTS[f["name"]]["goes_to"])
        way += math.hypot(f["x"] - wx, f["y"] - wy)
    return {"objects": len(lay["parts"]), "way_m": round(way, 2), "problems": problems, "layout": lay}


def game_parts():
    return {n: {"goes_to": p["goes_to"], "value": p["value"], "volatile": bool(p.get("volatile"))} for n, p in L.PARTS.items()}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(game_parts(), rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        names = [f["name"] for f in self.layout["parts"]]
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in names}
        self.well = {n: D.Held(start_s=0.3, end_s=0.0) for n in names}
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "parts": {n: [round(v, 3) for v in self.sim.part_pos(n)] for n in names},
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        """The shift clock, the credits, and what the scanner says of each part: its material and where it is."""
        g = self.game
        return {"shift_s": round(g.seconds, 1), "shift_length_s": g.number["shift_s"], "score": int(g.score),
                "credits": int(g.credits), "section_value": int(g.total_value), "quota": g.number["quota"],
                "salvaged_share": round(g.salvaged_share(), 4), "destroyed_value": int(g.destroyed_value),
                "scanner": {n: {"material": L.PARTS[n]["material"], "value": L.PARTS[n]["value"],
                                "in": g.delivered.get(n)} for n in L.NAMES},
                "holding": sorted(g.holding)}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        for n, grip in self.grip.items():
            pos = sim.part_pos(n)
            held = sim.held(n)
            lifted = pos[2] > D.surface_under(pos) + L.half_height(n) + 0.03
            change = grip.step(dt, held and lifted)
            if change == "began":
                g.happen("picked_up", part=n)
            elif change == "ended":
                if D.in_well(pos):
                    pass                  # the well detector below says it
                elif D.on_floor(pos, n):
                    g.happen("dropped", part=n, at=[round(v, 3) for v in pos])
                else:
                    g.happen("put_down", part=n, at=[round(v, 3) for v in pos])
            # in a well: it has to lie there, let go of and at rest, for 0.3 s. Then the receptacle has taken it
            rec = D.in_well(pos)
            there = rec is not None and not held and not grip.on and sim.part_speed(n) < 0.05
            if self.well[n].step(dt, there) == "began":
                g.happen("delivered", part=n, receptacle=rec)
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
        "source_score": int(g.credits),                              # credits of salvage, the count the game keeps
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),  # own points, see RULES.md, from 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
