"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import MAX_POINTS, Game

LINK_CHECK_S = 0.1      # how often the links are checked against the stone (own choice)


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = list(L.problems(lay))
    st = L.stands(lay)
    for k, v in st.items():
        if v is None:
            problems.append(f"no pose for {k}")
    if not problems:
        legs = [("start", "pick:0", False, False), ("pick:0", "good:0", True, False), ("good:0", "pick:1", False, False),
                ("pick:1", "good:1", True, False), ("good:1", "sigil", False, False), ("pick:0", "straight:0", True, False),
                ("straight:0", "pick:1", False, False), ("pick:1", "straight:1", True, False), ("straight:1", "sigil", False, False)]
        for a, b, carrying, door in legs:
            if L.route(lay, st[a], st[b], carrying=carrying, through_door=door) is None:
                problems.append(f"no way from {a} to {b}")
        st["door"] = (lay["door_x"], -1.2, math.pi / 2)      # where the shortcut goes before it drives through the doorway
        for k in range(len(lay["connectors"])):
            if L.route(lay, st[f"pick:{k}"], st["door"], carrying=True) is None:
                problems.append(f"no way from pick:{k} to the doorway")
    return {"objects": 3, "problems": problems, "layout": lay,
            "spots": lay["spots"], "block_x": lay["block_x"]}


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        self.names = [f"c{k}" for k in range(len(self.layout["connectors"]))]
        self.game = Game({"emitter": "red"}, {"receiver1": "red", "receiver2": "red"}, self.names, rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.names + ["sigil"]}
        self.cap = {n: D.Held(start_s=0.05, end_s=0.1) for n in self.names}
        self.last_pos = {n: None for n in self.names}
        self.sim.reset(L.START)
        # where each connector stands at the start: the purple barrier sends a connector back there (RULES.md)
        self.start_q = {n: self.sim.data.qpos[self.sim.item_q[n]:self.sim.item_q[n] + 7].copy() for n in self.names}
        self.barred = {}                  # connectors that the barrier made the hand drop, and how long ago they were let go
        self.sim.set_gate(shut=not self.game.gate_open)
        self._gate_drawn = self.game.gate_open
        self.sim.hooks.append(self._after_step)
        self._since_check = 0.0
        self.start = {
            "base": [round(v, 3) for v in self.sim.base_pose()],
            "connectors": {n: [round(v, 3) for v in self.sim.item_pos(n)] for n in self.names},
            "block_x": self.layout["block_x"], "emitter_y": self.layout["emitter_y"],
            "receiver_y": self.layout["receiver_y"], "gate_x": self.layout["gate_x"], "door_x": self.layout["door_x"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g = self.game
        return {"seconds": round(g.seconds, 1), "round_s": g.number["round_s"], "score": int(g.score),
                "lit": sorted(n for n in [*g.connectors, *g.receivers] if g.lit(n)),
                "links": sorted(f"{s}->{t}" for t, s in g.source.items()) + sorted(f"{s}->{r}" for r, s in g.feeds.items()),
                "gate": "open" if g.gate_open else "shut", "sigil": "taken" if g.sigil_taken else "on its plinth"}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        sees, dist = sim.sees, sim.distance
        for n, grip in self.grip.items():
            pos = sim.item_pos(n)
            change = grip.step(dt, sim.held(n) and D.lifted(pos, n))
            if n == "sigil":
                if change == "began":
                    g.happen("sigil_lifted")
                continue
            if change == "began":
                g.happen("picked_up", connector=n)
            # a connector that passes the purple barrier, in the hand (lifted or not) or pushed
            if self.last_pos[n] is not None and D.crossed(self.last_pos[n], pos, self.layout["door_x"]):
                in_hand = bool(grip.on or sim.held(n))
                g.happen("crossed_barrier", connector=n, at=[round(v, 3) for v in pos], held=in_hand)
                if "purple_drops_items" not in g.off:
                    if in_hand:
                        sim.force_open_s = 1.5
                    self.barred[n] = 0.0
            self.last_pos[n] = pos
            if change == "ended" and n in g.holding:
                up = sim.item_up(n)
                if D.upright_on_floor(pos, up):
                    g.happen("set_down", connector=n, at=[round(v, 3) for v in pos])
                else:
                    g.happen("dropped", connector=n, at=[round(v, 3) for v in pos], up=round(float(up), 3))
            if n in self.barred and not grip.on:
                # a connector that the barrier made the hand drop does not stay beyond it: once it lies still, or
                # after 3 s, it goes back to where it stood at the start, as the game returns an item (own choice)
                self.barred[n] += dt
                if (self.barred[n] >= 1.0 and sim.item_speed(n) < 0.05) or self.barred[n] >= 3.0:
                    del self.barred[n]
                    q, v = sim.item_q[n], sim.item_v[n]
                    sim.data.qpos[q:q + 7] = self.start_q[n]
                    sim.data.qvel[v:v + 6] = 0.0
                    self.last_pos[n] = None
                    g.happen("returned_by_barrier", connector=n, at=[round(float(x), 3) for x in self.start_q[n][:3]])
            if self.cap[n].step(dt, D.pressed(sim.cap_depth(n))) == "began":
                g.happen("pressed", connector=n, sees=sees, distance=dist)
        self._since_check += dt
        if self._since_check >= LINK_CHECK_S - 1e-9:
            self._since_check = 0.0
            g.check_links(sees)
        if g.gate_open != self._gate_drawn:
            sim.set_gate(shut=not g.gate_open)
            self._gate_drawn = g.gate_open
        if self.record is not None and round(sim.t / dt) % 5 == 0:
            self.record(self, sim)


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
        notes = "ended by the own round clock"
    return {
        "completed": g.completed,
        "timed_out": g.timed_out,
        "seconds": round(g.seconds, 2),
        "source_score": 1 if g.completed else 0,                   # sigils collected, the only count the game keeps
        "benchmark_score": round(100.0 * g.score / MAX_POINTS, 2),  # own points, see RULES.md, from 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": notes,
    }
