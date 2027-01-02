def play(robot):
    head = robot.observe("outbound")["head_rgb"]
    height, width = head.shape[:2]
    beacon_pixels = 0
    for y in range(54 * height // 360, 62 * height // 360):
        for x in range(275 * width // 640, 289 * width // 640):
            red, green, blue = map(int, head[y, x][:3])
            if red > 175 and red > green and green > 85 and blue < 85:
                beacon_pixels += 1

    detour_index = 4 if beacon_pixels >= 4 else 3
    pickups = (-4.0228, -3.8071, -3.6040, -3.3921, -3.1594)
    drops = (3.16, 3.38, 3.60, 3.82, 4.04)

    for index, (pickup, drop) in enumerate(zip(pickups, drops)):
        if index:
            robot.drive(0, pickup)
        robot.grasp()
        if index == detour_index:
            robot.drive(-4.60, drop)
        robot.drive(0, drop)
        robot.place()
        state = robot.observe()
        if state["done"] or state["cargo"] != index + 1:
            return

    robot.drive(0, 4.22)
    robot.press()
    robot.drive(0, 4.40)
    state = robot.observe()
    while not state["done"] and not state["door_closed"]:
        robot.wait(0.2)
        state = robot.observe()
    if not state["done"]:
        robot.push()
