"""Pictures of the yard as it is drawn, for looking at it while building.

    python -m pilot.picture <seed> [seconds of the evening] [views]
"""
import os
import sys
import time

from PIL import Image

from env.real import Stage, free_camera
from env.world import World

# look at x y z, distance, azimuth, degrees down
VIEWS = {"film": ((0.0, 2.0, 0.4), 8.6, 84, 33), "north": ((0, 3.2, 1.0), 5.2, 90, 8), "south": ((0, -1.5, 1.2), 5.0, -90, 10), "high": ((0, 1.5, .5), 11, 60, 35), "east": ((3.5, 1.5, .8), 6, 180, 12),
         "block": ((-1, 3.9, .9), 3.4, 80, 12), "store": ((0, 0, .5), 1.6, 120, 25), "robot": ((0, 1.8, .5), 2.0, 50, 20)}

if __name__ == "__main__":
    seed = int(sys.argv[1])
    world = World(seed, look=True)
    world.game.seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    if os.environ.get("PLAY"):  # the first block repaired, and the robot on its way to the second
        world.game.off.add("blood_moon")
        world.fetch(2)
        world.repair(0)
    spots = world.spots
    VIEWS["hole"], VIEWS["holes"], VIEWS["work"] = ((spots[0], 3.95, .9), 1.1, 70, 12), ((spots[0] + 1, 3.95, .9), 3.2, 88, 8), ((spots[0] - .3, 3.7, .8), 2.6, 128, 13)
    start = time.time()
    world.m.vis.global_.fovy = 37
    stage = Stage(world)
    print("built in", round(time.time() - start, 1), "s")
    for name in sys.argv[3:] or VIEWS:
        start = time.time()
        if name in VIEWS:
            at, far, around, down = VIEWS[name]
            if name in ("store", "robot"):
                spot = world.lay["store"] if name == "store" else world.lay["start"]
                at = (spot[0], spot[1], at[2])
            image = stage.picture(free_camera(at, far, around, down))
        else:
            image = stage.picture(name)
        Image.fromarray(image).save(f"downloads/see_{name}.png")
        print(name, "drawn in", round(time.time() - start, 2), "s")
