"""Force-limited position servos and measurements, no object pose writes after reset."""
import json
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from env.detect import Held
from env.layout import DROP_X, HOME, KEYS, READER, ROWS, layout
from env.rules import Game
from env.scene import xml

ROOT = Path(__file__).resolve().parents[1]


class Controls:
    """Public policy API. The task runner keeps simulation objects on its side."""
    def __init__(self, robot):
        self.screen = robot.screen
        self.picture = robot.picture
        self.joints = lambda: robot.data.qpos[:5].tolist()
        self.wait = robot.wait
        self.move = lambda x, y, z, gap: robot.move(x, y, z, gap)


class Checkout:
    def __init__(self, seed, off=(), dt=.002):
        self.xy, prices = layout(seed)
        self.game = Game(prices, off)
        self.model = m = mj.MjModel.from_xml_string(xml(self.xy, dt))
        self.data = d = mj.MjData(m)
        self.dt = dt
        d.qpos[:5] = d.ctrl[:] = (*HOME, HOME[3])
        mj.mj_forward(m, d)
        self.start = {"joints": d.qpos.round(3).tolist(), "prices": prices, "layout_version": 1}
        self.pads = {m.geom(k).id for k in ("left", "right")}
        self.top = m.geom("counter").id
        self.boxes = [m.geom(f"box{i}").id for i in range(6)]
        self.buttons = [m.geom(f"key{k}").id for k in KEYS]
        self.grips = [Held(.02, .02) for _ in ROWS]
        self.scans = [Held(.03, .03) for _ in ROWS]
        self.drops = [Held(.06, .002) for _ in ROWS]
        self.taps = [Held(.012, .025) for _ in KEYS]
        self.frames, self.actions = [], []
        self.steps = 0
        self.label = "reset"
        self.record()

    def detect(self):
        d, game, dt = self.data, self.game, self.dt
        touching = set(map(tuple, d.contact.geom.tolist()))
        neighbours = {}
        for a, b in touching:
            neighbours.setdefault(a, set()).add(b)
            neighbours.setdefault(b, set()).add(a)
        for i, geom in enumerate(self.boxes):
            near = neighbours.get(geom, set())
            x, y, z = d.geom_xpos[geom]
            held = self.pads <= near and z > .033 and self.top not in near
            if self.grips[i].step(dt, held) == "began":
                game.happen("lift", item=i, height_mm=round(float(z) * 1000, 1))
            reading = (held and abs(x - READER[0]) <= .025 and
                       abs(y - READER[1]) <= .025 and .055 <= z <= .095)
            if self.scans[i].step(dt, reading) == "began":
                game.happen("scan", item=i)
            in_slot = (self.top in near and self.pads.isdisjoint(near)
                       and abs(x - DROP_X) <= .025 and abs(y - ROWS[i]) <= .022
                       and math.hypot(*d.qvel[5 + 6*i:8 + 6*i]) < .03)
            edge = self.drops[i].step(dt, in_slot)
            if edge:
                game.happen("pack" if edge == "began" else "unpack", item=i)
        for j, (k, geom) in enumerate(zip(KEYS, self.buttons)):
            down = d.qpos[47 + j] >= .003 and not self.pads.isdisjoint(neighbours.get(geom, ()))
            if self.taps[j].step(dt, down) == "began":
                game.happen("press", key=k)

    def record(self):
        d, g = self.data, self.game
        self.frames.append(dict(t=round(g.seconds, 5), q=d.qpos.tolist(), v=d.qvel.tolist(),
                                ctrl=d.ctrl.tolist(), action=self.label,
                                contacts=d.contact.geom.tolist(),
                                held=[i for i, grip in enumerate(self.grips) if grip.on],
                                score=g.score, revenue=g.revenue, due=g.subtotal, entry=g.entry,
                                customer=min(2, g.order + 1), events=len(g.events)))

    def save(self, name):
        import gzip
        folder = ROOT / "recordings"
        folder.mkdir(exist_ok=True)
        if self.frames[-1]["t"] == round(self.game.seconds, 5):
            self.frames.pop()
        self.record()
        with gzip.open(folder / (name + ".json.gz"), "wt", encoding="utf8", compresslevel=3) as f:
            json.dump(dict(start=self.start, dt=self.dt, frames=self.frames, events=self.game.events,
                           commands=self.actions), f, separators=(",", ":"))

    def _step(self):
        mj.mj_step(self.model, self.data)
        self.steps += 1
        self.game.tick(self.dt)
        if not self.game.over:
            self.detect()
        if self.steps % round(.05 / self.dt) == 0:
            self.record()

    def move(self, x, y, z, gap, label="move"):
        """XYZ in m at pad centre and full opening in m. All axes brake before the next call."""
        if self.game.over:
            return
        if not (-.2 <= x <= .2 and -.2 <= y <= .2 and .017 <= z <= .167 and .0002 <= gap <= .05):
            raise ValueError("Target outside joint travel")
        u = self.data.ctrl
        start = u.copy()
        delta = np.array([x, y, z, gap / 2, gap / 2]) - start
        distance = math.hypot(*delta[:3])
        duration = max(.12, 1.5 * distance / .33, math.sqrt(6 * distance / 3.),
                       1.5 * abs(delta[3]) / .09)
        n = math.ceil(duration / self.dt)
        self.label = label
        self.actions.append([round(self.game.seconds, 4), label, x, y, z, gap])
        for k in range(1, n + 1):
            a = k / n
            u[:] = start + (a*a * (3 - 2*a)) * delta
            self._step()
            if self.game.over:
                return
        self.wait(.08)

    def wait(self, seconds):
        if not 0 <= seconds <= 120:
            raise ValueError("Invalid wait")
        for _ in range(round(seconds / self.dt)):
            if self.game.over:
                break
            self._step()

    def screen(self):
        g = self.game
        return dict(paid=g.order, points=g.score, revenue_cents=g.revenue,
                    receipt_cents=g.subtotal, entry=g.entry, done=g.over,
                    message=next((e["event"] for e in reversed(g.events)
                                  if e["event"] in ("paid", "amount_rejected", "missing_scan",
                                                    "missing_goods", "scan", "press")), ""))

    def picture(self, camera="cashier"):
        if camera not in ("cashier", "wrist", "station"):
            raise ValueError("Unknown camera")
        with mj.Renderer(self.model, 360, 640) as view:
            view.update_scene(self.data, camera=camera)
            return view.render().copy()
