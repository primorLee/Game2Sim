def play(robot):
    remaining = list(range(5))
    position = 0
    while remaining:
        target = min(remaining, key=lambda i: (-robot.prices[i], abs(i - position)))
        robot.dock(target)
        robot.pick()
        robot.deposit()
        remaining.remove(target)
        position = target
