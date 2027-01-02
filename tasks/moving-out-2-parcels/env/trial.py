"""Run from a fixture card, or control the robot through the public Session."""

import json
from pathlib import Path

from policies.plans import actions

from .layout import layout
from .rules import Rules


def default():
    meta = json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())
    return meta["scenario"], meta["arm"]


class Session:
    def __init__(self, seed, rules_off=(), observe=None, config=None):
        import mujoco as mj

        from .control import Controller
        from .scene import build

        kind, name = config or default()
        self.mj = mj
        self.kind = kind
        self.card = layout(seed, kind)
        self.g = Rules(kind, self.card, rules_off)
        self.m = m = build(name, kind, self.card)
        self.robot = Controller(m, name, kind == "warehouse")
        self.d = self.robot.d
        self.observe = observe
        self.action = ("reset",)
        self.jaws = {m.body("jaw0").id, m.body("jaw1").id}
        self.bodies = [
            m.body("item" + str(i)).id for i in range(len(self.card["items"]))
        ]
        self.tools = {
            m.body(v).id: k
            for k, v in [("push", "cover"), ("pull", "drawer"), ("press", "switch")]
        }
        if kind == "plant":
            self.tools[m.body("assembler").id] = "assemble"
        self.ids = {k: m.joint(k).qposadr[0] for k in self.tools.values()}
        self.drawer_touch = False
        self.renderer = None
        self.itemset = set(self.bodies)
        self.surface = m.geom("surface").id

        if observe:
            observe(self)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        if self.renderer:
            self.renderer.close()

    def detect(self):
        m, d, g = self.m, self.d, self.g
        carried = {}
        held = set()
        supported = set()
        touch = {}
        delivered = set()

        for idx, (a, b) in enumerate(d.contact.geom):
            addr = d.contact.efc_address[idx]
            if addr < 0 or d.efc_force[addr] < 0.005:
                continue
            A, B = m.geom_bodyid[a], m.geom_bodyid[b]
            if a == self.surface:
                supported.add(B)
            if b == self.surface:
                supported.add(A)
            if A in self.jaws or B in self.jaws:
                if B in self.jaws:
                    A, B = B, A
                if B in self.tools:
                    touch.setdefault(self.tools[B], set()).add(A)
                if B in self.itemset:
                    carried.setdefault(B, set()).add(A)
            if A in self.itemset and B != 0:
                held.add(A)
            if B in self.itemset and A != 0:
                held.add(B)
            if self.kind == "plant":
                if A == m.body("output").id:
                    delivered.add(B)
                if B == m.body("output").id:
                    delivered.add(A)
        if len(touch.get("pull", ())) == 2 and d.qpos[self.ids["pull"]] < 0.013:
            self.drawer_touch = True
        if (
            self.drawer_touch
            and len(touch.get("pull", ())) == 2
            and d.qpos[self.ids["pull"]] > 0.043
        ):
            g.mechanism("pull")
        if "push" in touch and d.qpos[self.ids["push"]] > 0.075:
            g.mechanism("push")
        for key in ("press", "assemble"):
            if key not in self.ids:
                continue
            z = d.qpos[self.ids[key]]
            if z < 0.002:
                g.down.discard(key)
            if key in touch and z > 0.006 and key not in g.down:
                g.down.add(key)
                g.button(key)
                if g.end != "playing":
                    return
        placed = []
        for i, b in enumerate(self.bodies):
            x, y, z = d.xpos[b]
            if len(carried.get(b, ())) == 2 and z > 0.103 and g.flags_ready():
                if i not in g.lifted:
                    g.lifted.add(i)
                    g.event("lift", item=i)
                    g.drive_start[i] = False
                if self.kind == "warehouse":
                    if d.qpos[0] < 0.07:
                        g.drive_start[i] = "loading"
                    if d.qpos[0] > 0.48 and g.drive_start.get(i) == "loading":
                        g.drive_start[i] = True
            if b not in supported or b in held or i not in g.lifted:
                continue
            if (
                abs(z - 0.025) > 0.002
                or d.xmat[b, 8] < 0.992
                or max(abs(d.cvel[b, 3:])) > 0.018
                or max(abs(d.cvel[b, :3])) > 0.15
            ):
                continue
            for j, (u, v) in enumerate(self.card["dest"]):
                if abs(x - u) < 0.006 and abs(y - v) < 0.006:
                    placed.append((i, j))
        g.settle(placed)
        if self.kind == "plant" and g.fired and g.tick >= g.ready:
            d.ctrl[-1] = 0.103
            done = all(
                m.body("belt" + str(i)).id in delivered
                and d.body("belt" + str(i)).xpos[1] < 0.27
                and max(abs(d.body("belt" + str(i)).cvel)) < 0.025
                for i in range(2)
            )
            g.output = g.output + 1 if done else 0
            if g.output >= 8:
                g.belts = 2
                g.finish("complete")

    def advance(self, tool, *args):
        if self.g.end != "playing":
            raise RuntimeError("episode ended")
        if tool == "submit":
            self.g.finish("incomplete")
            if self.observe:
                self.observe(self)
            return
        if tool not in ("wait", "drive", "move", "grip"):
            raise ValueError(tool)
        import math

        if not all(math.isfinite(x) for x in args):
            raise ValueError("finite action required")
        self.action = (tool, *args)
        g = self.g
        g.event(tool, args=args)
        for _ in getattr(self.robot, tool)(*args):
            g.tick += 1
            if g.tick % 2 == 0:
                self.detect()
            g.timeout()
            if self.observe:
                self.observe(self)
            if g.end != "playing":
                break

    def picture(self, camera="main"):
        # A camera read must not advance or perturb the trajectory.
        if self.renderer is None:
            self.renderer = self.mj.Renderer(self.m, height=720, width=1280)
        self.renderer.update_scene(self.d, camera=camera)
        return self.renderer.render()

    def observation(self):
        return {
            **self.display(),
            "main": self.picture(),
            "wrist": self.picture("wrist"),
            "joints": self.d.qpos[: self.robot.n].copy(),
        }

    def display(self):
        return {
            "score": self.g.score(),
            "progress": self.g.progress(),
            "time": self.g.tick / 100,
            "status": self.g.end,
            "remaining": max(0, 78 - self.g.tick / 100)
            if self.kind == "warehouse"
            else None,
            "inventory": (
                self.g.plates_made()
                - 2 * self.g.gears
                - int(self.g.fired and "plate_cost" not in self.g.off),
                self.g.gears - int(self.g.fired),
            )
            if self.kind == "plant"
            else None,
            "fixtures": fixture(self.card, self.kind),
        }

    def act(self, tool, *args):
        self.advance(tool, *args)
        return self.observation()

    def result(self):
        g = self.g
        return {
            "completed": g.end == "complete",
            "timed_out": g.end in ("deadline", "administrative_timeout"),
            "start": self.card,
            "events": g.events,
            "seconds": g.tick / 100,
            "source_score": g.score(),
            "benchmark_score": g.progress(),
        }


