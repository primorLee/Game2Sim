"""Takes pictures of a game that was recorded before.

    python -m haul.show ../recordings/win --times 10 25.5 --views follow head --out ../recordings/pictures
    python -m haul.show ../recordings/win --cuts ../recordings/win_cuts.json --part 0 4 --views follow --out ../recordings/win

With --cuts (see haul.cuts) it takes the pictures of a film, numbered from the first to the last.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import time as clock

import numpy as np

from haul.isaac.app import launch

SIZES = {"head": (960, 720), "wrist": (640, 480), "follow": (1280, 800), "above": (1400, 1400)}


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("record", type=Path)
    options.add_argument("--times", type=float, nargs="*", default=[])
    options.add_argument("--cuts", type=Path)
    options.add_argument("--only", type=int, nargs="*", help="only these pictures of the film")
    options.add_argument("--part", type=int, nargs=2, default=(0, 1), help="which part of how many")
    options.add_argument("--views", nargs="*", default=["follow", "head"])
    options.add_argument("--out", type=Path, default=Path("../recordings/pictures"))
    options.add_argument("--frames", type=int, default=0, help="how long the renderer works on one")
    options.add_argument("--size", nargs="*", default=["1"], help="so many times as big as usual: 0.5, or for some views head=1.5")
    options.add_argument("--of", choices=("all", "live", "replay"), default="all", help="all pictures of the film, or only those that are not in slow motion, or that are")
    options.add_argument("--empty", action="store_true", help="only one picture from above, with nothing that moves")
    chosen = options.parse_args()
    launch()
    from PIL import Image

    from haul.cuts import Record
    from haul.head import Head
    from haul.house import solids
    from haul.isaac.world import World
    from haul.places import perils_of
    from haul.shards import at_time, break_up, fly
    from haul.turns import Pose
    from haul.views import calm, follow_view

    record = Record(chosen.record)
    rows, house = record.rows, record.house
    scales = dict(word.split("=") if "=" in word else ("", word) for word in chosen.size)
    sizes = {name: tuple(round(n * float(scales.get(name, scales.get("", 1)))) for n in SIZES[name]) for name in chosen.views}
    world, head = World(house, sizes, perils_of(house)), Head()
    chosen.out.mkdir(parents=True, exist_ok=True)
    if chosen.empty:
        away = np.array([[60.0 + 2 * n, 60.0, 0.0, 1, 0, 0, 0] for n in range(world.cart_row + 1)])
        world.daylight()
        robot = rows["robot"][0].copy()
        robot[:2] = -60.0
        world.show(away, robot, head.matrix, ["waiting"] * len(house.exits))
        Image.fromarray(world.pictures("above", frames=40)["above"]).save(chosen.out / "empty.png")
        return

    # What is to be seen: a name for the file, the time, and the eye and orientation of the camera
    if chosen.cuts:
        film = json.loads(chosen.cuts.read_text())["frames"]
        wanted = []
        kinds = {"all": (0, 1), "live": (0,), "replay": (1,)}[chosen.of]
        for k in chosen.only or [k for k, frame in enumerate(film) if frame["replay"] in kinds]:
            view = np.array(film[k]["view"])
            wanted.append((f"{k:05d}", film[k]["time"], (view[:3], view[3:].reshape(3, 3))))
    else:
        behind = calm(rows["robot"][: record.count, :3].astype(float), record.times[: record.count])
        wanted = [(f"{t:07.2f}", t, follow_view(behind[record.at(t)])) for t in chosen.times]
    wanted = [wanted[k] for k in np.array_split(np.arange(len(wanted)), chosen.part[1])[chosen.part[0]]]
    # What is there already need not be made again
    wanted = [w for w in wanted if not all((chosen.out / f"{name}_{w[0]}.jpg").exists() for name in chosen.views)]

    bursts = []
    for mishap in record.mishaps():
        if mishap.what == "broken":
            i, j = record.at(mishap.time), max(record.at(mishap.time) - 3, 0)
            poses = rows["poses"][:, mishap.row].astype(float)
            speed = (poses[i][:3] - poses[j][:3]) / max(float(record.times[i] - record.times[j]), 1e-3)
            pieces = break_up(house.valuables[mishap.row].kind.seen, seed=mishap.row)
            world.add_shards(len(bursts), pieces)
            bursts.append((mishap.time, mishap.row, fly(pieces, Pose.of(poses[i]), speed, solids(house), mishap.row)))

    start = clock()
    for k, (name, time, view) in enumerate(wanted):
        i = record.at(time)
        head.angles = tuple(rows["head"][i])
        press = int(rows["press"][i][0]), float(rows["press"][i][1])
        poses = rows["poses"][i].astype(float)
        for number, (since, row, ways) in enumerate(bursts):
            world.scatter(number, at_time(ways, time - since) if time >= since else None)
            if time >= since:
                poses[row] = 60.0 + 2 * row, 60.0, 0.0, 1, 0, 0, 0
        world.show(poses, rows["robot"][i], head.matrix, list(rows["stages"][i]), press, view, record.now(i))
        frames = 30 if k == 0 else chosen.frames or (20 if chosen.times else 8)
        for camera, picture in world.pictures(*chosen.views, frames=frames).items():
            Image.fromarray(picture).save(chosen.out / f"{camera}_{name}.jpg", quality=94)
    print(f"{len(wanted)} moments done, {(clock() - start) / max(len(wanted), 1):.2f} s each")


if __name__ == "__main__":
    main()
