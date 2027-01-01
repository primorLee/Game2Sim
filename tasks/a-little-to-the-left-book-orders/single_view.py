"""Supplementary physical control. Same detector and transfer skill, first image only."""

import argparse
from env.interface import Tools
from env.robot import Robot
from env.rules import Game, layout
from policies.vision import measure


def run(seed):
    game = Game(layout(seed), ())
    with Robot(game, seed, "single") as robot:
        tools = Tools(robot)
        try:
            tools.drive(-0.24, -0.13)
            books = measure(tools.observe()["survey"])
            for j, (_, x, y) in enumerate(sorted(books)):
                tools.transfer(x, y, 0.12 * j - 0.30, -0.115)
        except TimeoutError:
            if not game.timed_out:
                raise
        if not game.over:
            game.submit()
        robot.record()
        print(seed, game.score, game.seconds, game.events[-1], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, choices=(200, 300))
    args = parser.parse_args()
    for start in ([args.start] if args.start else [200, 300]):
        for seed in range(start, start + 16):
            run(seed)
