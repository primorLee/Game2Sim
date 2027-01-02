"""One controller, one allocation decision. References know reset geometry."""


def partition(stock, group=False):
    a, b = [i for i, k in enumerate(stock) if k == "monster"]
    small = stock.index("morsel")
    berries = [i for i, k in enumerate(stock) if k == "berries"]
    if group:
        small, b = b, small
    return ([a, small, *berries[:2]], [b, *berries[2:]])


def prepare(robot, group=False, underfill=False):
    setup = robot.reference_layout()
    for pot, batch in enumerate(partition(setup["stock"], group)):
        for j, idx in enumerate(batch[:3] if underfill else batch):
            robot.transfer(setup["sources"][idx], setup["cells"][4 * pot + j])
        robot.open_lid(pot)
        robot.stir(pot)
        robot.press(setup["buttons"][pot])
    robot.wait(16.0)


def win(robot):
    prepare(robot)


def lose(robot):
    prepare(robot, group=True)


def shortcut(robot):
    prepare(robot, underfill=True)


def nothing(robot):
    robot.wait(150.0)


def from_rgb(tools):
    from policies import vision

    vision.play(tools)