def fixture(card, kind):
    if kind == "bench":
        n = card["need"]
        return {
            "need": n,
            "options": [
                (n, 2400) if i == card["good"] else (n // 2, 3600) for i in (1, 2)
            ],
        }
    return {"order": list(card["order"])}


def describe(seed):
    kind, _ = default()
    card = layout(seed, kind)
    items = card["items"]
    gaps = [
        max(abs(x - u) - (w + a) / 2, abs(y - v) - (h + b) / 2)
        for i, (x, y, w, h) in enumerate(items)
        for u, v, a, b in items[:i]
    ]
    errors = []
    if min(gaps) < 0.007:
        errors.append("sources overlap or have too little clearance")
    if any(w > 0.065 or abs(y) + h / 2 > 0.215 for x, y, w, h in items):
        errors.append("outside working range")
    if any(
        not 0.29 < x < 0.74 or abs(y) > (1.02 if kind == "warehouse" else 0.38)
        for x, y in card["dest"]
    ):
        errors.append("receiver off worktop")
    return {
        "layout": card,
        "minimum_gap": round(min(gaps), 6),
        "widest": max(i[2] for i in items),
        "problems": errors,
    }


def run(plan, seed, rules_off=(), *, observe=None, config=None):
    import os

    if (
        observe is None
        and os.environ.get("GAME2SIM_RECORD") == "1"
        and isinstance(plan, str)
    ):
        from .record import Tape

        with Tape.recording(plan, seed, rules_off) as tape:
            return run(plan, seed, rules_off, observe=tape, config=config)

    with Session(seed, rules_off, observe, config) as s:
        public = fixture(s.card, s.kind)
        policy = plan(public) if callable(plan) else actions(plan, s.kind, public)
        for a in policy:
            s.advance(*a)
            if s.g.end != "playing":
                break
        if s.g.end == "playing":
            s.advance("submit")
        return s.result()
