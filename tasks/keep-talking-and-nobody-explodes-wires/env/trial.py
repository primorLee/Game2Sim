"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env import detect as D
from env import layout as L
from env import rules as R
from env.rules import Game

MAX_POINTS = 5          # five modules disarmed
LONGEST_S = 600.0      # own limit on simulated time, in case a plan never ends. The countdown ends the round before


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    odd = R.serial_odd(lay["serial"])
    for k, m in enumerate(lay["modules"]):
        if not 3 <= len(m["colors"]) <= 6 or len(m["positions"]) != len(m["colors"]):
            problems.append(f"module {k + 1} has {len(m['colors'])} wires")
        if len(set(m["positions"])) != len(m["positions"]):
            problems.append(f"module {k + 1} has two leads on one position")
    stands = L.all_stands()
    for name, pose in stands.items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    for a in stands:
        for b in stands:
            if a != b:
                for p in L.poses_along(stands[a], L.route(stands[a], stands[b])):
                    hit = L.base_hits(*p, margin=0.0)
                    if hit:
                        problems.append(f"the base touches the {hit} on the way from {a} to {b}")
                        break
    matters = sum(L.sensitive(m["colors"]) for m in lay["modules"]) if odd else 0
    if seed < L.DECLARED and matters < 3:
        problems.append("the serial clause matters in fewer than three modules")
    return {"objects": sum(len(m["colors"]) for m in lay["modules"]), "way_m": 0.0, "serial": lay["serial"],
            "serial_matters_in": matters, "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the bomb shows a player.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # imported here, so that describe() and the tests work without the simulator
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.game = Game(self.layout["serial"], self.layout["modules"], rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.cut = {key: False for key in self.sim.leads}
        self.reading = D.Held(start_s=1.0, end_s=0.0)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "serial": self.layout["serial"],
            "modules": [{"positions": m["positions"], "colors": m["colors"]} for m in self.layout["modules"]],
        }

    # --- what the bomb shows, and what a player can see ---
    def hud(self):
        g = self.game
        return {"time_left_s": round(g.remaining(), 1), "strikes": g.strikes, "strike_limit": g.number["strike_limit"],
                "modules_disarmed": [k + 1 for k, d in enumerate(g.disarmed) if d], "score": g.score,
                "serial": g.serial if g.serial_seen else None,
                "wires": [[c for c in m["colors"]] for m in self.layout["modules"]],
                "cut": [[w + 1 for w in sorted(c)] for c in g.cut]}

    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        looking = self.skills.action == "looking"
        if self.reading.step(dt, D.reads_serial(sim.base_pose(), looking)) == "began":
            g.happen("serial_read", serial=g.serial)
        for (k, w), done in self.cut.items():
            if not done and D.pulled(sim.lead_lift(k, w)):
                self.cut[(k, w)] = True
                g.happen("wire_pulled", module=k + 1, wire=w + 1, color=self.layout["modules"][k]["colors"][w])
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
        while not task.game.over:          # a plan that has finished stands still until the round ends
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
        "source_score": sum(g.disarmed),                              # modules disarmed: the lights the bomb shows
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),    # own: 20 points per module disarmed
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
