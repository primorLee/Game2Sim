"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

from env import detect as D
from env import layout as L
from env.rules import Game, expired

MAX_POINTS = L.ENTRANTS     # one point for each entrant processed correctly
LONGEST_S = 700.0           # own limit on simulated time, in case a plan never ends. The booth closes at 480 s before it


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    es = lay["entrants"]
    n_exp = sum(expired(e["expires"], lay["date"]) for e in es)
    n_ban = sum(e["country"] == lay["banned"] for e in es)
    if n_exp != L.EXPIRED:
        problems.append(f"{n_exp} expired passports instead of {L.EXPIRED}")
    if any(e["country"] == lay["banned"] and expired(e["expires"], lay["date"]) for e in es):
        problems.append("a passport of the banned country is also expired")
    if not 1 <= n_ban <= 2:
        problems.append(f"{n_ban} entrants of the banned country")
    if len({e["name"] for e in es}) != len(es):
        problems.append("two entrants with the same name")
    for name, pose in L.all_stands(lay).items():
        hit = L.base_hits(*pose)
        if hit:
            problems.append(f"the base touches the {hit} at {name}")
    return {"objects": len(es) + 2, "expired": n_exp, "banned": n_ban, "date": lay["date"], "problems": problems, "layout": lay}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the booth shows, and
    `document()` is the data page of the passport in the booth, as a player reads it.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        lay = self.layout
        self.game = Game(lay["date"], lay["banned"], lay["entrants"], rules_off)
        self.sim = Sim(lay, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.names = list(self.sim.obj)
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.names}
        self.back = D.Held(start_s=0.5, end_s=0.0)
        self.stamp_touch = {k: D.Held(start_s=0.1, end_s=0.1) for k in lay["stamps"]}
        self.face = {k: self.sim.geom(f"stamp_{k}_face") for k in lay["stamps"]}
        self.mark = {(e["n"], k): self.sim.geom(f"mark{e['n']}_{k}") for e in lay["entrants"] for k in lay["stamps"]}
        self.bar_open = D.Held(start_s=0.1, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "date": lay["date"], "banned": lay["banned"],
            "entrants": [[e["country"], e["expires"]] for e in lay["entrants"]],
            "stamps": {k: [round(v, 3) for v in self.sim.pos(f"stamp_{k}")] for k in lay["stamps"]},
        }

    # --- what the booth shows, and what a player knows ---
    def hud(self):
        g = self.game
        return {"date": g.date, "bulletin": {"banned_nationality": g.banned, "expired_passports": "deny"},
                "clock_s": round(g.seconds, 1), "shift_s": g.number["shift_s"], "credits": g.credits,
                "citations": g.citations, "processed": len(g.done), "entrants": len(g.entrants),
                "entrant_in_booth": g.current, "holding": sorted(g.holding), "score": g.score}

    def document(self):
        """The data page of the passport in the booth, or None when no passport is in the booth."""
        n = self.game.current
        if n is None:
            return None
        e = self.layout["entrants"][n]
        return {"entrant": n, "name": e["name"], "nationality": e["country"], "expires": e["expires"], "number": e["number"]}

    # --- the detectors and the rules, after every control step ---
    def _pressed(self, sim, kind, entrant):
        """A stamp counts when the hand holds it upright and presses its face on the passport, which lies flat on the pad."""
        name, paper = f"stamp_{kind}", f"passport{entrant}"
        return (sim.held(name) and sim.up(name) > 0.95 and D.on_pad(sim.pos(paper)) and sim.up(paper) > 0.95
                and abs(sim.pos(name)[2] - sim.pos(paper)[2] - L.PASSPORT[2]) < 0.005
                and sim.press_force(self.face[kind], paper) >= D.PRESS_N)

    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        n = g.arrival_due()
        if n is not None:
            e = self.layout["entrants"][n]
            x, y, yaw = L.inbound_pose(e)
            sim.set_pose(f"passport{n}", x, y, L.COUNTER_Z + L.TRAY_T + L.PASSPORT[2] + 0.001, yaw)
            g.happen("arrived", entrant=n)
        for name, grip in self.grip.items():
            pos = sim.pos(name)
            # a passport is measured at its centre, 5 mm over what it lies on, a stamp at its foot
            lifted = pos[2] > (L.COUNTER_Z + 0.03 + L.PASSPORT[2] if name.startswith("passport") else L.BAR_TOP + 0.015)
            change = grip.step(dt, sim.held(name) and lifted)
            if change == "began":
                g.happen("picked_up", thing=name)
            elif change == "ended":
                if D.on_floor(pos):
                    g.happen("dropped", thing=name, at=[round(v, 3) for v in pos])
                else:
                    g.happen("put_down", thing=name, at=[round(v, 3) for v in pos])
        cur = g.current
        for k, touch in self.stamp_touch.items():
            on = cur is not None and self._pressed(sim, k, cur)
            if touch.step(dt, on) == "began":
                g.happen("stamped", entrant=cur, stamp=k)
                sim.model.geom_rgba[self.mark[(cur, k)], 3] = 1.0       # the mark shows on every camera from now on. It has no contact
        if self.bar_open.step(dt, sim.bar_out() >= L.BAR_OPEN) == "began":
            g.happen("stamp_bar_open")
        if cur is not None:
            name = f"passport{cur}"
            pos = sim.pos(name)
            there = D.in_return_tray(pos) and not self.grip[name].on and not sim.held(name) and sim.speed(name) < 0.05
            if self.back.step(dt, there) == "began":
                self.back.step(dt, False)          # ready for the next entrant
                self.back.on = False
                g.happen("handed_back", entrant=cur)
                turn = len(g.done)
                approved = {k: "approve" in g.stamps.get(k, ()) for k in g.done}
                sim.person_goal = {e["n"]: L.person_goal(e["n"], turn, approved) for e in self.layout["entrants"]}   # the queue moves up
                x, y, yaw = L.park_pose(cur)
                sim.set_pose(name, x, y, L.PASSPORT[2] + 0.001, yaw)       # the entrant takes it and walks on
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
        "source_score": g.credits,                                  # credits of the shift, as the game pays them
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),  # own: share of entrants processed correctly
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
