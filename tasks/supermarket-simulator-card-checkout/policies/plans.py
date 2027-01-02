"""Scripted references use reset positions. No direct writes to the simulator."""
from env.layout import DROP_X, KEYS, READER, ROWS


def transfer(robot, i, bypass=False):
    x, y = robot.xy[i]
    robot.move(x, y, .117, .048, "approach")
    robot.move(x, y, .026, .048, "lower")
    robot.move(x, y, .026, .031, "grip")
    robot.move(x, y, .117, .031, "lift")
    if not bypass:
        robot.move(*READER, .080, .031, "scan")
    robot.move(DROP_X, ROWS[i], .117, .031, "carry")
    robot.move(DROP_X, ROWS[i], .028, .031, "place")
    robot.move(DROP_X, ROWS[i], .028, .048, "release")
    robot.move(DROP_X, ROWS[i], .117, .048, "retract")


def enter(robot, cents):
    for k in [*str(cents), "OK"]:
        x, y = KEYS[k]
        robot.move(x, y, .058, .002, "seek " + k)
        robot.move(x, y, .0375, .002, "press " + k)
        robot.move(x, y, .058, .002, "retract")
    robot.move(x, y, .117, .002, "clear keypad")


def serve(robot, carry_balance=False, bypass=False):
    for customer in range(2):
        start = customer * 3
        for i in range(start, start + 3):
            transfer(robot, i, bypass)
        screen = robot.screen()
        # Give the adversary perfect price knowledge, even without scanning.
        amount = (sum(robot.game.prices[start:start + 3]) if bypass else screen["receipt_cents"])
        if carry_balance:
            amount += screen["revenue_cents"]
        enter(robot, amount)
        if robot.screen()["paid"] == customer:
            return  # No retry in the reference plans. Other policies can correct it.


def win(robot):
    serve(robot)


def lose(robot):
    serve(robot, carry_balance=True)


def shortcut(robot):
    serve(robot, bypass=True)


def nothing(robot):
    robot.wait(120)
