def attempt(robot):
    robot.load()
    for _ in range(5):
        scan = robot.survey()
        board = scan["board"]
        lane = 0
        for i in range(3):
            if board[i][1] > board[lane][1] and board[i][0] == 0:
                lane = i
        robot.cross(lane, scan, speed=0.8)
        if robot.done:
            return
        robot.dock()
    robot.confirm()
    for _ in range(6):
        robot.collect()
    robot.connect()
