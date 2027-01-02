"""Replay the same surveyed solution with one operation omitted at a time."""

from unittest.mock import patch

from env.trial import build
from policies import plans


def run():
    for op in ("pull", "turn", "press"):
        robot = build(0, record=False)
        target = robot if op == "press" else plans
        with patch.object(target, op, lambda *args: None):
            plans.win(robot)
        if not robot.game.over:
            robot.game.finish("incomplete plan")
        assert not robot.game.completed, op
        print(op, robot.game.score, robot.game.reason)


if __name__ == "__main__":
    run()
