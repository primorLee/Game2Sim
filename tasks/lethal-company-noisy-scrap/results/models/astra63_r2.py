def play(robot):
    racks = (-4.0228, -3.8071, -3.604, -3.3921, -3.1594)
    drops = (3.16, 3.38, 3.60, 3.82, 4.04)
    for i, part in enumerate((0, 1, 2, 4, 3)):
        if i:
            robot.drive(0, racks[part])
        robot.grasp()
        if i == 4:
            robot.drive(-4.60, drops[i])
        robot.drive(0, drops[i])
        robot.place()
        state = robot.observe()
        if state["done"] or state["cargo"] != i + 1:
            return

    robot.drive(0, 4.22)
    robot.press()
    robot.drive(0, 4.40)
    state = robot.observe()
    while not state["done"] and not state["door_closed"]:
        robot.wait(0.1)
        state = robot.observe()
    if not state["done"] and state["cargo"] == 5 and state["door_closed"]:
        robot.push()
