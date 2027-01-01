"""Reference scripts share exactly the same docking and manipulation tools."""


def collect(robot, order, hold_last=False):
    for j, i in enumerate(order):
        robot.dock(i)
        robot.pick()
        robot.deposit(release=not (hold_last and j == 4))


def win(robot):
    collect(robot, sorted(range(5), key=lambda i: -robot.prices[i]))


def lose(robot):
    collect(robot, range(5))


def shortcut(robot):
    collect(robot, sorted(range(5), key=lambda i: -robot.prices[i]), True)


def nothing(robot):
    robot.wait(60)


# Projected crop centres in the fixed 640 x 360 camera at reset, near to far.
CENTRES = ((213, 119), (134, 86), (87, 66), (53, 51), (30, 42))


def camera_order(rgb):
    """Reject ambiguous frames instead of falling back to the price sensor."""
    if rgb.shape != (360, 640, 3):
        return None
    premium = []
    for x, y in CENTRES:
        r, g, b = rgb[y - 5 : y + 6, x - 6 : x + 7].astype(float).transpose(2, 0, 1)
        bright = (r > 110) & (b < 0.30 * r)
        red = (bright & (g < 0.32 * r)).sum()
        yellow = (bright & (g > 0.43 * r) & (g < 0.90 * r)).sum()
        if max(red, yellow) < 18 or max(red, yellow) < 3 * min(red, yellow):
            return None
        premium.append(bool(red > yellow))
    if sum(premium) != 2:
        return None
    return sorted(range(5), key=lambda i: not premium[i])


def camera(robot):
    order = camera_order(robot.observe()["rgb"])
    if order is not None:
        collect(robot, order)
