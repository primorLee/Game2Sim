"""Reference plans know the rack coordinates. The visual plans use only Tools."""


def nothing(robot):
    robot.wait(300)


def _collect(robot, detour):
    for i, y in enumerate(robot.pickups):
        robot.drive(0, y)
        robot.pick()
        robot.deliver(i, detour(i, bool(robot.cue().any())))
        if robot.game.over:
            return
    robot.drive(0, 4.22)
    robot.press()
    robot.depart()


def win(robot):
    _collect(robot, lambda i, sound: sound)


def lose(robot):
    _collect(robot, lambda i, sound: False)


def both(robot):
    _collect(robot, lambda i, sound: i >= 3)


def shortcut(robot):
    robot.pick()
    robot.deliver(0, False)
    for _ in range(4):
        robot.pick()
        robot.place()
    robot.drive(0, 4.22)
    robot.press()
    robot.depart()


def _wrist_offset(frame, index):
    """Estimate a correction in metres from the 640 x 360 wrist view."""
    import numpy as np

    left = 202
    crop = frame[200:300, left:438].astype(int)
    if index == 2:
        # The grey third part has a central row of cyan lights.
        red, green, blue = crop.transpose(2, 0, 1)
        _, columns = np.nonzero((green - red > 40) & (blue - red > 40))
        if len(columns) < 200:
            raise ValueError("third part lights not visible")
        center = np.median(columns)
    else:
        centers = []
        for row in np.ptp(crop, axis=2) > 22:
            columns = np.flatnonzero(row)
            if len(columns) >= 15 and 50 <= columns[-1] - columns[0] <= 112:
                centers.append((columns[0] + columns[-1]) / 2)
        if not centers:
            raise ValueError("no part centered under the wrist")
        center = np.median(centers)
    # A 50 mm part spans about 80 pixels. Image right points towards -Y.
    return round(float(319.5 - (left + center)) / 1600, 4)


def _visual_return(robot, detour_load=None):
    for i, bay_y in enumerate((3.16, 3.38, 3.60, 3.82, 4.04)):
        if i:
            rack_y = -4.04 + 0.22 * i
            robot.drive(0, rack_y)
            state = robot.observe()
            if state["done"]:
                return
            correction = _wrist_offset(state["wrist_rgb"], i)
            if abs(correction) > 0.003:
                robot.drive(0, rack_y + correction)
        robot.grasp()
        if i == 3 and detour_load is None:
            # Exactly one of the last two pieces rattles.
            detour_load = 4 if robot.observe()["audio"].any() else 5
        if i + 1 == detour_load:
            robot.drive(-4.6, bay_y)
        robot.drive(0, bay_y)
        robot.place()
    robot.drive(0, 4.22)
    robot.press()
    robot.drive(0, 4.40)
    robot.grasp()


def vision_baseline(robot):
    _visual_return(robot)


def fixed4(robot):
    _visual_return(robot, 4)


def fixed5(robot):
    _visual_return(robot, 5)
