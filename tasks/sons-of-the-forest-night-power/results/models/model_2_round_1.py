def attempt(r):
    from math import cos, sin

    def drag(x, y, z, stroke):
        r.move((x, y, 0.19), 1.1, "approach", 230)
        r.move((x, y, z), 0.8, "lower")
        r.move(None, 0.5, "grasp", 0)
        r.wait(0.2)
        for step in range(1, 9):
            r.move((x - stroke * step / 8, y, z), 0.18, "slide")
        r.wait(0.22)
        r.move(None, 0.45, "release", 230)
        r.move((x - stroke, y, 0.19), 0.8, "lift")

    def turn(x, y):
        for step in range(13):
            angle = 0.95 + 0.1 * step
            px = x + 0.048 * cos(angle)
            py = y + 0.048 * sin(angle)
            if step == 0:
                r.move((px, py, 0.19), 1.1, "approach", 230)
                r.move((px, py, 0.047), 0.8, "lower")
                r.move(None, 0.55, "grasp", 0)
                r.wait(0.2)
            else:
                r.move((px, py, 0.047), 0.18, "rotate")
        r.wait(0.24)
        r.move(None, 0.45, "release", 230)
        r.move((px, py, 0.19), 0.8, "lift")

    turn(0.602, 0.088)
    drag(0.623, -0.161, 0.047, 0.062)
    for index in range(1, 6):
        r.pick(r.loose[index])
        r.place((0.48, (index - 3) * 0.11), seconds=1.6)
        r.wait(0.3)
    r.pick(r.loose[0])
    r.place(((0.27, 0.35), (0.475, 0.35))[r.bus], seconds=3.4)
    r.wait(0.5)
    r.press((0.475, -0.35))
    r.wait(18)
