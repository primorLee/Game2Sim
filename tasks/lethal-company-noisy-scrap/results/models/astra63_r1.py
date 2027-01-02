def play(robot):
    racks = (-4.0228, -3.8071, -3.604, -3.3921, -3.1594)
    drops = (3.16, 3.38, 3.60, 3.82, 4.04)
    for i in range(5):
        if i:
            robot.drive(0, racks[i])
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
    state = robot.observe()
    if not state["done"] and state["door_closed"] and state["cargo"] == 5:
        robot.drive(0, 4.40)
        robot.push()
