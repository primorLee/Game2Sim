def play(robot):
    racks = (-4.0228, -3.8071, -3.604, -3.3921, -3.1594)
    drops = (3.16, 3.38, 3.60, 3.82, 4.04)
    quiet = []
    detoured = False

    for i in range(5):
        if i:
            robot.drive(0, racks[i])
        robot.grasp()
        audio = robot.observe()["audio"]
        power = sum(float(x) ** 2 for x in audio) / len(audio)

        if i < 3:
            quiet.append(power)
        elif not detoured and (i == 4 or power > 2.0 * max(quiet) + 1e-10):
            robot.drive(-4.60, drops[i])
            detoured = True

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
