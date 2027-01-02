"""Pictures of one farm at several times of the day, without playing: python -m pilot.stills 100 farm.jpg"""
import sys

import numpy as np
from PIL import Image

from env.real import Stage
from env.world import World

w = World(int(sys.argv[1]), look=True)
stage, rows = Stage(w), []
for share in (0.0, 0.35, 0.68, 0.95):
    w.game.seconds = share * w.game.number["day_seconds"]
    rows.append([stage.picture(name) for name in ("farm", "head", "hand")])
Image.fromarray(np.vstack([np.hstack(row) for row in rows])[::2, ::2]).save(sys.argv[2])
