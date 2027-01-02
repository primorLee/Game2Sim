"""Plays one trial: the plan moves the robot, the detectors turn motion into events, the rules keep the score.

The runner of the skill calls run() for every plan, every seed, and every condition.
"""

import json
import math
import os
from pathlib import Path

from env.detect import Held, Hits
from env.rules import Game
from policies import plans

LONGEST_S = 900.0  # stops a trial that never ends when our time limit is switched off. Not a rule of the game
DIAL_ON = math.radians(60)   # own choice, RULES.md
TICKET_OUT = 0.04            # m, own choice, RULES.md
BELL_IN = 0.005              # m, own choice, RULES.md
RESTS = 0.05                 # m/s. Slower than this, and let go of, a thing lies somewhere
PLATE_RADIUS = 0.09          # m from the middle of the plate. The plate is 10 cm in radius
SOFTEST_HIT = 0.6            # m/s. Smaller jolts are not reported. Fingers closing on the egg jolt it by 0.4 m/s
ITEM = {"bacon": "bacon", "egg": "egg", "fried": "egg"}  # bodies in the scene, and the item of the order each one is
RECORD_EVERY = 2  # control ticks, so 25 rows per second. Set RECORDINGS to a folder to record, see README.md


def describe(seed):
    """The layout in numbers, without playing it. scan_layouts.py calls this for many seeds."""
    from env.kitchen import Kitchen  # imported here, so that the tests of the rules work without MuJoCo

    k = Kitchen(seed)
    problems = []
    gap = k.plate[1] + 0.10 - (-0.22)  # the plate and the grill must not touch: grill ends at y = -0.22
    if gap > 0:
        problems.append(f"the plate overlaps the grill by {gap * 100:.1f} cm")
    return {"plate": [round(float(v), 3) for v in k.plate], "printer_y": round(float(k.printer[1]), 3),
            "bacon": [round(float(v), 3) for v in k.bacon_in_drawer], "cup": [round(float(v), 3) for v in k.cup_in_drawer],
            "problems": problems, "layout": None}


class Detectors:
    """Turns the state of the kitchen into events for the rules. One detector per thing and event."""

    def __init__(self, k, game):
        from env.kitchen import STEP_S

        self.k, self.game = k, game
        self.ticket = Held(start_s=0.1)
        self.dial = Held(start_s=0.1, end_s=0.1)
        self.bell = Held(start_s=0.02)
        self.grill = {name: Held(start_s=0.05, end_s=0.1) for name in ITEM}
        self.plate = {name: Held(start_s=0.5, end_s=0.1) for name in ITEM}
        self.hits = Hits(STEP_S, least=SOFTEST_HIT)
        self.last_touch = None

    def tell(self, event, **facts):
        self.game.happen(event, **facts)
        while self.game.changes:
            self.k.apply(self.game.changes.pop(0))
            if not self.game.cracked:
                continue
            self.hits.forget()

    def every_step(self):
        """After every step of physics: a fall is over before the next control tick."""
        k = self.k
        if self.game.cracked:
            return
        others = k.touching("egg") - k.finger_geoms
        if others:
            c = next(c for c in k.d.contact[:k.d.ncon] if k.geom["egg"] in (c.geom1, c.geom2) and ({c.geom1, c.geom2} & others))
            self.last_touch = tuple(float(v) for v in c.pos)
        hit = self.hits.step(k.velocity("egg"), bool(others))
        if hit and self.last_touch:
            self.tell("egg hit", speed=round(hit, 3), at=self.last_touch)

    def every_tick(self, dt):
        k = self.k
        if self.ticket.step(dt, k.joint("ticket") >= TICKET_OUT) == "began":
            self.tell("ticket pulled")
        change = self.dial.step(dt, k.joint("dial") >= DIAL_ON)
        if change:
            self.tell("dial on" if change == "began" else "dial off")
        for name, item in ITEM.items():
            if name == "egg" and self.game.cracked and not self.grill[name].on and not self.plate[name].on:
                continue
            change = self.grill[name].step(dt, k.geom["grill"] in k.touching(name))
            if change:
                self.tell("on grill" if change == "began" else "off grill", item=item)
            where = k.pos(name)
            rests = (k.geom["plate"] in k.touching(name) and not k.in_hand(name) and k.speed(name) < RESTS
                     and math.dist(where[:2], k.plate) < PLATE_RADIUS)
            change = self.plate[name].step(dt, rests)
            if change:
                self.tell("on plate" if change == "began" else "off plate", item=item)
        bell_up = k.joint("bell lift") > -0.01
        if self.bell.step(dt, bell_up and k.joint("bell press") >= BELL_IN) == "began":
            self.tell("bell pressed")


