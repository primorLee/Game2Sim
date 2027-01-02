"""Reference scripts access reset geometry. New policies use the RGB + tools API."""

from env.rules import select


def display(robot, by_price=False, reuse=False):
    setup = robot.reference_layout()
    ids = list(select(setup["stock"], by_price))
    if reuse:
        # Reserve the last two bays for high-value jars. Fill both by moving one jar.
        ids.sort(key=lambda i: setup["stock"][i] not in ("pumpkin", "melon", "milk"))
    for cell, item in enumerate(ids):
        start = setup["cells"][7] if reuse and cell == 8 else setup["sources"][item]
        robot.transfer(start, setup["cells"][cell])
    robot.press_score_card(setup["buttons"][1])
    robot.press_category_selector(setup["buttons"][2])
    robot.press(setup["buttons"][0])


def win(robot):
    display(robot)


def lose(robot):
    display(robot, by_price=True)


def shortcut(robot):
    display(robot, reuse=True)


def nothing(robot):
    robot.wait(150.0)


def from_rgb(tools):
    from policies import vision

    vision.play(tools)
