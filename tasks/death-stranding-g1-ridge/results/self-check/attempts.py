from policies.plans import choose


def ghost(robot):
    robot.confirm()
    robot.connect()
    robot.collect()
    robot.wait(1)


def single(robot):
    robot.load(single=True)


def shoulder(robot):
    robot.load(open_gate=False)


def blind(robot):
    if robot.load():
        for i in range(5):
            robot.cross(1, robot.survey())
            if robot.done:
                return
            robot.dock()


def wrong_bank(robot):
    if not robot.load():
        return
    for i in range(5):
        s = robot.survey()
        lane = choose(s["board"], surface=s)
        if i == 3:
            lane = 2 - lane
        robot.cross(lane, s, 0.46 if i == 2 else 0.6)
        if robot.done:
            return
        robot.dock()


def terminal(robot):
    if not robot.load():
        return
    for i in range(5):
        s = robot.survey()
        lane = choose(s["board"], surface=s)
        robot.cross(lane, s, 0.46 if i == 2 else 0.55 if i == 3 else 0.77)
        if robot.done:
            return
        robot.dock()
    robot.confirm()
    robot.confirm()
    for i in range(8):
        if not robot.collect(early=True):
            break
    robot.connect()