def run(plan, seed, rules_off=()):
    from env.kitchen import SUBSTEPS, TICK_S, Kitchen  # imported here, so that describe() and the tests of the rules work without it

    game = Game(rules_off)
    k = Kitchen(seed)
    k.game = game  # what the screen of the game shows, see Kitchen.screen()
    start = k.start()
    look = Detectors(k, game)
    moves = (plan if callable(plan) else getattr(plans, plan))(k)  # the name of a plan, or a policy of your own
    notes, rows, ticks = "", [], 0
    name = plan if isinstance(plan, str) else getattr(plan, "__name__", "policy")
    try:
        while not game.over:
            if game.seconds >= LONGEST_S:
                notes = f"stopped after {LONGEST_S:.0f} s of our own, with the time limit switched off"
                break
            if next(moves, "done") == "done":
                k.arm.command(k.arm.target)  # a finished plan holds still, and the clock runs on
                k.doing = "done"
            for _ in range(SUBSTEPS):
                k.step()
                look.every_step()
                if game.over:
                    break
            look.every_tick(TICK_S)
            game.tick(TICK_S)
            if ticks % RECORD_EVERY == 0:
                rows.append(frame(k, game))
            ticks += 1
        rows.append(frame(k, game))
    finally:
        if os.environ.get("RECORDINGS"):
            save(Path(os.environ["RECORDINGS"]), name, seed, rules_off, game, rows, notes, k)
    return {
        "completed": game.completed,
        "timed_out": game.timed_out,
        "seconds": round(game.seconds, 3),
        "source_score": game.score,
        "benchmark_score": None,
        "start": start,
        "events": game.events,
        "notes": notes,
    }


def frame(k, game):
    """One row of a recording: everything that moves, what the robot is told, what touches what, and what the game shows."""
    return {"t": round(game.seconds, 3), "qpos": [round(float(v), 6) for v in k.d.qpos], "ctrl": [round(float(v), 5) for v in k.d.ctrl],
            "contacts": contacts(k), "score": game.score, "board": list(game.done), "bell": game.bell, "hot": game.grill_hot,
            "doing": k.doing, "food": {item: game.doneness(item) for item in ITEM.values()}, "held": [n for n in ITEM if k.in_hand(n)]}


def contacts(k):
    """Every contact of this moment: the two shapes, by the name of the shape or else of its body, and the normal force in N."""
    import mujoco
    import numpy as np

    m, d = k.m, k.d
    if getattr(k, "shape_names", None) is None:
        k.shape_names = [m.geom(g).name or m.body(m.geom_bodyid[g]).name for g in range(m.ngeom)]
    force, out = np.zeros(6), []
    for i in range(d.ncon):
        c = d.contact[i]
        mujoco.mj_contactForce(m, d, i, force)
        out.append([k.shape_names[c.geom1], k.shape_names[c.geom2], round(float(force[0]), 2)])
    return out


def save(into, plan, seed, rules_off, game, rows, notes, k):
    """Writes the recording, also after a crash: recordings/<plan>-<seed>[-off-<rules>].jsonl.gz, one row per line.
    The first line says what the columns of qpos and ctrl are, and where the cameras are."""
    import gzip

    import mujoco

    m = k.m
    joints = [[m.joint(j).name, int(m.jnt_qposadr[j]), ["free", "ball", "slide", "hinge"][m.jnt_type[j]]] for j in range(m.njnt)]
    cameras = {m.camera(c).name: {"body": m.body(m.cam_bodyid[c]).name, "pos": m.cam_pos[c].round(4).tolist(),
                                  "quat": m.cam_quat[c].round(5).tolist(), "fovy": float(m.cam_fovy[c])} for c in range(m.ncam)}
    actuators = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) or f"actuator {a}" for a in range(m.nu)]

    into.mkdir(parents=True, exist_ok=True)
    off = "-off-" + "-".join(sorted(rules_off)) if rules_off else ""
    head = {"plan": plan, "seed": seed, "rules_off": sorted(rules_off), "completed": game.completed, "timed_out": game.timed_out,
            "seconds": round(game.seconds, 3), "score": game.score, "notes": notes, "events": game.events, "every_s": RECORD_EVERY / 50,
            "joints": joints, "actuators": actuators, "cameras": cameras}
    with gzip.open(into / f"{plan}-{seed}{off}.jsonl.gz", "wt", encoding="utf-8") as file:
        file.write(json.dumps(head, default=float) + "\n")
        for row in rows:
            file.write(json.dumps(row) + "\n")
