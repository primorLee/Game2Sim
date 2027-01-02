# ruff: noqa: RUF059
def play(robot):
    labels = robot.labels()
    wheat, corn, queued = robot.display()
    slots = {
        crop: [i for i, label in enumerate(labels) if label == crop] for crop in "WC"
    }
    for _ in range(4):
        if corn == 0:
            robot.take(slots["C"].pop(0))
            robot.place()
            corn += 2
        if wheat == 0:
            robot.take(slots["W"].pop(0))
            robot.place()
            wheat += 2
        robot.press()
        wheat -= 2
        corn -= 1
