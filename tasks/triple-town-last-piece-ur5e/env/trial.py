"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import COLS, ROWS, Game, kind

LONGEST_S = 900.0      # own limit on simulated time, in case the clock of the round is switched off


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    if sorted(lay["win"]) != sorted(lay["lose"]) or sum(a != b for a, b in zip(lay["win"], lay["lose"])) != 2:
        problems.append("the two plans do not lay the same pieces on the same cells with two of them exchanged")
    if not L.play(lay["board"], list(zip(lay["deal"], lay["win"]))).completed:
        problems.append("the winning order builds no hut")
    if L.play(lay["board"], list(zip(lay["deal"], lay["lose"]))).completed:
        problems.append("the losing order builds a hut")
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
    way = sum(math.hypot(p["x"] - 3.0, p["y"] - L.BOARD_Y0) for p in lay["tray_pieces"])
    return {"objects": len(lay["board"]) + len(lay["deal"]), "way_m": round(way, 2), "deal": lay["deal"], "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout["board"], self.layout["deal"], L.spares(), rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.names = [p[0] for p in L.pieces(self.layout)]
        self.free = self.layout["deal"] + self.layout["supply"]      # the pieces that do not lie on the board yet
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.names}
        self.rest = {n: D.Held(start_s=0.3) for n in self.free}
        self.off_cell = {n: D.Held(start_s=0.1) for n in self.names}
        self.button = D.Held(start_s=0.05, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(float(v), 3) for v in self.sim.base_pose()],
            "pieces": {n: [round(float(v), 3) for v in (*self.sim.piece_pos(n), self.sim.piece_yaw(n))] for n in self.free},
            "board": {f"{c},{r}": n for (c, r), n in sorted(self.layout["board"].items())},
            "deal": list(self.layout["deal"]),
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        kinds = g.kinds()
        return {"clock_s": round(g.seconds, 1), "round_s": g.number["round_s"], "score": int(g.score), "goal": "one hut",
                "started": g.started, "huts": g.huts, "dealt_now": kind(g.deal[0]) if g.deal else None, "deal": [kind(n) for n in g.deal],
                "board": [" ".join(kinds.get((c, r), "-") for c in range(COLS)) for r in reversed(range(ROWS))]}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        if self.button.step(dt, D.pressed(sim.button_depth())) == "began":
            g.happen("start_pressed")
        where = {n: c for c, n in g.board.items()}
        for n in self.names:
            pos = sim.piece_pos(n)
            if pos[0] < -10:                   # it waits outside the room
                continue
            held = sim.held(n)
            change = self.grip[n].step(dt, held and pos[2] > L.BOARD_Z + 0.03)
            if change == "began":
                g.happen("picked_up", piece=n)
            elif change == "ended":
                g.happen("dropped" if D.on_floor(pos) else "let_go", piece=n)
            if n in where:
                if self.off_cell[n].step(dt, D.moved(pos, where[n])) == "began":
                    g.happen("left_its_cell", piece=n)
            elif n in self.rest:
                # a piece is laid once it has stood in a cell, upright, let go of, and at rest. Before the start nothing counts
                stands = g.started and not held and sim.piece_speed(n) < 0.02 and sim.piece_up(n) > 0.995
                cell = D.cell_of(pos, sim.piece_yaw(n)) if stands else None
                if self.rest[n].step(dt, cell is not None) == "began":
                    g.happen("rests_on_cell", piece=n, cell=cell)
        while g.changes:
            sim.merge(*g.changes.pop(0))
        if self.record is not None and round(sim.t / dt) % 5 == 0:
            self.record(self, sim)
        if sim.t >= LONGEST_S and not g.over:
            g.end("own_time_limit", timed_out=True, why=f"stopped after {LONGEST_S} s of simulated time")


def benchmark(g):
    """Our own score from 0 to 100: 100 for a hut, else 8 for each dealt piece laid and 20 for each merge, at most 90."""
    return 100.0 if g.completed else min(90.0, 8.0 * g.laid + 20.0 * g.merges)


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
        "source_score": g.score,         # the points of the game
        "benchmark_score": benchmark(g),
        "start": task.start,
        "events": g.events,
        "notes": "stopped by our own limit of simulated time" if g.reason == "own_time_limit" else "",
    }
