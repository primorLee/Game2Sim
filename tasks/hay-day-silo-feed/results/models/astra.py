# ruff: noqa: RUF059
def play(robot):
    labels = robot.labels()
    used = set()
    for _ in range(4):
        wheat, corn, orders = robot.display()
        while wheat < 2 or corn < 1:
            crop = "W" if wheat < 2 else "C"
            slot = next(
                i for i, label in enumerate(labels) if label == crop and i not in used
            )
            robot.take(slot)
            robot.place()
            used.add(slot)
            wheat, corn, orders = robot.display()
        robot.press()
