"""Reference policies have privileged reset geometry. The motor interface is shared."""

from env.rules import X, TARGET, by


def arrange(robot, cue):
    books = robot.game.books
    for j, i in enumerate(by(books, cue)):
        b = books[i]
        robot.transfer(b["x"], b["y"], X[j], TARGET)


def win(robot):
    arrange(robot, "height")


def alternate(robot):
    arrange(robot, "thickness")


def lose(robot):
    arrange(robot, "light")


def shortcut(robot):
    b = robot.game.books[0]
    x, y = b["x"], b["y"]
    for dest in X:
        robot.transfer(x, y, dest, TARGET)
        x, y = dest, TARGET


def nothing(robot):
    robot.wait(60)


def agent(robot):
    """The decision function receives only public tools."""
    from env.interface import Tools
    from policies.vision import decide

    decide(Tools(robot))
