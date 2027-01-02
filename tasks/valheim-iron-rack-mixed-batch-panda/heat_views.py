"""Two native views straddling the first burn in the seed-zero reference loss."""

from pathlib import Path

import numpy as np
from PIL import Image

from env.detect import Hearth
from env.pipeline.camera import Camera, look
from env.pipeline.session import variant
from env.pipeline.tape import Tape
from env.rules import Game

ROOT = Path(__file__).resolve().parent


def draw():
    t = Tape(ROOT / "recordings" / "lose-0.npz")
    event = next(e for e in t.meta["events"] if e["event"] == "burn")
    after = int(np.searchsorted(t.ticks, round(event["t"] * 100)))
    scene = Hearth(variant(), 0, Game())
    camera = Camera(scene)
    pose = look((0.345, -0.214, 1.18), (0, -0.537, 0.737), 29)
    (ROOT / "evidence").mkdir(exist_ok=True)
    try:
        for frame, stage in ((after - 1, "cooked"), (after, "coal")):
            hud = t.restore(scene, frame)
            if hud["state"]["B1"] != stage or t.meta["plan"] != "lose":
                raise ValueError("Wrong recording or wrong crossing")
            rgb = camera.draw(scene, hud, {"check": (1280, 720, pose)})["check"]
            print(stage, "time", hud["clock"], "heat", hud["heat"]["B1"])
            Image.fromarray(rgb).save(ROOT / "evidence" / (stage + ".jpg"), quality=95)
    finally:
        camera.close()
        scene.close()


if __name__ == "__main__":
    draw()
