"""MuJoCo stepping, public tools and a 20 Hz log with event frames."""

import gzip
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from env.body import REST, SIDES, pose, reset, step
from env.detect import Detector
from env.rules import Game, SLOT
from env.scene import PADS, describe, station

LOGS = Path(__file__).resolve().parents[1] / "recordings"


class Robot:
    def __init__(self, seed, off, stream, dt):
        self._game = Game(seed, off)
        self._m, self._d = reset(station(seed), dt)
        self._dt = dt
        self._hands = {self._m.geom(s + "_hand_collision").id: s for s in SIDES}
        self._pads = {self._m.geom(p).id: p for p in PADS}
        self._floor = self._m.geom("floor").id
        self._feet = {self._m.body(s + "_ankle_roll_link").id for s in SIDES}
        self._head = self._m.geom("head_collision").id
        self._log = stream
        self._renderer = None
        self._new = 0
        self._slot = 0
        self._start = dict(
            describe(seed)["layout"], qpos=self._d.qpos.round(3).tolist()
        )

    @property
    def done(self):
        return self._game.over

    @property
    def cue(self):
        return self._game.cues[self._slot]

    def observe(self):
        """One RGB exposure and public display values. No simulator state."""
        if self._renderer is None:
            self._renderer = mj.Renderer(self._m, height=360, width=640)
        self._renderer.update_scene(self._d, camera="eyes")
        return dict(
            rgb=self._renderer.render(),
            cue=self.cue,
            streak=self._game.score,
            seconds=round(self._game.seconds, 4),
            done=self.done,
        )

    def _record(self, action):
        d, g = self._d, self._game
        row = dict(
            t=round(g.seconds, 4),
            cue=self._slot,
            action=action,
            score=g.score,
            qpos=d.qpos.tolist(),
            qvel=d.qvel.tolist(),
            ctrl=d.ctrl.tolist(),
            bodies=d.xpos.round(6).tolist(),
            rotations=d.xquat.round(6).tolist(),
            cameras=d.cam_xmat.round(6).tolist(),
            camera_positions=d.cam_xpos.round(6).tolist(),
            contacts=d.contact.geom.tolist(),
            points=d.contact.pos.round(6).tolist(),
            events=g.events[self._new :],
        )
        self._new = len(g.events)
        self._log.write(json.dumps(row, separators=(",", ":")) + "\n")

    def act(self, action):
        """One cue per call. The caller chooses a physical trajectory."""
        if self.done:
            raise RuntimeError("episode ended")
        d, m, g, dt = self._d, self._m, self._game, self._dt
        target = pose(action)
        detector = Detector(self.cue)
        g.tell("start", kind=self.cue.kind, pad=self.cue.pad, action=action)
        self._record(action)
        count = round(SLOT / dt)
        for i in range(1, count + 1):
            phase = i * dt
            u = min(1, phase / 0.8, (SLOT - phase) / 0.8)
            step(m, d, REST + u * u * (3 - 2 * u) * (target - REST))
            g.tick(dt)
            # Ground contacts are numerous. Inspect only non-foot collisions for falls.
            geoms = d.contact.geom
            floor = geoms[:, 0] == self._floor
            if d.qpos[2] < 0.55 or any(
                b not in self._feet for b in m.geom_bodyid[geoms[floor, 1]]
            ):
                g.happen("fall")
            elif not detector.fired:
                contacts = set()
                for a, b in geoms[~floor]:
                    if a in self._pads:
                        a, b = b, a
                    if a in self._hands and b in self._pads:
                        contacts.add((self._pads[b], self._hands[a]))
                result = detector.update(
                    dt,
                    phase,
                    contacts,
                    dict(zip(PADS, d.qpos[36:])),
                    d.geom_xpos[self._head, 2],
                )
                if result:
                    event, facts = result
                    g.happen(
                        event,
                        **facts,
                        travel_mm=(1000 * d.qpos[36:]).round(1).tolist(),
                        head_m=round(float(d.geom_xpos[self._head, 2]), 4),
                    )
            if i == count and not detector.fired and not g.over:
                g.happen("miss", pad=self.cue.pad)
            if i % round(0.05 / dt) == 0 or self._new < len(g.events):
                self._record(action)
            if g.over:
                return
        self._slot += 1


def play(policy, seed, off=(), dt=0.001):
    LOGS.mkdir(exist_ok=True)
    name = "-".join([policy.__name__, *sorted(off), str(seed)])
    with gzip.open(LOGS / (name + ".jsonl.gz"), "wt", compresslevel=2) as stream:
        robot = Robot(seed, off, stream, dt)
        g = robot._game
        try:
            policy(robot)
            if not g.over:
                g.happen(
                    "abandoned", reason="policy returned before the end of the round"
                )
                robot._record("end")
        finally:
            if robot._renderer is not None:
                robot._renderer.close()
    return dict(
        completed=g.completed,
        timed_out=g.timed_out,
        seconds=g.seconds,
        source_score=g.score,
        benchmark_score=100 * g.index / len(g.cues),
        start=robot._start,
        events=g.events,
        notes="layout v1",
    )
