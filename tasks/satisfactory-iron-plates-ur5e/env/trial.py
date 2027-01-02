"""Game2Sim runner entry and pilot recorder."""

import argparse
import gzip
import json
import math
from pathlib import Path

from env.geometry import PORT, layout
from env.player import Player
from env.rules import Game
from policies import plans

ROOT = Path(__file__).resolve().parents[1]


def describe(seed):
    points = layout(seed)
    closest = min(
        math.dist(p, q) for i, p in enumerate(points) for q in points[i + 1 :]
    )
    return {
        "objects": len(points),
        "way_m": round(sum(math.dist(p, PORT) for p in points), 4),
        "min_gap_m": round(closest - 0.048, 4),
        "layout": points,
        "problems": ["overlap"] if closest < 0.048 else [],
    }


def play(plan, robot):
    fn = plan if callable(plan) else getattr(plans, plan)
    reference = fn in (plans.win, plans.lose, plans.shortcut, plans.adaptive)
    fn(robot if reference else Player(robot))


def run(plan, seed, rules_off=(), *, difficulty="standard"):
    from env.kit import start

    start()
    from env.robot import Robot

    game = Game(rules_off, difficulty=difficulty, seed=seed)
    name = plan.__name__ if callable(plan) else plan
    robot = Robot(seed, game)
    try:
        play(plan, robot)
        watchdog = robot.done and not game.over
        if not game.over:
            game.events.append(
                {
                    "t": game.time,
                    "event": "watchdog" if watchdog else "plan_finished",
                    "score": game.score,
                }
            )
        if robot.frames[-1]["t"] != game.time:
            robot.frames.append(robot.snapshot())
        result = {
            "completed": game.completed,
            "timed_out": watchdog or game.expired,
            "seconds": game.time,
            "source_score": game.score,
            "start": robot.start,
            "events": game.events,
            "notes": "Automatic handoff. Score counts plates.",
        }
        save(robot, name, result)
        return result
    except Exception as error:
        save(
            robot,
            name,
            {"error": type(error).__name__, "events": game.events, "completed": False},
            failed=True,
        )
        raise
    finally:
        robot.close()


def save(robot, name, result, failed=False):
    game = robot.game
    from env.stage import VIEWS

    suffix = "-interrupted" if failed else ""
    directory = ROOT / "recordings"
    directory.mkdir(exist_ok=True)
    path = (
        directory
        / f"{game.difficulty}-{name}-{game.rule_off or 'normal'}-{robot.seed}{suffix}.json.gz"
    )
    data = {
        "seed": robot.seed,
        "plan": name,
        "difficulty": game.difficulty,
        "rule_off": game.rule_off,
        "cameras": VIEWS,
        "result": result,
        "frames": robot.frames,
    }
    with gzip.open(path.with_suffix(".tmp"), "wt") as stream:
        json.dump(data, stream, allow_nan=False)
    path.with_suffix(".tmp").replace(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "plan", choices=["win", "lose", "shortcut", "nothing", "adaptive"]
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--difficulty", choices=["standard", "dispatch"], default="standard"
    )
    parser.add_argument(
        "--off", choices=["power_limit", "release_required", "deadline"]
    )
    a = parser.parse_args()
    result = run(a.plan, a.seed, a.off, difficulty=a.difficulty)
    print(json.dumps({k: v for k, v in result.items() if k != "start"}), flush=True)
