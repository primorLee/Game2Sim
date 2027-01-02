"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import Game

LONGEST_S = 900.0      # own limit on simulated time, in case the clock of the round is switched off


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    if len(set(lay["queue"])) != 5 or lay["queue"][2] != "I":
        problems.append(f"the queue {lay['queue']} is not five different pieces with the I piece third")
    moves = [(n, *lay["places"][n]) for n in lay["queue"]]
    late = L.play(lay["stack"], moves[:2] + moves[3:] + [moves[2]])
    early = L.play(lay["stack"], moves)
    if late != [0, 0, 0, 0, 4]:
        problems.append(f"with the I piece last the lines clear as {late}")
    if early is None or sum(early) != 4 or max(early) == 4:
        problems.append(f"with the I piece third the lines clear as {early}")
    stands = L.all_stands(lay)
    for name, pose in stands.items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    for a in stands:
        for b in stands:
            if a == b:
                continue
            for p in L.poses_along(stands[a], L.route(stands[a], stands[b])):
                hit = L.base_hits(*p, margin=0.0)
                if hit:
                    problems.append(f"the base touches the {hit} on the way from {a} to {b}")
                    break
    way = sum(math.hypot(p["x"] - 3.0, p["y"] - L.WELL_Y0) for p in lay["pieces"])
    return {"objects": len(lay["pieces"]), "way_m": round(way, 2), "queue": lay["queue"], "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout["stack"], self.layout["queue"], rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.free = [p["name"] for p in self.layout["pieces"]]       # the pieces that are not locked yet
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.free}
        self.well = {n: D.Held(start_s=0.5) for n in self.free}      # the lock delay
        self.hold = {n: D.Held(start_s=0.5) for n in self.free}
        self.button = D.Held(start_s=0.05, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(float(v), 3) for v in self.sim.base_pose()],
            "pieces": {n: [round(float(v), 3) for v in (*self.sim.piece_pos(n), self.sim.piece_yaw(n))] for n in self.free},
            "stack": [list(c) for c in self.layout["stack"]],
            "queue": self.layout["queue"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        return {"clock_s": round(g.seconds, 1), "round_s": g.number["round_s"], "score": int(g.score), "goal": g.number["goal"],
                "lines": g.lines, "started": g.started, "queue": list(g.queue), "hold": g.hold,
                "board": ["".join({"stack": "#"}.get(g.board.get((c, r)), g.board.get((c, r), ".")) for c in range(10)) for r in reversed(range(8))]}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        if self.button.step(dt, D.pressed(sim.button_depth())) == "began":
            g.happen("start_pressed")
        for n in list(self.free):
            pos = sim.piece_pos(n)
            held = sim.held(n)
            change = self.grip[n].step(dt, held and pos[2] > L.WELL_Z + L.THICK / 2 + 0.03)
            if change == "began":
                g.happen("picked_up", piece=n)
            elif change == "ended":
                g.happen("dropped" if D.on_floor(pos) else "let_go", piece=n)
            # a piece locks once it has lain flat and square in the grid, let go of and at rest, for the lock delay
            lies = not held and sim.piece_speed(n) < 0.02 and sim.piece_up(n) > 0.995
            cells = D.cells_of(n, pos, sim.piece_yaw(n)) if lies else None
            if self.well[n].step(dt, cells is not None) == "began":
                before = g.left
                g.happen("rests_in_well", piece=n, cells=cells)
                if g.left < before:
                    self.free.remove(n)
                    sim.take_away(n)
                    sim.show_board(g.board)
            if self.hold[n].step(dt, lies and D.on_hold(pos)) == "began":
                g.happen("rests_on_hold", piece=n)
        if self.record is not None and round(sim.t / dt) % 5 == 0:
            self.record(self, sim)
        if sim.t >= LONGEST_S and not g.over:
            g.end("own_time_limit", timed_out=True, why=f"stopped after {LONGEST_S} s of simulated time")


def run(plan, seed, rules_off=(), look=False, record=None):
    from env.skills import RoundOver
    from policies import plans

    task = Task(seed, rules_off, look=look, record=record)
    try:
        getattr(plans, plan)(task)
        # a plan that has finished stands still until the round ends
        while not task.game.over:
            task.skills.tick()
    except RoundOver:
        pass
    g = task.game
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": g.seconds,
        "source_score": g.score,                                                     # the points of the game
        "benchmark_score": round(100.0 * min(1.0, g.score / g.number["goal"]), 2),   # the share of the goal, 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": "stopped by our own limit of simulated time" if g.reason == "own_time_limit" else "",
    }
