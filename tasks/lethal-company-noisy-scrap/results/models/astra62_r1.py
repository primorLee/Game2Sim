def play(robot):
    pickups = (-4.0228, -3.8071, -3.6040, -3.3921, -3.1594)
    drops = (3.16, 3.38, 3.60, 3.82, 4.04)
    for index, (pickup, drop) in enumerate(zip(pickups, drops)):
        if index:
            robot.drive(0, pickup)
        robot.grasp()
        if index == 4:
            robot.drive(-4.60, drop)
        robot.drive(0, drop)
        robot.place()
        state = robot.observe()
        if state["done"] or state["cargo"] != index + 1:
            return

    robot.drive(0, 4.22)
    robot.press()
    if robot.observe()["door_closed"]:
        robot.drive(0, 4.40)
        robot.push()
