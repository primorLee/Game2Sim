def play(robot):
    prices = robot.prices
    remaining = list(range(5))
    current = 0
    for turn in range(5):
        choices = remaining
        if turn < 2:
            premium = [i for i in remaining if prices[i] == 2]
            if premium:
                choices = premium
        plot = min(choices, key=lambda i: abs(i - current))
        robot.dock(plot)
        robot.pick()
        robot.deposit()
        remaining.remove(plot)
        current = plot
