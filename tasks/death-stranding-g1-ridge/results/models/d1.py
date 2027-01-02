def attempt(robot):
    robot.load()
    for _ in range(5):
        scan = robot.survey()
        board = scan["board"]
        best_lane = 0
        min_warning = float('inf')
        for lane in range(3):
            current_warning = board[lane][0] * 0.5 + board[lane][1] / 100
            if current_warning < min_warning:
                min_warning = current_warning
                best_lane = lane
        speed = 0.91
        if best_lane == 2:
            speed = 0.95
        elif best_lane == 1:
            speed = 0.85
        robot.cross(best_lane, scan, speed=speed)
        if robot.done:
            break
        robot.dock()
    robot.confirm()
    for _ in range(6):
        robot.collect()
    robot.connect()
