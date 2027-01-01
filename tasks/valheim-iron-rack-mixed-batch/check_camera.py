"""Exercise the live camera through the same tools that a new policy receives."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

from env.agent import Player
from env.detect import Batch
from env.rules import Game


def observe(robot, folder, label):
    before = robot.sensors()
    state = robot.sensors(rgb=True)
    after = robot.sensors()
    for key, value in before.items():
        if not np.array_equal(value, state[key]) or not np.array_equal(
            value, after[key]
        ):
            raise RuntimeError(f"{key} changed during the observation")
    image = state["rgb"]
    if image.shape != (540, 960, 3) or image.dtype != np.uint8:
        raise RuntimeError("Expected an upright 960 × 540 RGB image")
    path = folder / (label + ".png")
    Image.fromarray(image).save(path)
    print(path, f"at {state['t']:.2f} s")
    return image


def compare(robot, folder):
    first = observe(robot, folder, "start")
    robot.move(1.20, y=-0.61, pan=-1.37, tilt=-0.77)
    second = observe(robot, folder, "pan")
    if np.array_equal(first, second):
        raise RuntimeError("The two views are identical")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    folder = Path("preview") / f"camera-{args.seed}"
    folder.mkdir(parents=True, exist_ok=True)
    simulator = Batch(args.seed, Game())
    try:
        compare(Player(simulator, "Look along the bench."), folder)
    finally:
        simulator.close()


if __name__ == "__main__":
    main()
