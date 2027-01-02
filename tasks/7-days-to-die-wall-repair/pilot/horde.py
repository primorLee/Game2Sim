"""The horde at the wall, for looking at it while building: python -m pilot.horde <seed> <blocks still damaged> <seconds> <pictures at these seconds...>"""
import json
import os
import sys
import time

from PIL import Image

from env.horde import Horde
from env.real import Stage, free_camera
from env.solids import SOLIDS
from env.world import World

if __name__ == "__main__":
    seed, bad, until, at = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), [float(q) for q in sys.argv[4:]]
    w = World(seed, look=bool(at))
    missing = [q if n >= len(w.lay["missing"]) - bad else 0 for n, q in enumerate(w.lay["missing"])]
    stage = Stage(w) if at else None
    from env.real import Yard
    yard = stage.yard if at else None
    start = time.time()
    h = Horde(w.lay, missing, w.lay["start"], seed, ground=(lambda x, y: float(yard.hills(x, y))) if yard else None, solids=SOLIDS)
    print("dofs", h.m.nv, "built", round(time.time() - start, 1), "points", h.points)
    if at:
        stage.join(h)
        w.game.seconds = 1e9
        w.m.vis.global_.fovy = 45
    start, shots = time.time(), []
    views = [free_camera((h.spots[-2], 3.0, 1.1), 2.6, 75, 6), free_camera((h.spots[-2], 4.6, 1.1), 3.2, -60, 8)]
    while h.seconds < until:
        if at and h.seconds >= at[0]:
            at.pop(0)
            shots.append([Image.fromarray(stage.picture(v, 960, 540)) for v in views])
            if not at:
                at = [1e9]
        h.step()
    print("real s", round(time.time() - start, 1), "inside", h.inside(), "of", len(h.zombies), "points", h.points)
    print([(e["t"], e["event"], e["block"]) for e in h.events if e["event"] != "board_off"][:60])
    print("where", [h.d.xpos[h.m.body(z.p + "pelvis").id].round(2).tolist() for z in h.zombies], "warnings", h.d.warning.number.tolist())
    if shots:
        sheet = Image.new("RGB", (1920, 540 * len(shots)))
        for k, row in enumerate(shots):
            for i, p in enumerate(row):
                sheet.paste(p, (960 * i, 540 * k))
        sheet.save("downloads/horde.jpg", quality=90)
