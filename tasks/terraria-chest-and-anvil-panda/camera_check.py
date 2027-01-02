"""Compare the live policy API to the two cameras saved during a measured run.

The same scene, renderer, seed and reference plan are used in both paths. This
checks the tape's pose reconstruction independently of the movie editor.
"""

import json
import os
from pathlib import Path

import numpy as np
from env.pipeline.agent import Player
from env.pipeline.camera import sensor
from env.pipeline.session import End, variant
from env.pipeline.tape import Tape
from env.rules import Game
from policies.plans import win
from video.story import Scene

ROOT = Path(__file__).resolve().parent


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(out):
    os.environ["TRIAL_RECORDINGS"] = ""
    t = Tape(ROOT / "recordings/win-0.npz")
    require(t.meta["robot"] == variant() and t.meta["seed"] == 0, "Wrong trial")
    wanted = [0, len(t.ticks) - 1]
    for i in range(1, len(t.ticks) - 1):
        if t.phase(i).endswith("• grip") and t.phase(i) != t.phase(i + 1):
            wanted.append(i)
        if t.hud[i]["score"] != t.hud[i - 1]["score"]:
            wanted.append(i)
    targets = {int(t.ticks[i]): i for i in sorted(set(wanted))}
    refs = {}
    diffs = {}

    class Probe(Scene):
        def read(self):
            index = targets.get(self.game.ticks)
            if index is None:
                return
            agent = Player(self)
            for key in agent.views:
                a = agent.sensors(rgb=True, view=key)
                require(
                    a["hud"] == t.hud[index] and a["t"] == self.game.ticks / 100,
                    "Live HUD mismatch",
                )
                image = a["rgb"]
                require(image.dtype == np.uint8 and image.shape == (450, 800, 3), "RGB size")
                require(image.std() > 5, "Blank observation")
                refs[index, key] = image

        def step(self, *args, **kwargs):
            try:
                super().step(*args, **kwargs)
            finally:
                self.read()

    sim = Probe(variant(), 0, Game())
    sim.begin("win", ())
    try:
        sim.read()
        try:
            win(sim)
        except End:
            pass
        require(
            sim.game.completed and json.loads(json.dumps(sim.game.events)) == t.meta["events"],
            "Live player changed the solve",
        )
        require(len(refs) == len(targets) * 2, "Missing views")
        for i in targets.values():
            hud = t.restore(sim, i)
            for key in sim.views:
                rebuilt = sim._camera.draw(sim, hud, {key: (800, 450, sensor(sim, key))})[key]
                error = abs(refs[i, key].astype(np.int16) - rebuilt)
                diffs.setdefault(key, []).append(round(float(error.mean()), 5))
                require(error.mean() < 3.0, f"Large pixel difference at frame {i} ({key})")
        summary = dict(
            model=sim.key,
            seed=0,
            trial="win",
            resolution=[800, 450],
            source_frames=list(targets.values()),
            timestamps=[j / 100 for j in targets],
            mean_abs_channel_error_0_to_255=diffs,
        )
        out.write_text(json.dumps(summary, indent=2) + "\n")
        print(json.dumps({key: round(max(v), 4) for key, v in diffs.items()}))
    finally:
        sim.close()


if __name__ == "__main__":
    check(ROOT / "results/cameras.json")
