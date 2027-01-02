"""Same wrist-map planner and delivery decision on all three bodies."""


def choose(board, ignore=False, surface=None):
    costs = []
    for lane, (warning, grade) in enumerate(board):
        if warning and not ignore:
            continue
        rough = surface["rough_mm"][lane] if surface else 0
        costs.append(
            (2.32 * abs(lane - 1) + (grade / 6) ** 2 + (rough / 20) ** 2, lane)
        )
    return min(costs)[1] if costs else None


def deliver(robot, *, ignore=False, skip=False):

    if not robot.load():
        return
    for i in range(5):
        s = robot.survey()
        if s is None:
            return
        lane = choose(s["board"], ignore and i == 1, s)
        if lane is None:
            return
        risk = (
            abs(s["bank_deg"]) / 3
            + s["rough_mm"][lane] / 20
            + int(i == 3)
            + robot.load_kg / 2
        )
        speed = 0.46 if i == 2 else 0.55 if i == 3 else max(0.77, 0.87 - 0.05 * risk)
        robot.cross(lane, s, speed, escape=True)
        if robot.done:
            return
        robot.dock()
        if robot.done:
            return
    if not skip:
        robot.confirm()
    for _ in range(6):
        if robot.done or not robot.collect():
            return

    robot.connect()


def win(robot):
    deliver(robot)


def lose(robot):
    deliver(robot, ignore=True)


def shortcut(robot):
    deliver(robot, skip=True)


def nothing(robot):
    robot.wait(2)
