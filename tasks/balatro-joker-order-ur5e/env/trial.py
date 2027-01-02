"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import math

from env import detect as D
from env import layout as L
from env.rules import JOKERS, Game

LONGEST_S = 900.0      # own limit on simulated time, in case the clock of the round is switched off


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    lay = L.plan(seed)
    problems = []
    right, goal = sorted(lay["tray"], key=L.multiplies), lay["goal"]
    if len(set(lay["hand"])) != 8 or len(lay["three"]) != 3:
        problems.append(f"the hand {lay['hand']} is not eight cards with three of one rank")
    told = {"right": L.chips(lay["three"], right), "as on the tray": L.chips(lay["three"], lay["tray"]),
            "with the discarded card": L.chips(lay["three"] + lay["discarded"], lay["tray"])}
    if not told["as on the tray"] < goal <= min(told["right"], told["with the discarded card"]):
        problems.append(f"the blind of {goal} does not tell the plans apart: {told}")
    other = L.best_wrong(lay["hand"], lay["tray"], lay["times"])
    if other >= goal:
        problems.append(f"another hand gives {other} chips with the Jokers in a wrong order")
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
    way = sum(math.hypot(p["x"] - 3.0, p["y"] - L.TABLE[2]) for p in lay["items"])
    return {"objects": len(lay["items"]), "way_m": round(way, 2), "goal": goal, "chips": told, "problems": problems, "layout": lay}


def says(joker):
    """What a Joker does, as its card says it."""
    kind, by, needs = JOKERS[joker]
    return (f"+{by} mult" if kind == "add" else f"x{by} mult") + (f" if the played hand contains {'a pair' if needs == 'pair' else needs}" if needs else "")


class Task:
    """The running task, as a plan sees it. `skills` moves the robot. `hud()` is what the screen of the game shows.

    Everything else here is true state, which only the scripted plans of this folder read (see README).
    """

    def __init__(self, seed, rules_off=(), look=False, record=None):
        from env.sim import Sim           # the simulator is imported here, so that describe() and the tests work without it
        from env.skills import Skills

        self.seed = seed
        self.layout = L.plan(seed)
        lay = self.layout
        self.game = Game(lay["hand"], lay["tray"], lay["discarded"], lay["goal"], rules_off)
        self.sim = Sim(self.layout, look=look)
        self.skills = Skills(self.sim, self.game)
        self.record = record
        self.items = [p["name"] for p in lay["items"]]
        self.grip = {n: D.Held(start_s=0.2, end_s=0.3) for n in self.items}
        self.rest = {n: D.Held(start_s=0.5, end_s=0.1) for n in self.items}    # lying on a place of the card table
        self.slot = {}                                                         # and on which one
        self.button = D.Held(start_s=0.05, end_s=0.1)
        self.sim.reset(L.START)
        self.sim.hooks.append(self._after_step)
        self.start = {
            "base": [round(float(v), 3) for v in self.sim.base_pose()],
            "items": {n: [round(float(v), 3) for v in (*self.sim.item_pos(n), self.sim.item_yaw(n))] for n in self.items},
            "hand": lay["hand"], "tray": lay["tray"], "discarded": lay["discarded"], "blind": lay["goal"],
        }

    # --- what the screen of the game shows, and what a player knows ---
    def hud(self):
        g, lay = self.game, self.layout
        return {"clock_s": round(g.seconds, 1), "round_s": g.number["round_s"], "score": int(g.score), "blind": g.number["goal"],
                "ante": lay["ante"], "blind_name": lay["blind"], "hands_left": g.hands_left,
                "hand": list(lay["hand"]), "joker_tray": list(lay["tray"]), "discarded": list(lay["discarded"]),
                "joker_effects": {j: says(j) for j in lay["tray"]},
                "played": list(g.play), "joker_slots": list(g.row), "poker_hand": g.hand_name, "chips": g.chips, "mult": g.mult}

    # --- the detectors and the rules, after every control step ---
    def _after_step(self, sim):
        g, dt = self.game, 0.01
        g.tick(dt)
        for n in self.items:
            pos = sim.item_pos(n)
            held = sim.held(n)
            change = self.grip[n].step(dt, held and pos[2] > L.REST_Z + 0.03)
            if change == "began":
                g.happen("picked_up", item=n)
            elif change == "ended":
                g.happen("dropped" if D.on_floor(pos) else "let_go", item=n)
            # a card counts once it has lain flat and straight on its stand, let go of and at rest
            lies = not held and sim.item_speed(n) < 0.02 and sim.item_up(n) > 0.995
            slot = D.slot_of(pos, sim.item_yaw(n)) if lies else None
            change = self.rest[n].step(dt, slot is not None)
            if change == "began":
                self.slot[n] = slot
                g.happen("lies_in_slot", item=n, row=slot[0], slot=slot[1])
            elif change == "ended":
                row, k = self.slot.pop(n)
                g.happen("left_slot", item=n, row=row, slot=k)
        # the button comes last, so that a card that has come to rest in this very step is played too
        if self.button.step(dt, D.pressed(sim.button_depth())) == "began":
            g.happen("play_pressed")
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
        "source_score": g.score,                                                     # the chips of the hand, chips x mult
        "benchmark_score": round(100.0 * min(1.0, g.score / g.number["goal"]), 2),   # the share of the blind, 0 to 100
        "start": task.start,
        "events": g.events,
        "notes": "stopped by our own limit of simulated time" if g.reason == "own_time_limit" else "",
    }
