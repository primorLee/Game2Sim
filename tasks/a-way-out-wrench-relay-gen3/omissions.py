"""Remove one operation from a seed-zero win, keeping the physical rules intact."""

from unittest.mock import patch

from env.trial import build
from policies import plans


def run():
    for op in ("clear", "open_grille", "divert", "travel"):
        robot = build(0, record=False)
        if op == "divert":
            move = robot.move

            def skip_diversion(side, position, seconds, action, grip=None):
                if action == "distract lookout":
                    robot.wait(seconds)
                else:
                    move(side, position, seconds, action, grip)

            test = patch.object(robot, "move", skip_diversion)
        elif op == "travel":
            test = patch.object(robot, "travel", lambda bay: robot.wait(4.5))
        else:
            test = patch.object(plans, op, lambda *args: None)
        with test:
            plans.win(robot)
        if not robot.game.over:
            robot.game.finish("incomplete plan")
        assert not robot.game.completed, op
        print(op, robot.game.score, robot.game.reason)


if __name__ == "__main__":
    run()
